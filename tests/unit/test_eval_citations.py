"""Hand-computed citation-checker cases (target: 95% coverage). All law text is fake."""

import pytest

from lexroute.eval.citations import (
    Source,
    build_sources,
    check_citations,
    parse_citations,
)
from lexroute.schemas import DecisionPassage, StatuteUnit

PROV = dict(source_url="https://example.invalid", retrieved_at="2026-11-01", source_sha256="0")


def statute(uid, validity="in_force", text=None):
    cite = uid.split("#")[0]
    return StatuteUnit(
        unit_id=uid,
        cite_id=cite,
        law="CC",
        article=cite.split("-", 1)[1],
        text=text or f"FAKE {uid}",
        validity=validity,
        **PROV,
    )


SOURCES = build_sources(
    [
        statute("CC-1673"),
        statute("CC-1670#p1", text="FAKE part one"),
        statute("CC-1670#p2", text="FAKE part two"),
        statute("CC-9002", "repealed"),
        statute("CC-9003", "amended"),
        DecisionPassage(
            unit_id="GR-123456:ruling:1",
            cite_id="GR-123456",
            segment="ruling",
            part=1,
            text="FAKE R",
        ),
    ]
)


def test_parses_statute_and_decision_ids():
    ans = "You may be ejected [CC-1673]. The Court agreed [GR-123456]."
    assert parse_citations(ans) == [
        ("CC-1673", "You may be ejected [CC-1673]."),
        ("GR-123456", "The Court agreed [GR-123456]."),
    ]


@pytest.mark.parametrize(
    "text, ids",
    [
        ("[RA9653-9] and [ROC70-2]", ["RA9653-9", "ROC70-2"]),
        ("[CC-1673-A]", ["CC-1673-A"]),
        ("[GR-E-000001]", ["GR-E-000001"]),  # letter-prefixed G.R. number
        ("[CC-1673, GR-123456; CC-1670]", ["CC-1673", "GR-123456", "CC-1670"]),
        ("Twice [CC-1673]. Again [CC-1673].", ["CC-1673"]),
        ("[Art. 1673] [1] [cc-1673] [CC-1673#p2] [GR-12A] [FAM-1]", []),
        ("No citations at all.", []),
    ],
)
def test_parse_patterns(text, ids):
    assert [c for c, _ in parse_citations(text)] == ids


def test_build_sources_joins_parts():
    assert SOURCES["CC-1670"] == Source("statute", "in_force", "FAKE part one\nFAKE part two")
    assert SOURCES["GR-123456"] == Source("decision", None, "FAKE R")


def test_testing_md_cases_without_support():
    # Repealed article -> not in force; ID outside the retrieved set -> flagged; unknown ID.
    ans = (
        "Rule one [CC-1673]. Old rule [CC-9002]. Court [GR-123456]. "
        "Invented [CC-0001]. Amended [CC-9003]."
    )
    r = check_citations(
        ans,
        SOURCES,
        context_units=["CC-1673", "GR-123456:ruling:1", "CC-9003"],
        gold_statutes=["CC-1673", "CC-1670"],
    )
    by_id = {c.cite_id: c for c in r.checks}
    assert by_id["CC-9002"].in_force is False and by_id["CC-9002"].in_context is False
    assert by_id["CC-1673"].in_force is True and by_id["CC-1673"].in_context is True
    assert by_id["CC-9003"].in_force is True  # amended still in force
    assert by_id["GR-123456"].in_force is None  # decisions: statutes only
    assert by_id["CC-0001"].exists is False and by_id["CC-0001"].in_force is None
    # Counts: cited 5; exist 4; in force 2 (CC-1673, CC-9003); in context 3.
    assert (r.n_cited, r.n_exist, r.n_in_force, r.n_in_context) == (5, 4, 2, 3)
    assert r.n_supported is None and r.precision is None
    assert r.recall == 0.5  # cited CC-1673 of gold {CC-1673, CC-1670}
    assert r.citations == ["CC-1673", "CC-9002", "GR-123456", "CC-0001", "CC-9003"]


def test_context_part_counts_for_its_article():
    r = check_citations("X [CC-1670].", SOURCES, context_units=["CC-1670#p2"])
    assert r.checks[0].in_context is True


def test_support_precision_hand_computed():
    seen = []

    def support(claim, cite_id, text):
        seen.append((claim, cite_id, text))
        return cite_id != "GR-123456"

    ans = "A [CC-1673]. B [GR-123456]. C [CC-1670]. D [CC-0001]."
    r = check_citations(ans, SOURCES, [], gold_statutes=["CC-1670"], support_fn=support)
    # Supported: CC-1673, CC-1670. GR rejected by support_fn; CC-0001 unknown -> False, not asked.
    assert r.n_supported == 2 and r.precision == 2 / 4
    assert r.recall == 1.0
    assert ("C [CC-1670].", "CC-1670", "FAKE part one\nFAKE part two") in seen
    assert all(cid != "CC-0001" for _, cid, _ in seen)


def test_empty_answer_and_no_gold():
    r = check_citations("INSUFFICIENT: no sources.", SOURCES, [], support_fn=lambda *a: True)
    assert r.n_cited == 0 and r.n_supported == 0
    assert r.precision is None and r.recall is None


# A citation written after the full stop belongs to the sentence before it (2026-11-15) -----


def test_a_citation_after_the_full_stop_belongs_to_the_sentence_before():
    from lexroute.eval.citations import parse_citations

    after = "The lessor may eject the lessee. [CC-1673] Notice is needed first. [CC-1687]"
    assert parse_citations(after) == [
        ("CC-1673", "The lessor may eject the lessee."),
        ("CC-1687", "Notice is needed first."),
    ]
    before = "The lessor may eject the lessee [CC-1673]. Notice is needed first [CC-1687]."
    assert [c for c, _ in parse_citations(before)] == ["CC-1673", "CC-1687"]
    assert parse_citations(before)[1][1] == "Notice is needed first [CC-1687]."


def test_a_leading_citation_stays_when_the_sentence_before_has_its_own():
    from lexroute.eval.citations import parse_citations

    text = "Rule one applies [CC-1]. [CC-2] provides the exception."
    assert parse_citations(text) == [
        ("CC-1", "Rule one applies [CC-1]."),
        ("CC-2", "[CC-2] provides the exception."),
    ]
    # The first sentence of an answer has no sentence before it.
    assert parse_citations("[CC-5] opens the answer.") == [("CC-5", "[CC-5] opens the answer.")]
    # Two citations after one full stop both belong to that sentence; the next one does not.
    text = "A holds. [CC-1] [GR-123456] B holds. [CC-3]"
    assert parse_citations(text) == [
        ("CC-1", "A holds."),
        ("GR-123456", "A holds."),
        ("CC-3", "B holds."),
    ]
