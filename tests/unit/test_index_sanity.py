"""The known-item index check (Build specs: Known-item index check; P1.6)."""

import pytest

from lexroute.index import Unit
from lexroute.index.bm25 import Bm25Index, build
from lexroute.index.sanity import (
    MIN_WORDS,
    IndexResult,
    Outcome,
    SampleItem,
    draw_sample,
    index_section,
    merge_report,
    opening,
    preamble,
    run_check,
    sample_section,
    section_check,
    split_sections,
    statute_strata,
)
from lexroute.schemas import StatuteUnit

SEED = 2026


def _statute(article, book, law="CC", text="FAKE text"):
    return StatuteUnit(
        unit_id=f"{law}-{article}",
        cite_id=f"{law}-{article}",
        law=law,
        article=article,
        book=book,
        text=text,
        source_url="https://example.invalid/fake",
        retrieved_at="2026-01-01T00:00:00Z",
        source_sha256="0" * 64,
    )


# Strata ---------------------------------------------------------------------------


def test_statute_strata_split_unbooked_units_by_position():
    units = [
        _statute("9001", None),
        _statute("9002", "I"),
        _statute("9003", None),  # between two books
        _statute("9004", "II"),
        _statute("9005", None),
        _statute("1", None, law="RA9999"),  # a law with no books
    ]
    assert statute_strata(units) == {
        "CC-9001": "CC preliminary (no book)",
        "CC-9002": "CC Book I",
        "CC-9003": "CC between books (no book)",
        "CC-9004": "CC Book II",
        "CC-9005": "CC final (no book)",
        "RA9999-1": "RA9999",
    }


def test_opening_is_the_first_words_as_printed():
    assert opening("A  b\nc d", 3) == "A b c"
    assert opening("short") == "short"


# Sample ---------------------------------------------------------------------------


def test_sample_on_the_fixture_corpus(corpus_small):
    statutes, passages = corpus_small
    s = draw_sample(statutes, passages, per_stratum=4, seed=SEED)
    assert s.total == {
        "CC Book I": 5,
        "CC Book II": 5,
        "CC Book III": 5,
        "CC Book IV": 7,
        "CC final (no book)": 5,
        "CC preliminary (no book)": 3,
        "decision facts": 3,
        "decision issues": 2,
        "decision other": 2,
        "decision ruling": 3,
    }
    # Too short: CC-9006, CC-9021, GR-000004:issues:1. Shared opening with another
    # cite_id: the two "WHEREFORE, the FAKE petition is DENIED ..." rulings.
    assert s.eligible == {**s.total, "CC Book I": 4, "CC Book IV": 6} | {
        "decision issues": 1,
        "decision ruling": 1,
    }
    drawn = [it.unit_id for it in s.items]
    assert len(drawn) == 4 * 5 + 3 + 3 + 1 + 2 + 1 == 30
    for skipped in ("CC-9006", "CC-9021", "GR-000004:issues:1", "GR-000002:ruling:1"):
        assert skipped not in drawn
    assert all(it.words >= MIN_WORDS and len(it.query.split()) == 12 for it in s.items)
    # Strata in name order; units sorted within each stratum.
    strata = [it.stratum for it in s.items]
    assert strata == sorted(strata)
    assert drawn[:4] == ["CC-9004", "CC-9005", "CC-9007", "CC-9008"]  # Book I: all eligible


def test_sample_is_reproducible_and_depends_on_the_seed(corpus_small):
    statutes, passages = corpus_small
    a = draw_sample(statutes, passages, 2, SEED)
    assert a.items == draw_sample(statutes, passages, 2, SEED).items
    others = [draw_sample(statutes, passages, 2, seed).items for seed in range(1, 6)]
    assert any(o != a.items for o in others)


def test_sample_rejects_a_zero_size(corpus_small):
    with pytest.raises(ValueError):
        draw_sample(*corpus_small, per_stratum=0, seed=SEED)


# Check ----------------------------------------------------------------------------


def _item(unit_id, cite_id=None):
    return SampleItem(unit_id, cite_id or unit_id.split(":")[0].split("#")[0], "s", 40, "q")


def test_run_check_ranks_by_cite_id_first_occurrence():
    ranked = ["CC-1#p1", "CC-1#p2", "GR-000001:facts:1", "GR-000001:ruling:2", "CC-2"]
    out = run_check(
        [_item("CC-2"), _item("GR-000001:ruling:2"), _item("CC-3")], lambda q, d: ranked
    )
    assert [o.rank for o in out] == [3, 2, None]
    assert out[0].top == ["CC-1", "GR-000001", "CC-2"]
    assert [o.passed for o in out] == [True, True, False]


def test_rank_six_misses():
    ranked = [f"CC-{n}" for n in range(1, 8)]
    (o,) = run_check([_item("CC-6")], lambda q, d: ranked)
    assert o.rank == 6 and not o.passed and len(o.top) == 5


def test_bm25_passes_the_known_item_check_on_the_fixture_corpus(corpus_small):
    statutes, passages = corpus_small
    units = [Unit(s.unit_id, s.cite_id, "statute", s.text) for s in statutes] + [
        Unit(p.unit_id, p.cite_id, "decision", p.text) for p in passages
    ]
    idx = Bm25Index.from_build(build(units))
    sample = draw_sample(statutes, passages, 4, SEED)
    out = run_check(sample.items, lambda q, d: [h.unit_id for h in idx.search(q, 1.2, 0.75, d)])
    assert len(out) == 30
    assert all(o.passed for o in out), [(o.item.unit_id, o.rank) for o in out if not o.passed]


# Report ---------------------------------------------------------------------------


def _result(outcomes, size=3, expected=3, ids_match=True):
    return IndexResult("BM25", "index/bm25_vt", size, expected, ids_match, "k1 = 1.2", outcomes)


def test_index_section_lists_every_miss_with_its_rank():
    a, b, c = _item("CC-1"), _item("CC-2"), _item("CC-3")
    r = _result([Outcome(a, 1, ["CC-1"]), Outcome(b, 7, ["CC-9"]), Outcome(c, None, [])])
    text = index_section(r)
    assert text.startswith("## BM25 (`index/bm25_vt`)\n")
    assert "- **Passed:** 1 of 3 (33.3%)." in text
    assert "  - `CC-2` (s): rank 7" in text and "  - `CC-3` (s): not in the top 100" in text
    assert "| 3 | `CC-3` | >100 |  |" in text
    assert "- **Check:** NOT passed." in text and not r.passed


def test_index_section_flags_a_size_or_id_mismatch():
    ok = [Outcome(_item("CC-1"), 1, ["CC-1"])]
    assert "MISMATCH" in index_section(_result(ok, size=2))
    assert not _result(ok, size=2).passed
    text = index_section(_result(ok, ids_match=False))
    assert "MISMATCH (same count, different unit IDs or order)" in text
    good = _result(ok)
    assert good.passed and "- **Misses:** none." in index_section(good)
    assert "no sample" in index_section(_result([]))


def test_preamble_and_sample_section(corpus_small):
    head = preamble("vt", 30, 10, 4, SEED)
    assert head.startswith("# Index sanity check: vt\n")
    assert "40 units" in head and "seed 2026" in head
    s = draw_sample(*corpus_small, per_stratum=1, seed=SEED)
    text = sample_section(s)
    assert "| CC Book IV | 7 | 6 | 1 |" in text and "| **All** | 40 | 35 | 10 |" in text
    assert text.count("\n| ") == (2 + 10 + 1) + (2 + 10)  # strata table, then sample table


# Rerun rules ----------------------------------------------------------------------

HEAD = "# Report\n\nintro\n"
SAMPLE = "## Sample\n\nrows\n"
BM25 = "## BM25 (`index/bm25_vt`)\n\nbm25 rows\n"
DENSE = "## Dense (`index/dense_vt`)\n\ndense rows\n"


def test_split_sections_round_trip():
    text = merge_report(None, HEAD, {"Sample": SAMPLE, "BM25": BM25}).text
    assert text == HEAD + "\n" + SAMPLE + "\n" + BM25
    head, sections = split_sections(text)
    assert head.rstrip("\n") == HEAD.rstrip("\n") and list(sections) == ["Sample", "BM25"]


def test_rerun_adds_a_section_and_keeps_the_rest():
    old = merge_report(None, HEAD, {"Sample": SAMPLE, "BM25": BM25}).text
    # Colab: the dense section is new, and BM25 is recomputed identically.
    m = merge_report(old, HEAD, {"Sample": SAMPLE, "BM25": BM25, "Dense": DENSE})
    assert m.added == ["Dense"] and not m.unchanged
    assert m.text == old + "\n" + DENSE
    # A machine without the BM25 index: BM25 is kept verbatim, Dense is added.
    m2 = merge_report(old, HEAD, {"Sample": SAMPLE, "Dense": DENSE})
    assert m2.kept == ["BM25"] and m2.text == m.text
    # Nothing new: unchanged.
    m3 = merge_report(m.text, HEAD, {"Sample": SAMPLE, "BM25": BM25})
    assert m3.unchanged and m3.kept == ["Dense"] and m3.text == m.text


def test_rerun_never_changes_a_written_section():
    old = merge_report(None, HEAD, {"Sample": SAMPLE, "BM25": BM25}).text
    with pytest.raises(ValueError, match="BM25"):
        merge_report(old, HEAD, {"Sample": SAMPLE, "BM25": BM25.replace("rows", "other")})
    with pytest.raises(ValueError, match="Sample"):
        merge_report(old, HEAD, {"Sample": "## Sample\n\nnew sample\n"})
    with pytest.raises(ValueError, match="preamble"):
        merge_report(old, "# Report\n\nother intro\n", {"Sample": SAMPLE})


# Self-retrieval and diagnostics (dense pass bar, 2026-11-04) -------------------------


def test_run_check_with_a_rank_one_bar_and_another_query():
    seen = []

    def search(q, d):
        seen.append(q)
        return ["CC-2", "CC-1"]

    item = _item("CC-1")
    (o,) = run_check([item], search, bar=1, query=lambda it: f"whole text of {it.unit_id}")
    assert seen == ["whole text of CC-1"]
    assert o.rank == 2 and o.bar == 1 and not o.passed
    (o5,) = run_check([item], search)  # the default: first words, top 5
    assert seen[-1] == "q" and o5.passed


def test_a_diagnostic_section_and_similarity_column():
    ok, miss = Outcome(_item("CC-1"), 1, ["CC-1"], 1), Outcome(_item("CC-2"), 7, ["CC-9"])
    diag = IndexResult(
        "Dense", "index/dense_vt", 3, 3, True, "fake", [ok, miss], gate=False, note=" (see *X*)"
    )
    text = index_section(diag)
    assert "- **Check:** a diagnostic, not this index's pass bar (see *X*)." in text
    assert section_check(text) is None
    selfr = IndexResult(
        "Dense self-retrieval",
        "index/dense_vt",
        3,
        3,
        True,
        "fake",
        [ok],
        intro="FAKE intro.",
        own_scores={"CC-1": 0.99996},
    )
    text = index_section(selfr)
    assert text.startswith("## Dense self-retrieval (`index/dense_vt`)\n\nFAKE intro.\n\n")
    assert "| # | Unit | Rank | Similarity with its own row | Top 5 `cite_id`s |" in text
    assert "| 1 | `CC-1` | 1 | 1.0000 | CC-1 |" in text
    assert section_check(text) is True
    missing = IndexResult("D", "p", 1, 1, True, "s", [ok], own_scores={})
    assert "| 1 | `CC-1` | 1 | n/a | CC-1 |" in index_section(missing)


def test_section_check_reads_the_check_line():
    assert section_check("## BM25\n\n- **Check:** passed.\n") is True
    assert section_check("## BM25\n\n- **Check:** NOT passed.\n") is False
    assert section_check("## Sample\n\nrows\n") is None


def test_section_order_puts_self_retrieval_last():
    text = merge_report(
        None,
        HEAD,
        {"Dense self-retrieval": "## Dense self-retrieval (`x`)\n", "Sample": SAMPLE, "BM25": BM25},
    ).text
    assert text.index("## Sample") < text.index("## BM25") < text.index("## Dense self-retrieval")


# Quoted openings (added 2026-11-05: GR-262376:ruling:2 on v0c) --------------------

QUOTE = (
    "The FAKE means used which include threat or use of force or other forms of "
    "coercion abduction fraud deception or abuse of power"
)
OWN = " ".join(f"fakeword{i}" for i in range(40))  # filler, enough for MIN_WORDS


def _passage(gr, text, segment="ruling", part=1):
    from lexroute.schemas import DecisionPassage

    return DecisionPassage(
        unit_id=f"GR-{gr}:{segment}:{part}",
        cite_id=f"GR-{gr}",
        segment=segment,
        part=part,
        text=text,
    )


def _eligible_ruling(passages, statutes=()):
    s = draw_sample(list(statutes), passages, per_stratum=100, seed=SEED)
    return {it.unit_id for it in s.items if it.stratum == "decision ruling"}


@pytest.mark.parametrize("others, eligible", [(4, True), (5, False)])
def test_an_opening_quoted_in_five_other_sources_is_not_a_known_item(others, eligible):
    # The candidate opens with the quote; `others` decisions carry the same words mid-text,
    # with a different lead-in each, so their own openings differ.
    cand = _passage("000001", f"{QUOTE} {OWN}")
    quoting = [
        _passage(f"00010{i}", f"Lead-in number {i} says: {QUOTE} {OWN} extra{i}")
        for i in range(others)
    ]
    got = _eligible_ruling([cand, *quoting])
    assert ("GR-000001:ruling:1" in got) is eligible
    assert {p.unit_id for p in quoting} <= got  # their own openings are unique


def test_the_same_decision_quoting_itself_does_not_count():
    cand = _passage("000001", f"{QUOTE} {OWN}")
    same = [_passage("000001", f"Again: {QUOTE} {OWN}", part=p) for p in range(2, 9)]
    assert "GR-000001:ruling:1" in _eligible_ruling([cand, *same])


def test_a_statute_quoted_by_one_decision_stays_eligible():
    art = _statute("9001", "I", text=f"{QUOTE} {OWN}")
    dec = _passage("000001", f"The Civil Code provides: {QUOTE} {OWN}")
    s = draw_sample([art], [dec], per_stratum=100, seed=SEED)
    assert "CC-9001" in {it.unit_id for it in s.items}


def test_quoted_in_needs_the_whole_run_unbroken():
    from lexroute.index.sanity import quoted_in

    rows = [
        ("a", "GR-1", "s", "alpha beta gamma delta"),
        ("b", "GR-2", "s", "x alpha beta gamma delta y"),
        ("c", "GR-3", "s", "alpha beta zzz gamma delta"),  # broken run
    ]
    found = quoted_in({("alpha", "beta", "gamma", "delta")}, rows)
    assert found == {("alpha", "beta", "gamma", "delta"): {"GR-1", "GR-2"}}
