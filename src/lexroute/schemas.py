"""One record type per file shape in Build specs (Corpus schemas; Question and run schemas).

Field names are the contract. Every model forbids unknown fields, so a typo in a
writer or a hand-edited file fails loudly instead of silently adding a column.
Fields that are filled at a later runbook step are optional and default to None
(or an empty list), so a seed can be written at P2.1 and grow as steps run.
"""

from __future__ import annotations

import datetime as dt
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

# Shared value sets ----------------------------------------------------------

Validity = Literal["in_force", "amended", "repealed", "unverified"]
Division = Literal["en_banc", "first", "second", "third"]
Segment = Literal["facts", "issues", "ruling", "other"]
Split = Literal["train", "dev", "test", "m0"]
Level = Literal["L1", "L2", "L3"]
Band = Literal["low", "mid", "high"]
Condition = Literal["C0", "C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8"]
Route = Literal["R1", "R2", "R3", "none"]
Lang = Literal["EN", "FIL"]
RunStatus = Literal["planned", "running", "done", "failed"]

SEED_ID = r"^S\d{4}$"


class Record(BaseModel):
    """Base for every record: unknown fields are an error."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)


# Corpus schemas (P1.2-P1.6) -------------------------------------------------


class Provenance(Record):
    source_url: str
    retrieved_at: str
    source_sha256: str


class StatuteUnit(Provenance):
    """`data/statutes_vN.jsonl`: one line per article (or article part)."""

    unit_id: str
    cite_id: str
    type: Literal["statute"] = "statute"
    law: str
    article: str
    part: int | None = None
    book: str | None = None
    title: str | None = None
    chapter: str | None = None
    section: str | None = None
    heading: str | None = None
    text: str
    cross_refs: list[str] = Field(default_factory=list)
    validity: Validity = "unverified"
    validity_note: str | None = None


class DecisionMeta(Provenance):
    """`data/decisions_meta_vN.jsonl`: one line per decision."""

    cite_id: str
    all_gr_numbers: list[str]
    date: dt.date
    division: Division
    ponente: str
    caption: str
    criminal_caption: bool
    civil_relevance: int = Field(ge=0)
    cites: list[str] = Field(default_factory=list)
    segmentation: Literal["cues", "fallback"]
    footnotes: list[str] = Field(default_factory=list)


class DecisionPassage(Record):
    """`data/decisions_vN.jsonl`: one line per passage."""

    unit_id: str
    cite_id: str
    type: Literal["decision"] = "decision"
    segment: Segment
    part: int = Field(ge=1)
    text: str
    cites: list[str] = Field(default_factory=list)


class CitationGraph(Record):
    """`data/graph_vN.json`."""

    article_to_decisions: dict[str, list[str]] = Field(default_factory=dict)
    decision_to_articles: dict[str, list[str]] = Field(default_factory=dict)
    cross_refs: dict[str, list[str]] = Field(default_factory=dict)


class SourceRow(Record):
    """`data/sources.csv`."""

    source_id: str
    law: str
    url: str
    retrieved_at: str
    raw_path: str
    sha256: str


class ScrapeLogRow(Record):
    """`data/scrape_log_vN.csv`."""

    gr_number: str
    url: str
    status: Literal["ok", "failed", "skipped_robots"]
    http_code: int | None = None
    attempts: int = Field(ge=0)
    fetched_at: str
    raw_path: str | None = None


# Seed record (P2) -----------------------------------------------------------


QuestionType = Literal["definition", "permission", "procedure", "consequence"]
Naturalness = Literal["pass", "fix", "reject"]
Status = Literal["PASS", "REGENERATE", "RELABEL", "DROP"]


class SeedSpec(Record):
    writer: str  # a key in configs/models.yaml with the `writing` role
    level: Level
    source_units: list[str] = Field(default_factory=list)
    primary_article: str | None = None
    persona: str
    question_type: QuestionType
    book: str | None = None
    topic: str | None = None  # out-of-scope seeds only
    fil_band_target: Band


class AnswerPoint(Record):
    point: str
    source: str | None = None  # the cite_id the point rests on; None for the out-of-scope point


class StageA(Record):
    situation: str
    legal_issue: str
    answer_points: list[AnswerPoint]
    banned_terms: list[str] = Field(default_factory=list)
    # Prompt set v2 only (Build specs, Prompt set v2): the brief both Stage B calls receive.
    ask: str | None = None
    key_facts: list[str] = Field(default_factory=list)


class QuestionEN(Record):
    question_id: str
    text: str


class QuestionFIL(Record):
    question_id: str
    text: str
    generated: str | None = None  # what Stage B wrote; `text` may be edited at P2.6
    cs_ratio: float | None = Field(default=None, ge=0, le=1)
    cs_band: Band | None = None


class Questions(Record):
    EN: QuestionEN | None = None
    FIL: QuestionFIL | None = None


class LlmVote(Record):
    """One writer's answerability and necessity verdict on one try (P2.4)."""

    checker: str
    try_: int = Field(alias="try", ge=1)
    answerable: bool | None = None
    necessity: Literal["pass", "fail", "n/a"]
    sufficient_unit: str | None = None  # the one unit that covered every point, if any


class TryResult(Record):
    """The checks' outcome for one generation try (the writer report reads these)."""

    try_: int = Field(alias="try", ge=1)
    status: Status
    failed: list[str] = Field(default_factory=list)
    band_match: bool | None = None
    fil_sha256: str | None = None


class Checks(Record):
    banned_terms_ok: bool | None = None
    necessity: Literal["pass", "fail", "n/a"] | None = None
    answerable: bool | None = None
    near_duplicate_of: str | None = None
    language_ok: bool | None = None
    band_match: bool | None = None
    overlap_en: float | None = None
    overlap_fil: float | None = None
    overlap_top10: bool | None = None
    status: Status | None = None
    llm_votes: list[LlmVote] = Field(default_factory=list)
    by_try: list[TryResult] = Field(default_factory=list)
    checked_fil_sha256: str | None = None  # the Filipino text these fields describe


class Rating(Record):
    """One blind rater's judgment of one seed (M0-scale rating tabs, P2.4a)."""

    rater: str
    naturalness_en: Naturalness | None = None
    naturalness_fil: Naturalness | None = None
    equivalent: bool | None = None
    minutes: float | None = Field(default=None, ge=0)
    notes: str | None = None


class Review(Record):
    naturalness: Naturalness | None = None
    equivalent: bool | None = None
    edited: bool = False
    reviewer: str | None = None
    notes: str | None = None
    ratings: list[Rating] = Field(default_factory=list)


class Gold(Record):
    statutes: list[str] = Field(default_factory=list)
    decisions: list[str] = Field(default_factory=list)


class Reference(Record):
    answer: str | None = None
    rubric_points: list[str] = Field(default_factory=list)
    signed_off: bool = False


class GenCall(Record):
    """One LLM call's counts in `provenance.calls` (the full text is in the call log)."""

    at: str
    step: Literal["stage_a", "stage_b_en", "stage_b_fil", "check"]
    model: str
    provider: str
    prompt_version: str
    try_: int = Field(alias="try", ge=1)
    tokens_in: int = Field(ge=0)
    tokens_out: int = Field(ge=0)
    tokens_thinking: int = Field(default=0, ge=0)


class SeedProvenance(Record):
    corpus_version: str | None = None
    prompts: Literal["v1", "v2", "v3"] = "v1"  # the prompt set (Build specs, Prompt sets)
    planned_after: str | None = None  # `questions plan --after vA`: the M0 rerun (P2.4a)
    segmentation: Literal["cues", "fallback"] | None = None  # L3 seeds: the decision's
    stage_a_units: list[str] = Field(default_factory=list)
    try_: int = Field(default=1, alias="try", ge=1)
    calls: list[GenCall] = Field(default_factory=list)


class CallLogLine(Record):
    """`data/qgen_calls_vN.jsonl`: one line per LLM call in P2.2-P2.4, appended."""

    at: str
    seed_id: str = Field(pattern=SEED_ID)
    step: Literal["stage_a", "stage_b_en", "stage_b_fil", "check"]
    model: str
    provider: str
    prompt_version: str
    try_: int = Field(alias="try", ge=1)
    prompt: str
    reply: str | None = None
    tokens_in: int = Field(default=0, ge=0)
    tokens_out: int = Field(default=0, ge=0)
    tokens_thinking: int = Field(default=0, ge=0)
    latency_ms: int = Field(default=0, ge=0)
    error: str | None = None


class HistoryEntry(Record):
    at: str
    step: str
    change: str


class Seed(Record):
    """`data/questions_vN.jsonl` and the split files: one line per seed, both languages."""

    seed_id: str = Field(pattern=SEED_ID)
    split: Split | None = None
    out_of_scope: bool = False
    spec: SeedSpec
    stage_a: StageA | None = None
    questions: Questions = Field(default_factory=Questions)
    checks: Checks = Field(default_factory=Checks)
    review: Review = Field(default_factory=Review)
    gold: Gold = Field(default_factory=Gold)
    reference: Reference = Field(default_factory=Reference)
    provenance: SeedProvenance = Field(default_factory=SeedProvenance)
    history: list[HistoryEntry] = Field(default_factory=list)

    @model_validator(mode="after")
    def _question_ids_match_seed(self) -> Seed:
        for lang in ("EN", "FIL"):
            q = getattr(self.questions, lang)
            if q is not None and q.question_id != f"{self.seed_id}-{lang}":
                raise ValueError(
                    f"questions.{lang}.question_id must be {self.seed_id}-{lang}, "
                    f"got {q.question_id}"
                )
        return self


# Run log line (P3.6, M0.1, P5.1, P6.3) --------------------------------------


class RetrievedItem(Record):
    unit_id: str
    score: float
    rank: int = Field(ge=1)
    list_: str = Field(alias="list")  # bm25, dense, rewrite, hyde, sub1, links, ...


class LlmCall(Record):
    purpose: Literal["rewrite", "hyde", "decompose", "answer"]
    model: str
    provider: str = "unknown"  # `vllm` or the API host
    prompt_version: str
    tokens_in: int = Field(ge=0)
    tokens_out: int = Field(ge=0)
    tokens_thinking: int = Field(default=0, ge=0)
    latency_ms: int = Field(ge=0)
    finish_reason: str = "stop"  # stop, or length when cut off at the token cap


class RunLogLine(Record):
    """`runs/<run_id>.jsonl`: one line per question per run."""

    run_id: str
    condition: Condition
    split: Split
    question_id: str
    # The text the run asked, word for word. A seed file is rewritten by `check` and
    # `sheet pull`, so the log, not the file, says what was answered (null before 2026-11-15).
    question: str | None = None
    seed_id: str = Field(pattern=SEED_ID)
    lang: Lang
    route: Route
    router_confidence: float | None = None
    retrieved: list[RetrievedItem] = Field(default_factory=list)
    context_units: list[str] = Field(default_factory=list)
    # Router features by their Build specs names (null for C0); probe fields null unless the
    # router computed them. `queries`: the generated search text by name (rewrite, hyde, sub1).
    features: dict[str, Any] | None = None
    queries: dict[str, str] = Field(default_factory=dict)
    abstained: bool = False
    answer: str | None = None
    citations: list[str] = Field(default_factory=list)
    llm_calls: list[LlmCall] = Field(default_factory=list)
    retrieval_ops: int = Field(default=0, ge=0)
    router_ms: int = Field(default=0, ge=0)
    total_ms: int = Field(default=0, ge=0)
    hardware: str
    error: str | None = None


# Registry row (P0.3) --------------------------------------------------------


class RegistryRow(Record):
    """One row of `runs/registry.csv`. Column order is the field order."""

    run_id: str
    condition: Condition
    split: Split
    step: str
    code_tag: str
    config_path: str
    config_sha256: str
    corpus_version: str
    questions_version: str
    index_version: str
    generator: str
    generator_version: str
    judge: str | None = None
    judge_version: str | None = None
    hardware: str
    started: str | None = None
    finished: str | None = None
    status: RunStatus = "planned"
    n_questions: int | None = Field(default=None, ge=0)
    notes: str | None = None


# Score files (P7) ----------------------------------------------------------


class RetrievalScore(Record):
    """`scores/retrieval_vN.csv`. Metrics are None for questions with no gold."""

    run_id: str
    question_id: str
    condition: Condition
    lang: Lang
    cs_band: Band | None = None
    level: Level
    recall_at_5: float | None = None
    recall_at_10: float | None = None
    ndcg_at_10: float | None = None
    mrr: float | None = None


class CitationScore(Record):
    """`scores/citations_vN.csv`."""

    run_id: str
    question_id: str
    n_cited: int = Field(ge=0)
    n_exist: int = Field(ge=0)
    n_in_force: int = Field(ge=0)
    n_in_context: int = Field(ge=0)
    n_supported: int | None = Field(default=None, ge=0)
    precision: float | None = None
    recall: float | None = None


class AnswerScore(Record):
    """`scores/answers_vN.csv`."""

    run_id: str
    question_id: str
    points_covered: int = Field(ge=0)
    points_total: int = Field(ge=0)
    legally_wrong: bool
    correct_judge: bool
    correct_human: bool | None = None  # blank unless sampled
    faithfulness: float | None = None
    relevance: float | None = None


class LanguageScore(Record):
    """`scores/language_vN.csv`."""

    run_id: str
    question_id: str
    answer_lang: str
    expected_lang: str
    match: bool


class CostScore(Record):
    """`scores/cost_vN.csv`."""

    run_id: str
    question_id: str
    tokens_in: int = Field(ge=0)
    tokens_out: int = Field(ge=0)
    llm_calls: int = Field(ge=0)
    retrieval_ops: int = Field(ge=0)
    router_ms: int = Field(ge=0)
    total_ms: int = Field(ge=0)
    gpu_seconds: float | None = None
    pesos: float | None = None


# Which record each file holds, and in what format.
JSONL_RECORDS: tuple[type[Record], ...] = (
    StatuteUnit,
    DecisionMeta,
    DecisionPassage,
    Seed,
    CallLogLine,
    RunLogLine,
)
JSON_RECORDS: tuple[type[Record], ...] = (CitationGraph,)
CSV_RECORDS: tuple[type[Record], ...] = (
    SourceRow,
    ScrapeLogRow,
    RegistryRow,
    RetrievalScore,
    CitationScore,
    AnswerScore,
    LanguageScore,
    CostScore,
)


def csv_columns(model: type[Record]) -> list[str]:
    """CSV column names for a record type, in field order (aliases applied)."""
    return [f.alias or name for name, f in model.model_fields.items()]
