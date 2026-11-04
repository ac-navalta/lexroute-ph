"""BM25 (Build specs: BM25 index; P1.6): tokenizer, hand-computed scores, files."""

import json
import math

import numpy as np
import pytest

from lexroute.index import Unit, bm25, staging_dir
from lexroute.index.bm25 import Bm25Index, build, idf, tokenize

K1, B = 1.2, 0.75


def _units(*texts):
    return [Unit(f"CC-90{i:02d}", f"CC-90{i:02d}", "statute", t) for i, t in enumerate(texts, 1)]


# Tokenizer --------------------------------------------------------------------


def test_stopword_list_is_lucenes_33_words():
    assert len(bm25.STOPWORDS) == 33
    assert {"the", "of", "not", "no", "with"} <= bm25.STOPWORDS
    assert "shall" not in bm25.STOPWORDS


def test_tokenize_casefolds_splits_on_punctuation_and_drops_stopwords():
    assert tokenize("The LESSEE shall pay the Rent.") == ["lessee", "shall", "pay", "rent"]
    # Hyphens, apostrophes and underscores split; digits stay; letters keep their accents.
    assert tokenize("Art. 1673-A: the Court’s ruling_x, Niño") == [
        "art",
        "1673",
        "court",
        "s",
        "ruling",
        "x",
        "niño",
    ]
    assert tokenize("") == [] and tokenize("of the and") == []


# Hand-computed scores -----------------------------------------------------------
#
# Three units, k1 = 1.2, b = 0.75. Tokens after stopwords:
#   u1 "FAKE lessor lessee lessee"  -> fake lessor lessee lessee   dl = 4
#   u2 "FAKE lessee pays rent"      -> fake lessee pays rent       dl = 4
#   u3 "FAKE rent"                  -> fake rent                   dl = 2
# N = 3, avgdl = 10 / 3.  Query "the lessee and rent" -> lessee, rent.
# idf(lessee) = idf(rent) = ln(1 + (3 - 2 + 0.5) / (2 + 0.5)) = ln(1.6) = 0.4700036
# Length factor K = k1 * (1 - b + b * dl / avgdl):
#   dl = 4: 1.2 * (0.25 + 0.75 * 1.2) = 1.38;   dl = 2: 1.2 * (0.25 + 0.75 * 0.6) = 0.84
#   u1: lessee tf 2 -> ln1.6 * 2 * 2.2 / (2 + 1.38)          = ln1.6 * 1.3017751 = 0.6118390
#   u2: lessee tf 1 + rent tf 1 -> 2 * ln1.6 * 2.2 / 2.38    = ln1.6 * 1.8487395 = 0.8689143
#   u3: rent tf 1 -> ln1.6 * 2.2 / 1.84                      = ln1.6 * 1.1956522 = 0.5619609
# Ranking: u2, u1, u3.

LN16 = math.log(1.6)
EXPECTED = {
    "CC-9002": LN16 * 2 * 2.2 / 2.38,
    "CC-9001": LN16 * 4.4 / 3.38,
    "CC-9003": LN16 * 2.2 / 1.84,
}


@pytest.fixture
def tiny():
    return Bm25Index.from_build(
        build(_units("FAKE lessor lessee lessee", "FAKE lessee pays rent", "FAKE rent"))
    )


def test_idf_is_lucenes_and_never_negative():
    assert idf(3, 2) == pytest.approx(0.4700036, abs=1e-7)
    assert idf(3, 3) == pytest.approx(math.log(8 / 7))  # a term in every unit still counts > 0
    assert idf(3, 3) > 0


def test_hand_computed_scores_and_ranking(tiny):
    hits = tiny.search("the lessee and rent", K1, B)
    assert [h.unit_id for h in hits] == ["CC-9002", "CC-9001", "CC-9003"]
    for h in hits:
        assert h.score == pytest.approx(EXPECTED[h.unit_id], rel=1e-12)
    assert [round(h.score, 7) for h in hits] == [0.8689143, 0.6118390, 0.5619609]


def test_repeated_query_terms_count_once(tiny):
    once = tiny.search("lessee rent", K1, B)
    twice = tiny.search("lessee lessee rent RENT", K1, B)
    assert [(h.unit_id, h.score) for h in once] == [(h.unit_id, h.score) for h in twice]


def test_b_zero_turns_off_length_normalization(tiny):
    # With b = 0, u3's rent (tf 1) scores the same as u2's rent: ln1.6 * 2.2 / 2.2 = ln1.6.
    hits = {h.unit_id: h.score for h in tiny.search("rent", K1, 0.0)}
    assert hits["CC-9002"] == pytest.approx(LN16) and hits["CC-9003"] == pytest.approx(LN16)


def test_units_without_a_query_term_are_not_returned(tiny):
    assert [h.unit_id for h in tiny.search("lessor", K1, B)] == ["CC-9001"]
    assert tiny.search("unknownword", K1, B) == []
    assert tiny.search("the of", K1, B) == []  # only stopwords


def test_ties_break_by_unit_id():
    idx = Bm25Index.from_build(
        build(
            [
                Unit("CC-9003", "CC-9003", "statute", "FAKE same words"),
                Unit("CC-9001", "CC-9001", "statute", "FAKE same words"),
                Unit("GR-000001:facts:1", "GR-000001", "decision", "FAKE same words"),
            ]
        )
    )
    hits = idx.search("same", K1, B)
    assert [h.unit_id for h in hits] == ["CC-9001", "CC-9003", "GR-000001:facts:1"]
    assert len({h.score for h in hits}) == 1
    assert [h.unit_id for h in idx.search("same", K1, B, k=2)] == ["CC-9001", "CC-9003"]


def test_bad_parameters_rejected(tiny):
    with pytest.raises(ValueError):
        tiny.search("rent", -1, B)
    with pytest.raises(ValueError):
        tiny.search("rent", K1, 1.5)


# Files --------------------------------------------------------------------------


def _write(tmp_path, units, name="bm25_vt"):
    built = build(units)
    out = staging_dir(tmp_path / name)
    bm25.write(built, out, "vt", [{"file": "statutes_vt.jsonl", "lines": 3, "sha256": "0" * 64}])
    return built, out


def test_files_hold_counts_only_and_load_back(tmp_path):
    units = _units("FAKE lessor lessee lessee", "FAKE lessee pays rent", "FAKE rent")
    built, out = _write(tmp_path, units)
    assert sorted(p.name for p in out.iterdir()) == ["meta.json", "postings.jsonl", "units.jsonl"]
    meta = json.loads((out / "meta.json").read_text(encoding="utf-8"))
    assert meta["n_units"] == 3 and meta["total_length"] == 10 and meta["n_terms"] == 5
    assert meta["format"] == bm25.FORMAT and meta["version"] == "vt"
    postings = [
        json.loads(line) for line in (out / "postings.jsonl").read_text("utf-8").splitlines()
    ]
    assert [p["term"] for p in postings] == ["fake", "lessee", "lessor", "pays", "rent"]
    assert postings[1] == {"df": 2, "postings": [[0, 2], [1, 1]], "term": "lessee"}
    units_file = (out / "units.jsonl").read_text("utf-8").splitlines()
    assert json.loads(units_file[2]) == {
        "cite_id": "CC-9003",
        "length": 2,
        "type": "statute",
        "unit_id": "CC-9003",
    }

    loaded = Bm25Index.load(out)
    fresh = Bm25Index.from_build(built)
    assert loaded.unit_ids == fresh.unit_ids
    s1, _ = loaded.scores("lessee rent pays", K1, B)
    s2, _ = fresh.scores("lessee rent pays", K1, B)
    assert np.array_equal(s1, s2)


def test_files_are_byte_identical_and_use_lf(tmp_path):
    units = _units("FAKE Niño’s lessee", "FAKE rent\nsecond line", "FAKE rent")
    _, a = _write(tmp_path, units, "a")
    _, b = _write(tmp_path, units, "b")
    for name in ("meta.json", "units.jsonl", "postings.jsonl"):
        data = (a / name).read_bytes()
        assert data == (b / name).read_bytes()
        assert b"\r" not in data
    assert "niño" in (a / "postings.jsonl").read_text(encoding="utf-8")


def test_load_refuses_other_formats_and_bad_counts(tmp_path):
    _, out = _write(tmp_path, _units("FAKE a1", "FAKE b2"))
    meta = json.loads((out / "meta.json").read_text(encoding="utf-8"))
    (out / "meta.json").write_text(json.dumps({**meta, "n_units": 5}), encoding="utf-8")
    with pytest.raises(ValueError, match="do not match"):
        Bm25Index.load(out)
    (out / "meta.json").write_text(json.dumps({**meta, "format": "other"}), encoding="utf-8")
    with pytest.raises(ValueError, match="not a lexroute-bm25-v1 index"):
        Bm25Index.load(out)
