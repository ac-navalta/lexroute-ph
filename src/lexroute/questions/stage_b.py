"""P2.3 Stage B: situation to questions (Build specs: Stage B prompts; CLAUDE.md rule 7).

Two separate calls to the seed's writer: the English question, then the Filipino one at the
target band. Each prompt is built from four things only: the situation, the persona, the
question type and (Filipino) the band; prompt set v2 adds Stage A's brief (`ask`,
`key_facts`), which Stage A's reply checks keep free of source wording. `prompt_inputs` is
the one place those are read, so no provision text, source ID, legal issue or answer point
can reach a Stage B prompt; a test proves it with a recording stub, for both prompt sets.
"""

from __future__ import annotations

from lexroute.questions import BRIEF_SETS, fill, load_prompt, note
from lexroute.questions.writers import CallLog, current_try, json_call, stage_done
from lexroute.schemas import QuestionEN, QuestionFIL, Seed

PROMPT_EN = "qgen_b_en_v1"
PROMPT_FIL = "qgen_b_fil_v1"
PROMPTS = {
    "v1": (PROMPT_EN, PROMPT_FIL),
    "v2": ("qgen_b_en_v2", "qgen_b_fil_v2"),
    "v3": ("qgen_b_en_v2", "qgen_b_fil_v2"),  # set v3 changes only the check prompt
}
MAX_WORDS = 60  # the prompts ask for under 40; a reply far over that is retried


def prompt_inputs(seed: Seed) -> dict[str, str]:
    """Everything a Stage B prompt may contain."""
    a = seed.stage_a
    inputs = {
        "situation": a.situation,
        "persona": seed.spec.persona,
        "question_type": seed.spec.question_type,
    }
    if seed.provenance.prompts in BRIEF_SETS:
        inputs["ask"] = a.ask or ""
        inputs["key_facts"] = "\n".join(f"- {f}" for f in a.key_facts)
    return inputs


def build_prompts(seed: Seed) -> tuple[str, str]:
    name_en, name_fil = PROMPTS[seed.provenance.prompts]
    base = prompt_inputs(seed)
    en = fill(load_prompt(name_en), **base)
    fil = fill(load_prompt(name_fil), **base, band=seed.spec.fil_band_target)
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
    name_en, name_fil = PROMPTS[seed.provenance.prompts]
    en_prompt, fil_prompt = build_prompts(seed)
    en, problem = json_call(log, backend, seed, "stage_b_en", name_en, en_prompt, reply_problem)
    if en is None:
        return f"English: {problem}"
    fil, problem = json_call(log, backend, seed, "stage_b_fil", name_fil, fil_prompt, reply_problem)
    if fil is None:
        return f"Filipino: {problem}"
    sid = seed.seed_id
    fil_text = fil["question"].strip()
    seed.questions.EN = QuestionEN(question_id=f"{sid}-EN", text=en["question"].strip())
    seed.questions.FIL = QuestionFIL(question_id=f"{sid}-FIL", text=fil_text, generated=fil_text)
    seed.review.edited = False
    note(seed, "P2.3", f"stage B try {seed.provenance.try_} by {backend.model}")
    return None
