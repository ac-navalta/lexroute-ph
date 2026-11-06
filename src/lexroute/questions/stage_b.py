"""P2.3 Stage B: situation to questions (Build specs: Stage B prompts; CLAUDE.md rule 7).

Two separate calls to the seed's writer: the English question, then the Filipino one at the
target band. Each prompt is built from four things only: the situation, the persona, the
question type and (Filipino) the band. `prompt_inputs` is the one place those are read, so
no provision text, source ID, legal issue or answer point can reach a Stage B prompt; a test
proves it with a recording stub.
"""

from __future__ import annotations

from lexroute.questions import fill, load_prompt, note
from lexroute.questions.writers import CallLog, current_try, json_call, stage_done
from lexroute.schemas import QuestionEN, QuestionFIL, Seed

PROMPT_EN = "qgen_b_en_v1"
PROMPT_FIL = "qgen_b_fil_v1"
MAX_WORDS = 60  # the prompts ask for under 40; a reply far over that is retried


def prompt_inputs(seed: Seed) -> dict[str, str]:
    """Everything a Stage B prompt may contain."""
    return {
        "situation": seed.stage_a.situation,
        "persona": seed.spec.persona,
        "question_type": seed.spec.question_type,
    }


def build_prompts(seed: Seed) -> tuple[str, str]:
    base = prompt_inputs(seed)
    en = fill(load_prompt(PROMPT_EN), **base)
    fil = fill(load_prompt(PROMPT_FIL), **base, band=seed.spec.fil_band_target)
    return en, fil


def reply_problem(data) -> str | None:
    if not isinstance(data, dict) or not isinstance(data.get("question"), str):
        return "no question"
    q = data["question"].strip()
    if not q:
        return "an empty question"
    if len(q.split()) > MAX_WORDS:
        return f"a question of {len(q.split())} words (the prompt asks for under 40)"
    return None


def needs_stage_b(seed: Seed) -> bool:
    if seed.stage_a is None or seed.checks.status == "DROP":
        return False
    q = seed.questions
    if q.EN is None or q.FIL is None:
        return True
    if seed.checks.status != "REGENERATE":
        return False
    t = current_try(seed)
    return not (t == seed.provenance.try_ and stage_done(seed, "stage_b_fil"))


def run_seed(seed: Seed, backend, log: CallLog) -> str | None:
    """Stage B for one seed; returns a problem, or None when it has both questions."""
    seed.provenance.try_ = current_try(seed)
    en_prompt, fil_prompt = build_prompts(seed)
    en, problem = json_call(log, backend, seed, "stage_b_en", PROMPT_EN, en_prompt, reply_problem)
    if en is None:
        return f"English: {problem}"
    fil, problem = json_call(
        log, backend, seed, "stage_b_fil", PROMPT_FIL, fil_prompt, reply_problem
    )
    if fil is None:
        return f"Filipino: {problem}"
    sid = seed.seed_id
    fil_text = fil["question"].strip()
    seed.questions.EN = QuestionEN(question_id=f"{sid}-EN", text=en["question"].strip())
    seed.questions.FIL = QuestionFIL(question_id=f"{sid}-FIL", text=fil_text, generated=fil_text)
    seed.review.edited = False
    note(seed, "P2.3", f"stage B try {seed.provenance.try_} by {backend.model}")
    return None
