"""Every record in Build specs has a schema, and each survives write-then-read.

All values are fake placeholders (rule 5: no invented law).
"""

import pydantic
import pytest

from lexroute import io
from lexroute import schemas as s

PROV = {
    "source_url": "https://example.invalid/fake",
    "retrieved_at": "2026-11-01T00:00:00Z",
    "source_sha256": "0" * 64,
}

SAMPLES: dict[type, dict] = {
    s.StatuteUnit: {
        **PROV,
        "unit_id": "CC-9001#p2",
        "cite_id": "CC-9001",
        "law": "CC",
        "article": "9001-A",
        "part": 2,
        "book": "IV",
        "title": "VII",
        "chapter": "II",
        "section": None,
        "heading": "FAKE heading",
        "text": "FAKE ARTICLE TEXT for tests only.",
        "cross_refs": ["CC-9002"],
        "validity": "repealed",
        "validity_note": "FAKE: repealed by a placeholder law",
    },
    s.DecisionMeta: {
        **PROV,
        "cite_id": "GR-000001",
        "all_gr_numbers": ["GR-000001", "GR-000002"],
        "date": "2025-03-14",
        "division": "en_banc",
        "ponente": "FAKE, J.",
        "caption": "FAKE v. PLACEHOLDER",
        "criminal_caption": False,
        "civil_relevance": 4,
        "cites": ["CC-9001"],
        "segmentation": "cues",
        "footnotes": ["FAKE footnote citing Art. 9001"],
    },
    s.DecisionPassage: {
        "unit_id": "GR-000001:ruling:3",
        "cite_id": "GR-000001",
        "segment": "ruling",
        "part": 3,
        "text": "FAKE RULING TEXT.",
        "cites": ["CC-9001"],
    },
    s.CitationGraph: {
        "article_to_decisions": {"CC-9001": ["GR-000001"]},
        "decision_to_articles": {"GR-000001": ["CC-9001", "ROC70-2"]},
        "cross_refs": {"CC-9001": ["CC-9002"]},
    },
    s.SourceRow: {
        "source_id": "src-cc",
        "law": "CC",
        "url": "https://example.invalid/cc",
        "retrieved_at": "2026-11-01",
        "raw_path": "data/raw/statutes/cc.html",
        "sha256": "1" * 64,
    },
    s.ScrapeLogRow: {
        "gr_number": "GR-000001",
        "url": "https://example.invalid/gr1",
        "status": "failed",
        "http_code": None,
        "attempts": 2,
        "fetched_at": "2026-11-01T00:00:00Z",
        "raw_path": None,
    },
    s.Seed: {
        "seed_id": "S0142",
        "split": "m0",
        "out_of_scope": False,
        "spec": {
            "writer": "glm-5.2",
            "level": "L2",
            "source_units": ["CC-9001", "CC-9002"],
            "primary_article": "CC-9001",
            "persona": "tenant",
            "question_type": "permission",
            "book": "IV",
            "topic": None,
            "fil_band_target": "mid",
        },
        "stage_a": {
            "situation": "FAKE situation.",
            "legal_issue": "FAKE issue.",
            "answer_points": [
                {"point": "FAKE point one", "source": "CC-9001"},
                {"point": "FAKE point two", "source": "CC-9002"},
            ],
            "banned_terms": ["lessee"],
        },
        "questions": {
            "EN": {"question_id": "S0142-EN", "text": "FAKE question?"},
            "FIL": {
                "question_id": "S0142-FIL",
                "text": "Pwede ba akong i-evict?",
                "generated": "Pwede ba akong i-evict?",
                "cs_ratio": 0.2,
                "cs_band": "mid",
            },
        },
        "checks": {
            "banned_terms_ok": True,
            "necessity": "pass",
            "answerable": True,
            "near_duplicate_of": None,
            "language_ok": True,
            "band_match": True,
            "overlap_en": 0.1,
            "overlap_fil": 0.02,
            "overlap_top10": False,
            "status": "PASS",
            "llm_votes": [
                {
                    "checker": "minimax-m3",
                    "try": 1,
                    "answerable": True,
                    "necessity": "pass",
                    "sufficient_unit": None,
                }
            ],
            "by_try": [
                {
                    "try": 1,
                    "status": "PASS",
                    "failed": [],
                    "band_match": True,
                    "fil_sha256": "0" * 64,
                }
            ],
            "checked_fil_sha256": "0" * 64,
        },
        "review": {
            "naturalness": "fix",
            "equivalent": True,
            "edited": True,
            "reviewer": "A",
            "notes": "FAKE",
            "ratings": [
                {
                    "rater": "CN",
                    "naturalness_en": "pass",
                    "naturalness_fil": "fix",
                    "equivalent": True,
                    "minutes": 1.5,
                    "notes": None,
                }
            ],
        },
        "gold": {"statutes": ["CC-9001", "CC-9002"], "decisions": []},
        "reference": {"answer": None, "rubric_points": [], "signed_off": False},
        "provenance": {
            "corpus_version": "v0c",
            "segmentation": None,
            "stage_a_units": ["CC-9001", "CC-9002"],
            "try": 1,
            "calls": [
                {
                    "at": "2026-11-01T00:00:00Z",
                    "step": "stage_a",
                    "model": "glm-5.2",
                    "provider": "stub",
                    "prompt_version": "qgen_a_v1",
                    "try": 1,
                    "tokens_in": 300,
                    "tokens_out": 120,
                    "tokens_thinking": 900,
                }
            ],
        },
        "history": [{"at": "2026-11-01T00:00:00Z", "step": "P2.6", "change": "edited FIL"}],
    },
    s.CallLogLine: {
        "at": "2026-11-01T00:00:00Z",
        "seed_id": "S0142",
        "step": "stage_b_fil",
        "model": "minimax-m3",
        "provider": "stub",
        "prompt_version": "qgen_b_fil_v1",
        "try": 1,
        "prompt": "FAKE prompt",
        "reply": '{"question": "FAKE?"}',
        "tokens_in": 40,
        "tokens_out": 8,
        "tokens_thinking": 0,
        "latency_ms": 0,
        "error": None,
    },
    s.RunLogLine: {
        "run_id": "C7_test_20261215_a1b2c3d",
        "condition": "C7",
        "split": "test",
        "question_id": "S0142-FIL",
        "seed_id": "S0142",
        "lang": "FIL",
        "route": "R3",
        "router_confidence": 0.71,
        "retrieved": [
            {"unit_id": "CC-9001", "score": 12.5, "rank": 1, "list": "bm25"},
            {"unit_id": "GR-000001:ruling:3", "score": 0.8, "rank": 1, "list": "links"},
        ],
        "context_units": ["CC-9001", "GR-000001:ruling:3"],
        "abstained": False,
        "answer": "FAKE answer [CC-9001].",
        "citations": ["CC-9001"],
        "llm_calls": [
            {
                "purpose": "decompose",
                "model": "stub",
                "provider": "stub",
                "prompt_version": "decompose_v1",
                "tokens_in": 50,
                "tokens_out": 20,
                "tokens_thinking": 0,
                "latency_ms": 3,
            }
        ],
        "retrieval_ops": 6,
        "router_ms": 4,
        "total_ms": 900,
        "hardware": "NVIDIA RTX PRO 6000",
        "error": None,
    },
    s.RegistryRow: {
        "run_id": "C0_m0_20261103_0000000",
        "condition": "C0",
        "split": "m0",
        "step": "P0.3",
        "code_tag": "0000000",
        "config_path": "configs/c0.yaml",
        "config_sha256": "2" * 64,
        "corpus_version": "v0",
        "questions_version": "v0",
        "index_version": "v0",
        "generator": "stub",
        "generator_version": "stub-1",
        "judge": "none",
        "judge_version": "none",
        "hardware": "cpu",
        "started": "2026-11-03T00:00:00Z",
        "finished": "2026-11-03T00:00:01Z",
        "status": "done",
        "n_questions": 0,
        "notes": "dummy",
    },
    s.RetrievalScore: {
        "run_id": "r",
        "question_id": "S0142-EN",
        "condition": "C2",
        "lang": "EN",
        "cs_band": None,
        "level": "L1",
        "recall_at_5": 1.0,
        "recall_at_10": 1.0,
        "ndcg_at_10": 0.6309,
        "mrr": 0.5,
    },
    s.CitationScore: {
        "run_id": "r",
        "question_id": "S0142-EN",
        "n_cited": 2,
        "n_exist": 2,
        "n_in_force": 1,
        "n_in_context": 2,
        "n_supported": None,
        "precision": None,
        "recall": 0.5,
    },
    s.AnswerScore: {
        "run_id": "r",
        "question_id": "S0142-EN",
        "points_covered": 2,
        "points_total": 3,
        "legally_wrong": False,
        "correct_judge": False,
        "correct_human": None,
        "faithfulness": 0.9,
        "relevance": None,
    },
    s.LanguageScore: {
        "run_id": "r",
        "question_id": "S0142-FIL",
        "answer_lang": "FIL",
        "expected_lang": "FIL",
        "match": True,
    },
    s.CostScore: {
        "run_id": "r",
        "question_id": "S0142-FIL",
        "tokens_in": 1000,
        "tokens_out": 300,
        "llm_calls": 2,
        "retrieval_ops": 4,
        "router_ms": 3,
        "total_ms": 1200,
        "gpu_seconds": 1.5,
        "pesos": None,
    },
}

ALL = s.JSONL_RECORDS + s.JSON_RECORDS + s.CSV_RECORDS


def test_every_record_type_has_a_sample():
    assert set(SAMPLES) == set(ALL)


@pytest.mark.parametrize("model", ALL, ids=lambda m: m.__name__)
def test_write_then_read(model, tmp_path):
    rec = model.model_validate(SAMPLES[model])
    if model in s.JSONL_RECORDS:
        p = io.write_jsonl(tmp_path / "x.jsonl", [rec, rec])
        back = io.read_jsonl(p, model)
    elif model in s.JSON_RECORDS:
        p = io.write_json(tmp_path / "x.json", rec)
        back = [io.read_json(p, model)]
    else:
        p = io.write_csv(tmp_path / "x.csv", [rec], model)
        back = io.read_csv(p, model)
        assert p.read_text(encoding="utf-8").splitlines()[0] == ",".join(s.csv_columns(model))
    assert all(b == rec for b in back)


@pytest.mark.parametrize("model", ALL, ids=lambda m: m.__name__)
def test_unknown_field_rejected(model):
    with pytest.raises(pydantic.ValidationError, match="Extra inputs"):
        model.model_validate({**SAMPLES[model], "typo_field": 1})


def test_registry_columns_match_spec():
    spec = (
        "run_id, condition, split, step, code_tag, config_path, config_sha256, corpus_version, "
        "questions_version, index_version, generator, generator_version, judge, judge_version, "
        "hardware, started, finished, status, n_questions, notes"
    ).split(", ")
    assert s.csv_columns(s.RegistryRow) == spec


def test_retrieved_item_uses_list_key():
    item = s.RetrievedItem.model_validate({"unit_id": "u", "score": 1, "rank": 1, "list": "hyde"})
    assert io.to_dict(item) == {"unit_id": "u", "score": 1.0, "rank": 1, "list": "hyde"}


@pytest.mark.parametrize(
    "model, field, bad",
    [
        (s.StatuteUnit, "validity", "valid"),
        (s.DecisionMeta, "division", "fourth"),
        (s.DecisionPassage, "segment", "dissent"),
        (s.RunLogLine, "route", "R4"),
        (s.RunLogLine, "lang", "en"),
        (s.RegistryRow, "status", "ok"),
        (s.Seed, "split", "holdout"),
        (s.Seed, "seed_id", "S142"),
    ],
)
def test_bad_values_rejected(model, field, bad):
    with pytest.raises(pydantic.ValidationError):
        model.model_validate({**SAMPLES[model], field: bad})


def test_seed_question_ids_must_match_seed():
    data = {**SAMPLES[s.Seed], "seed_id": "S0001"}
    with pytest.raises(pydantic.ValidationError, match="must be S0001-EN"):
        s.Seed.model_validate(data)


def test_minimal_seed_at_p2_1():
    seed = s.Seed.model_validate({"seed_id": "S0001", "spec": SAMPLES[s.Seed]["spec"]})
    assert seed.stage_a is None and seed.questions.EN is None and seed.checks.status is None
    assert seed.gold.statutes == [] and seed.review.edited is False
