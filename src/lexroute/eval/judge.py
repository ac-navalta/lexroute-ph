"""Judge scoring at M0 (Build specs: Judge scoring at M0; M0.2 steps 2-3).

Every answer of the M0 run is graded against its seed's Stage A answer points with the
`judge_v1` prompt, in batches, with every call written to a call log the command resumes
from. The score file is written once every answer has a final call.
"""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from lexroute import io, registry
from lexroute.eval.grading import Grade, read_copy, read_sheet, sheet_path
from lexroute.eval.readings import m0_runs
from lexroute.eval.scoring import ScoreError, latest_lines
from lexroute.llm import LLMBackend, LLMResponse, read_json
from lexroute.questions import fill, load_prompt
from lexroute.schemas import AnswerScore, RunLogLine, Seed

PROMPT = "judge_v1"
VERDICTS = ("covered", "partial", "missing")
TRIES = 3  # the first try and two retries, like a helper call
FINAL_MARKER = "to=user"  # what precedes the answer after Muse's reasoning (2026-12-02)
DEFAULT_BATCH = 64


class JudgeError(ScoreError):
    """The judge can't run, or can't resume."""


@dataclass(frozen=True)
class Item:
    """One answer to grade."""

    run_id: str
    line: RunLogLine
    seed: Seed

    @property
    def key(self) -> tuple[str, str]:
        return (self.run_id, self.line.question_id)

    @property
    def n_points(self) -> int:
        return len(self.seed.stage_a.answer_points)

    @property
    def answer_seed(self) -> int:
        """A sampling seed fixed for this answer, so a rerun grades it the same way."""
        h = hashlib.sha256(f"{self.run_id}:{self.line.question_id}".encode()).hexdigest()
        return int(h[:8], 16)


def build_prompt(template: str, item: Item, system: str | None = None) -> str:
    """judge_v1 with the logged question, the answer and the points without source IDs;
    with the judge's model-card system message ahead of it, when it has one (`to_messages`
    sends a `SYSTEM:` ... `USER:` prompt as two messages)."""
    points = [p.point for p in item.seed.stage_a.answer_points]
    q = getattr(item.seed.questions, item.line.lang)
    filled = fill(
        template,
        question=item.line.question or (q.text if q else ""),
        reference=" ".join(f"{i}. {p}" for i, p in enumerate(points, start=1)),
        numbered_points="\n".join(f"{i}. {p}" for i, p in enumerate(points, start=1)),
        answer=item.line.answer or "",
    )
    return f"SYSTEM:\n{system}\n\nUSER:\n{filled}" if system else filled


def read_verdict(text: str, n_points: int) -> dict[str, Any] | None:
    """The reply's verdict, or None when it isn't valid (Build specs: Judge scoring at M0,
    item 3). Muse Glimmer writes its reasoning first, as plain text that may hold a JSON
    template, then `assistant to=user` and its answer: the verdict is read from the text
    after the last `to=user`. A reply without that marker gives its last valid verdict."""
    at = text.rfind(FINAL_MARKER)
    if at >= 0:
        try:
            return _verdict(read_json(text[at + len(FINAL_MARKER) :]), n_points)
        except json.JSONDecodeError:
            return None
    found = None
    decoder = json.JSONDecoder()
    start = text.find("{")
    while start >= 0:
        try:
            verdict = _verdict(decoder.raw_decode(text, start)[0], n_points)
        except json.JSONDecodeError:
            verdict = None
        if verdict is not None:
            found = verdict
        start = text.find("{", start + 1)
    return found


def _verdict(data: Any, n_points: int) -> dict[str, Any] | None:
    """One JSON value as a verdict, or None when it isn't one."""
    if not isinstance(data, dict) or not isinstance(data.get("legally_wrong"), bool):
        return None
    pts = data.get("points")
    if not isinstance(pts, list) or len(pts) != n_points:
        return None
    by_n: dict[int, str] = {}
    for p in pts:
        if not isinstance(p, dict):
            return None
        n, v = p.get("n"), p.get("verdict")
        if not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= n_points:
            return None
        if v not in VERDICTS or n in by_n:
            return None
        by_n[n] = v
    return {"points": [by_n[i] for i in range(1, n_points + 1)],
            "legally_wrong": data["legally_wrong"]}  # fmt: skip


def correct(verdict: dict[str, Any]) -> bool:
    return all(v == "covered" for v in verdict["points"]) and not verdict["legally_wrong"]


# The items and the call log -------------------------------------------------------------------


def items_for(step: str, *, data_dir: Path, runs_dir: Path, limit: int | None = None) -> list[Item]:
    """Every log line of the step's runs (main runs and reruns), in registry order."""
    runs = m0_runs(registry.read(runs_dir / "registry.csv"), step)
    seeds: dict[str, dict[str, Seed]] = {}
    out: list[Item] = []
    for r in [*runs.main, *runs.reruns]:
        v = r.questions_version
        if v not in seeds:
            seeds[v] = {s.seed_id: s for s in io.read_unsealed_seeds(
                data_dir / f"questions_{v}.jsonl")}  # fmt: skip
        for x in latest_lines(runs_dir / f"{r.run_id}.jsonl"):
            if x.error:
                raise JudgeError(f"{r.run_id} is not done: {x.question_id} failed")
            out.append(Item(r.run_id, x, seeds[v][x.seed_id]))
    return out[:limit] if limit is not None else out


def read_log(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(raw) for raw in f if raw.strip()]


def _log_line(item: Item, attempt: int, prompt: str, resp: LLMResponse, verdict, final: bool):
    return {
        "run_id": item.run_id, "question_id": item.line.question_id, "try": attempt + 1,
        "model": resp.model, "prompt_version": PROMPT,
        "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(), "prompt": prompt,
        "reply": resp.text, "tokens_in": resp.tokens_in, "tokens_out": resp.tokens_out,
        "tokens_thinking": resp.tokens_thinking, "latency_ms": resp.latency_ms,
        "finish_reason": resp.finish_reason, "verdict": verdict, "final": final,
    }  # fmt: skip


# Grading ----------------------------------------------------------------------------------------


def judge_batch(
    backend: LLMBackend, template: str, items: list[Item], system: str | None = None
) -> list[dict[str, Any]]:
    """Grade a batch: up to three tries, the retries as a smaller batch each time. Returns the
    call-log lines, in the order the calls were made."""
    prompts = {it.key: build_prompt(template, it, system) for it in items}
    lines: list[dict[str, Any]] = []
    todo = list(items)
    for attempt in range(TRIES):
        backend.attempt = attempt
        try:
            resps = backend.complete_batch(
                PROMPT, [prompts[it.key] for it in todo],
                [it.answer_seed + attempt for it in todo],
            )  # fmt: skip
        finally:
            backend.attempt = 0
        again = []
        for it, resp in zip(todo, resps, strict=True):
            v = None if resp.finish_reason == "length" else read_verdict(resp.text, it.n_points)
            final = v is not None or attempt == TRIES - 1
            lines.append(_log_line(it, attempt, prompts[it.key], resp, v, final))
            if v is None:
                again.append(it)
        todo = again
        if not todo:
            break
    return lines


def human_grades(version: str, data_dir: Path) -> dict[tuple[str, str], bool]:
    """The settled grade of the dry-run answers, by (run_id, question_id); empty before it."""
    key_path = sheet_path(data_dir, version, "key")
    settled_path = sheet_path(data_dir, version, "settled")
    if not (key_path.exists() and settled_path.exists()):
        return {}
    key = {r["answer_id"]: r for r in read_sheet(key_path)}
    settled: dict[str, Grade] = read_copy(settled_path, key)
    return {(key[a]["run_id"], key[a]["question_id"]): g.correct for a, g in settled.items()}


def score(
    version: str,
    step: str,
    backend: LLMBackend,
    *,
    batch: int = DEFAULT_BATCH,
    limit: int | None = None,
    system: str | None = None,
    data_dir: Path = Path("data"),
    runs_dir: Path = Path("runs"),
    scores_dir: Path = Path("scores"),
    say: Callable[[str], None] = print,
) -> Path:
    """Judge every answer not yet settled in the call log, then write the score file."""
    out = scores_dir / f"answers_{version}.csv"
    out_name = out.as_posix()  # the same on every machine
    if out.exists():
        raise JudgeError(f"{out_name} exists; scores are never overwritten (use a new --version)")
    if batch < 1:
        raise JudgeError("--batch must be at least 1")
    template = load_prompt(PROMPT)
    items = items_for(step, data_dir=data_dir, runs_dir=runs_dir, limit=limit)
    sha = {it.key: hashlib.sha256(build_prompt(template, it, system).encode()).hexdigest()
           for it in items}  # fmt: skip
    log_path = scores_dir / f"judge_calls_{version}.jsonl"
    log_name = log_path.as_posix()
    old = read_log(log_path)
    if old:
        models = {x["model"] for x in old}
        if models != {backend.model}:
            raise JudgeError(f"{log_name} was written by {', '.join(sorted(models))}, not "
                             f"{backend.model}; refusing to resume")  # fmt: skip
        logged = {(x["run_id"], x["question_id"]): x["prompt_sha256"] for x in old}
        changed = [k for k in sha if k in logged and logged[k] != sha[k]]
        if changed:
            raise JudgeError(f"{log_name}: the prompt for {changed[0][0]}:{changed[0][1]} "
                             "differs from the logged one; refusing to resume")  # fmt: skip
    done = {(x["run_id"], x["question_id"]) for x in old if x["final"]}
    todo = [it for it in items if it.key not in done]
    if done:
        say(f"resuming {log_name}: {len(done)} answers already judged, {len(todo)} to go")
    scores_dir.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()
    for i in range(0, len(todo), batch):
        chunk = todo[i : i + batch]
        lines = judge_batch(backend, template, chunk, system)
        with open(log_path, "a", encoding="utf-8") as f:
            for x in lines:
                f.write(json.dumps(x, ensure_ascii=False) + "\n")
        say(f"[{min(i + batch, len(todo))}/{len(todo)}] judged; "
            f"{sum(1 for x in lines if x['final'] and x['verdict'] is None)} left out")  # fmt: skip
    wall = time.perf_counter() - start
    calls = read_log(log_path)
    final = {(x["run_id"], x["question_id"]): x for x in calls if x["final"]}
    humans = human_grades(version, data_dir)
    rows, left_out = [], []
    for it in items:
        x = final[it.key]
        if x["verdict"] is None:
            left_out.append(f"{it.run_id}:{it.line.question_id}")
            continue
        v = x["verdict"]
        rows.append(AnswerScore(
            run_id=it.run_id, question_id=it.line.question_id,
            points_covered=sum(p == "covered" for p in v["points"]),
            points_total=len(v["points"]), legally_wrong=v["legally_wrong"],
            correct_judge=correct(v), correct_human=humans.get(it.key),
        ))  # fmt: skip
    io.write_csv(out, rows, AnswerScore)
    n_calls = len(calls)
    mean = lambda k: sum(x[k] for x in calls) / n_calls if n_calls else 0  # noqa: E731
    say(f"wrote {out_name}: {len(rows)} answers graded, {len(left_out)} left out"
        + (f" ({', '.join(left_out[:10])}{' …' if len(left_out) > 10 else ''})" if left_out
           else "") + f"; sha256 {io.sha256_file(out)}")  # fmt: skip
    say(f"{n_calls} judge calls; per call: tokens in {mean('tokens_in'):,.0f}, out "
        f"{mean('tokens_out'):,.0f}, thinking {mean('tokens_thinking'):,.0f}")  # fmt: skip
    if todo:
        say(f"this session: {len(todo)} answers in {wall:.0f} s, "
            f"{wall / len(todo):.2f} s per answer")  # fmt: skip
    return out
