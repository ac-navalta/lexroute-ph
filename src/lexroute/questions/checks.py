"""P2.4: the six automatic checks, overlap, and each seed's status (Build specs: Design's six
checks; The generation loop; Necessity and answerability check).

Cheap checks run on every target seed: banned terms, language ID, band match (the code-switch
counter) and overlap. The near-duplicate check embeds every question with bge-m3 (on Colab).
The LLM checks (answerability, and necessity for L2/L3) run on the English question only, by
the other writer; with `--checker all` the seed's own writer is also run, for the record. In a
version with one writer (`--checker own`) the seed's own writer gives the verdict. They run only
where the current try has no votes yet, so a recheck after a sheet edit makes no call.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Protocol

import numpy as np

from lexroute.llm.base import LLMBackend
from lexroute.progress import Progress
from lexroute.questions import CHECK_PROMPT, fill, load_prompt, note
from lexroute.questions.codeswitch import count, language_of
from lexroute.questions.overlap import rouge_l, top_share
from lexroute.questions.plan import Article
from lexroute.questions.stage_a import contains_banned
from lexroute.questions.writers import CallLog, StopRun, json_call, other_writer
from lexroute.schemas import AnswerPoint, DecisionPassage, LlmVote, Seed, TryResult

PROMPT = "check_v1"  # prompt sets v1 and v2; set v3 uses check_v2 (CHECK_PROMPT)
NEAR_DUPLICATE = 0.90
MAX_TRIES = 3
CHECK_NAMES = (
    "banned_terms",
    "language",
    "band_match",
    "near_duplicate",
    "answerable",
    "necessity",
)


class Encoder(Protocol):
    def encode(self, texts: list[str]) -> np.ndarray: ...


def make_encoder(embedder: str) -> Encoder:  # pragma: no cover - needs the dense extra
    from lexroute.index.dense import SentenceTransformerEncoder, extra_installed

    if not extra_installed():
        raise RuntimeError(
            "the near-duplicate check needs bge-m3 and the `dense` extra: run `questions check` "
            "on Colab (run sheet RS-06)"
        )
    return SentenceTransformerEncoder(embedder)


def fil_sha(seed: Seed) -> str:
    return hashlib.sha256(seed.questions.FIL.text.encode("utf-8")).hexdigest()


@dataclass
class Context:
    articles: dict[str, Article]
    passages: dict[str, DecisionPassage]
    backends: dict[str, LLMBackend]
    writers: list[str]
    checker: str  # "other", "all" or "own" (a version with one writer)
    log: CallLog
    encoder: Encoder
    llm_failures: list[tuple[str, str]] = field(default_factory=list)


def unit_text(uid: str, ctx: Context) -> tuple[str, str]:
    """(cite_id, text) of a unit Stage A read."""
    if uid in ctx.articles:
        return uid, ctx.articles[uid].text
    p = ctx.passages[uid]
    return p.cite_id, p.text


def gold_groups(seed: Seed, ctx: Context) -> dict[str, list[str]]:
    """The seed's gold units by cite_id: an article, or a decision's passages Stage A read."""
    groups: dict[str, list[str]] = {}
    for uid in seed.provenance.stage_a_units:
        cid, _ = unit_text(uid, ctx)
        groups.setdefault(cid, []).append(uid)
    return groups


def prompt_of(seed: Seed) -> str:
    """The check prompt of the seed's prompt set (`check_v1`, or `check_v2` from set v3)."""
    return CHECK_PROMPT[seed.provenance.prompts]


def check_prompt(seed: Seed, uids: list[str], ctx: Context) -> str:
    """Under `check_v1` each required point carries its source ID (`point [CC-1670]`). For the
    necessity check that gives the answer away: shown one source, the checker can see that a
    point is tagged with the other one. From `check_v2` (prompt set v3) the points are shown
    bare, so the verdict rests on what the sources say."""
    name = prompt_of(seed)
    sources = "\n\n".join(f"[{c}] {t}" for c, t in (unit_text(u, ctx) for u in uids))
    tagged = name == PROMPT
    points = "\n".join(
        f"{i}. {p.point}" + (f" [{p.source}]" if tagged else "")
        for i, p in enumerate(seed.stage_a.answer_points, 1)
    )
    return fill(
        load_prompt(name), question=seed.questions.EN.text, sources=sources, answer_points=points
    )


def _reply_problem(data) -> str | None:
    if not isinstance(data, dict) or not isinstance(data.get("all_supported"), bool):
        return "no all_supported true/false"
    return None


def vote(seed: Seed, checker: str, ctx: Context) -> LlmVote | None:
    """One writer's answerability and (L2/L3) necessity verdict; None if a call failed."""
    backend = ctx.backends[checker]
    groups = gold_groups(seed, ctx)
    every = [u for uids in groups.values() for u in uids]
    name = prompt_of(seed)
    data, problem = json_call(
        ctx.log, backend, seed, "check", name, check_prompt(seed, every, ctx), _reply_problem
    )
    if data is None:
        ctx.llm_failures.append((seed.seed_id, f"{checker}: answerability: {problem}"))
        return None
    answerable = data["all_supported"]
    necessity, sufficient = "n/a", None
    if seed.spec.level in ("L2", "L3"):
        necessity = "pass"
        for cid, uids in groups.items():
            data, problem = json_call(
                ctx.log,
                backend,
                seed,
                "check",
                name,
                check_prompt(seed, uids, ctx),
                _reply_problem,
            )
            if data is None:
                ctx.llm_failures.append((seed.seed_id, f"{checker}: necessity {cid}: {problem}"))
                return None
            if data["all_supported"]:
                necessity, sufficient = "fail", cid
                break
    return LlmVote(
        checker=checker,
        try_=seed.provenance.try_,
        answerable=answerable,
        necessity=necessity,
        sufficient_unit=sufficient,
    )


def checkers_for(seed: Seed, writers: list[str], checker: str) -> list[str]:
    """Who votes on a seed; the first one's vote is the verdict. `other`: the other writer.
    `all`: the other writer, then the seed's own (for the record). `own`: the seed's own
    writer, for a version with one writer, where there is no other writer to ask."""
    own = seed.spec.writer
    if checker == "own":
        return [own]
    return [other_writer(own, writers)] + ([own] if checker == "all" else [])


def checker_problem(writers: list[str], checker: str) -> str | None:
    """Why `--checker` doesn't fit the version's writers, or None if it does."""
    if len(writers) == 1 and checker != "own":
        return (
            f"this version has one writer ({writers[0]}), so no other writer can run the "
            "checks; use --checker own (the writer checks its own seeds)"
        )
    if len(writers) != 1 and checker == "own":
        return (
            f"--checker own is for a version with one writer; this one has "
            f"{', '.join(writers)} (use other or all)"
        )
    return None


def run_llm_checks(seed: Seed, ctx: Context) -> bool:
    """Votes for the current try (only those missing); False if a call failed."""
    if seed.out_of_scope:
        return True
    checkers = checkers_for(seed, ctx.writers, ctx.checker)
    have = {(v.checker, v.try_) for v in seed.checks.llm_votes}
    ok = True
    for c in checkers:
        if (c, seed.provenance.try_) in have:
            continue
        v = vote(seed, c, ctx)
        if v is None:
            ok = False
            continue
        seed.checks.llm_votes.append(v)
    return ok


def verdict(seed: Seed, writers: list[str], checker: str = "other") -> LlmVote | None:
    """The vote that counts on the current try: the other writer's, or with `own` (a version
    with one writer) the seed's own writer's."""
    judge = checkers_for(seed, writers, checker)[0]
    for v in seed.checks.llm_votes:
        if v.checker == judge and v.try_ == seed.provenance.try_:
            return v
    return None


def cheap_checks(seed: Seed, ctx: Context) -> None:
    ch, q = seed.checks, seed.questions
    banned = seed.stage_a.banned_terms
    ch.banned_terms_ok = not (
        contains_banned(q.EN.text, banned) or contains_banned(q.FIL.text, banned)
    )
    ch.language_ok = language_of(q.EN.text)[0] == "EN" and language_of(q.FIL.text)[0] == "TL"
    cs = count(q.FIL.text)
    q.FIL.cs_ratio, q.FIL.cs_band = cs.ratio, cs.band
    ch.band_match = cs.band == seed.spec.fil_band_target
    if seed.out_of_scope:
        ch.overlap_en = ch.overlap_fil = None
        return
    source = "\n".join(unit_text(u, ctx)[1] for u in seed.provenance.stage_a_units)
    ch.overlap_en, ch.overlap_fil = rouge_l(q.EN.text, source), rouge_l(q.FIL.text, source)


def near_duplicates(seeds: list[Seed], encoder: Encoder) -> dict[str, str]:
    """For each language, every pair at cosine >= 0.90: the higher seed ID -> the lower."""
    live = sorted(
        (s for s in seeds if s.checks.status != "DROP" and s.questions.EN and s.questions.FIL),
        key=lambda s: s.seed_id,
    )
    dup: dict[str, str] = {}
    for lang in ("EN", "FIL"):
        texts = [getattr(s.questions, lang).text for s in live]
        if len(texts) < 2:
            continue
        emb = np.asarray(encoder.encode(texts), dtype=np.float64)
        emb /= np.linalg.norm(emb, axis=1, keepdims=True)
        sims = emb @ emb.T
        for j in range(len(live)):
            for i in range(j):
                if sims[i, j] >= NEAR_DUPLICATE - 1e-9 and live[j].seed_id not in dup:
                    dup[live[j].seed_id] = live[i].seed_id
    return dup


def relabel(seed: Seed, unit: str) -> None:
    """Necessity failed: the seed becomes L1 on the one article that covered every point."""
    old = seed.spec.level
    seed.spec.level = "L1"
    seed.spec.source_units = [unit]
    seed.spec.primary_article = unit
    seed.gold.statutes = [unit]
    seed.provenance.stage_a_units = [unit]
    seed.provenance.segmentation = None
    seed.stage_a.answer_points = [
        AnswerPoint(point=p.point, source=unit) for p in seed.stage_a.answer_points
    ]
    note(seed, "P2.4", f"relabelled {old} -> L1 on {unit} (necessity failed)")


def decide(seed: Seed, ctx: Context, dup_of: str | None) -> None:
    """Set the status for the current try (Build specs: The generation loop, Status)."""
    ch = seed.checks
    ch.near_duplicate_of = dup_of
    v = None if seed.out_of_scope else verdict(seed, ctx.writers, ctx.checker)
    ch.answerable = None if seed.out_of_scope else (v.answerable if v else None)
    ch.necessity = (
        "n/a" if seed.out_of_scope or seed.spec.level == "L1" else (v.necessity if v else None)
    )
    failed = [
        name
        for name, bad in (
            ("banned_terms", ch.banned_terms_ok is False),
            ("language", ch.language_ok is False),
            ("band_match", ch.band_match is False),
            ("near_duplicate", dup_of is not None),
            ("answerable", ch.answerable is False),
            ("necessity", ch.necessity == "fail"),
        )
        if bad
    ]
    if ch.necessity == "fail":
        if v.sufficient_unit in ctx.articles:
            status = "RELABEL"
        else:
            status = "DROP"
            note(
                seed,
                "P2.4",
                f"dropped: only the decision {v.sufficient_unit} covered every "
                "point (necessity failed)",
            )
    elif failed:
        status = "REGENERATE"
        if seed.provenance.try_ >= MAX_TRIES:
            status = "DROP"
            note(
                seed,
                "P2.4",
                f"dropped: still failing on try {seed.provenance.try_} ({', '.join(failed)})",
            )
    else:
        status = "PASS"
    # Each try's record is written once, by its first check, so it describes the writer's
    # own output; a recheck after a reviewer's edit updates the status but not the record.
    if not any(t.try_ == seed.provenance.try_ for t in ch.by_try):
        ch.by_try.append(
            TryResult(
                try_=seed.provenance.try_,
                status=status,
                failed=failed,
                band_match=ch.band_match,
                fil_sha256=fil_sha(seed),
            )
        )
        ch.by_try.sort(key=lambda t: t.try_)
    ch.checked_fil_sha256 = fil_sha(seed)
    ch.status = status
    if status == "RELABEL":
        relabel(seed, v.sufficient_unit)
    note(
        seed,
        "P2.4",
        f"checked try {seed.provenance.try_}: {status}"
        + (f" ({', '.join(failed)})" if failed else ""),
    )


def is_target(seed: Seed, changed_only: bool) -> bool:
    if seed.questions.EN is None or seed.questions.FIL is None or seed.stage_a is None:
        return False
    if seed.checks.status == "DROP":
        return False
    return not changed_only or seed.checks.checked_fil_sha256 != fil_sha(seed)


def update_overlap_flags(seeds: list[Seed]) -> None:
    ins = [s for s in seeds if not s.out_of_scope and s.checks.overlap_en is not None]
    top_en = top_share({s.seed_id: s.checks.overlap_en for s in ins})
    top_fil = top_share({s.seed_id: s.checks.overlap_fil for s in ins})
    for s in ins:
        s.checks.overlap_top10 = s.seed_id in top_en or s.seed_id in top_fil


@dataclass
class CheckRun:
    targets: int = 0
    checked: int = 0
    left: int = 0
    llm_calls_needed: bool = False


def needs_votes(seed: Seed, ctx_writers: list[str], checker: str) -> bool:
    if seed.out_of_scope:
        return False
    want = checkers_for(seed, ctx_writers, checker)
    have = {(v.checker, v.try_) for v in seed.checks.llm_votes}
    return any((c, seed.provenance.try_) not in have for c in want)


def run(seeds: list[Seed], ctx: Context, changed_only: bool, limit: int | None, save) -> CheckRun:
    """Check the target seeds, saving after each one's LLM checks; then near-duplicates,
    statuses and the overlap flags for the batch."""
    targets = [s for s in seeds if is_target(s, changed_only)]
    batch = targets if limit is None else targets[:limit]
    res = CheckRun(targets=len(targets), left=len(targets) - len(batch))
    ready = []
    with Progress(len(batch)) as bar:
        for seed in batch:
            bar.start(f"{seed.seed_id} ({seed.spec.writer})", "checking")
            try:
                cheap_checks(seed, ctx)
                voted = run_llm_checks(seed, ctx)
            except StopRun:
                bar.stopped()  # the command prints why, once
                raise
            if voted and (seed.out_of_scope or verdict(seed, ctx.writers, ctx.checker)):
                ready.append(seed)
            save(seeds)
            band = seed.questions.FIL.cs_band
            summary = f"band {band} ({'hit' if seed.checks.band_match else 'miss'})"
            if voted:
                bar.done(summary + ("; out of scope" if seed.out_of_scope else "; votes in"))
            else:
                bar.failed(summary + "; a vote call failed (rerun to retry it)")
    print("near-duplicates: comparing every pair of questions ...", flush=True)
    dup = near_duplicates(seeds, ctx.encoder)
    for seed in ready:
        decide(seed, ctx, dup.get(seed.seed_id))
        res.checked += 1
    update_overlap_flags(seeds)
    save(seeds)
    return res
