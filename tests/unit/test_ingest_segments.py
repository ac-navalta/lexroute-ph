"""Decision parser and segmenter (P1.4), on the three saved LawPhil decisions plus
small synthetic pages (marked FAKE) for edge cases."""

from pathlib import Path

import pytest

from lexroute import io
from lexroute.ingest.segments import gr_numbers, parse_decision, segment_of

DIR = Path(__file__).resolve().parents[1] / "fixtures/raw/www.lawphil.net/judjuris/juri2025/jan2025"
PROV = dict(retrieved_at="2026-11-03T17:14:00Z", source_sha256="h")


def parse(name, **kw):
    return parse_decision((DIR / name).read_bytes(), source_url=name, **PROV, **kw)


@pytest.fixture(scope="module")
def civil():
    return parse("gr_251903_2025.html")


@pytest.fixture(scope="module")
def consolidated():
    return parse("gr_262727_2025.html")


@pytest.fixture(scope="module")
def criminal():
    return parse("gr_258710_2025.html")


# Metadata -------------------------------------------------------------------


def test_civil_metadata(civil):
    m = civil.meta
    assert (m.cite_id, m.all_gr_numbers, str(m.date)) == ("GR-251903", ["GR-251903"], "2025-01-27")
    assert (m.division, m.ponente) == ("third", "GAERLAN, J.")
    assert m.caption == "VICTORIA M. LABASTIDA, PETITIONER, VS. MONINA C. QUIRES, RESPONDENT."
    assert m.criminal_caption is False and m.segmentation == "cues"


def test_consolidated_gr_numbers(consolidated):
    assert consolidated.meta.all_gr_numbers == ["GR-262727", "GR-262728"]
    assert consolidated.meta.cite_id == "GR-262727"
    assert all(p.unit_id.startswith("GR-262727:") for p in consolidated.passages)


def test_criminal_caption_and_unbracketed_gr_line(criminal):
    m = criminal.meta
    assert m.criminal_caption is True and m.division == "first" and m.ponente == "ROSARIO, J."
    assert m.caption.startswith("PEOPLE OF THE PHILIPPINES, PETITIONER, vs. DATU AKMAD")


def test_footnotes_kept_apart(civil):
    fn = civil.meta.footnotes
    assert fn[0] == "* On leave." and fn[2] == "1 Rollo, pp. 9–39."
    assert len(fn) == 73  # *, ** and 1-71
    body = "\n".join(p.text for p in civil.passages)
    assert "Rollo, pp. 9–39" not in body and "Footnotes" not in body


def test_footnote_continuation_paragraphs_joined(civil):
    fn48 = next(f for f in civil.meta.footnotes if f.startswith("48 "))
    assert "\n" in fn48  # its quoted sub-paragraphs stay with footnote 48


# Body and segments ---------------------------------------------------------


def test_body_bounds(civil):
    texts = [p.text for p in civil.passages]
    assert texts[0].startswith("Proof of service of the assailed judgment")
    assert texts[-1].endswith("SO ORDERED.")
    body = "\n".join(texts)
    assert "GAERLAN" not in body.split("\n")[0]
    assert "concur." not in body  # the concurrence line after SO ORDERED is not body


def test_cue_segments_in_order(civil):
    order = []
    for p in civil.passages:
        if not order or order[-1] != p.segment:
            order.append(p.segment)
    # preface, Antecedents + lower-court rulings, Issues, Ruling of the Court
    assert order == ["other", "facts", "issues", "ruling"]


def test_court_of_appeals_section_is_facts(consolidated):
    # "The Ruling of the Court of Appeals" is case history, not the Supreme Court's ruling.
    facts = "\n".join(p.text for p in consolidated.passages if p.segment == "facts")
    assert "IT IS SO ORDERED." in facts  # the quoted CA disposition
    ruling = [p for p in consolidated.passages if p.segment == "ruling"]
    assert ruling[0].text.startswith("The Petition is denied for lack of merit.")


def test_quoted_wherefore_does_not_start_ruling(civil):
    # The CSC's and CA's quoted dispositions ("WHEREFORE, ...") stay in facts.
    facts = "\n".join(p.text for p in civil.passages if p.segment == "facts")
    assert "WHEREFORE, the Appeal of Victoria M. Labastida" in facts


def test_fallback_when_only_roman_numeral_headings(criminal):
    assert criminal.meta.segmentation == "fallback"
    ruling = [p for p in criminal.passages if p.segment == "ruling"]
    assert [p.text for p in ruling] == ["ACCORDINGLY, the Petition is DENIED.\nSO ORDERED."]
    assert {p.segment for p in criminal.passages} == {"other", "ruling"}


def test_passages_respect_size_and_numbering(civil, consolidated, criminal):
    for d in (civil, consolidated, criminal):
        seen = {}
        for p in d.passages:
            seen[p.segment] = seen.get(p.segment, 0) + 1
            assert p.part == seen[p.segment]
            assert p.unit_id == f"{p.cite_id}:{p.segment}:{p.part}"
            paras = p.text.split("\n")
            # Over the budget only when a single paragraph is longer than it.
            assert len(p.text.split()) <= 250 or len(paras) == 1
        assert len({p.unit_id for p in d.passages}) == len(d.passages)


def test_no_text_lost_or_reworded(civil):
    raw = (DIR / "gr_251903_2025.html").read_bytes().decode("cp1252")
    assert "ACCORDINGLY, the Petition for Review on" in "\n".join(p.text for p in civil.passages)
    assert "(aw" not in "\n".join(p.text for p in civil.passages)  # watermark removed
    assert "<cite>" in raw


def test_smaller_passage_budget(civil):
    small = parse("gr_251903_2025.html", passage_words=60)
    assert len(small.passages) > len(civil.passages)


def test_parse_is_idempotent(tmp_path):
    a = io.write_jsonl(tmp_path / "a.jsonl", parse("gr_262727_2025.html").passages)
    b = io.write_jsonl(tmp_path / "b.jsonl", parse("gr_262727_2025.html").passages)
    assert io.sha256_file(a) == io.sha256_file(b)


def test_schema_valid(civil):
    io.to_dict(civil.meta)
    assert all(p.type == "decision" for p in civil.passages)


# Synthetic edge cases --------------------------------------------------------


def fake_page(body, header=None):
    header = header or (
        '<p class="cb">EN BANC</p>'
        '<p class="cb">[ G.R. Nos. 000001 &amp; 000003, March 4, 2025 ]</p>'
        '<p class="cb">FAKE PETITIONER VS. FAKE RESPONDENT</p><p class="cb">R E S O L U T I O N</p>'
        "<p><b>FAKE, <i>J.:</i></b></p>"
    )
    foot = (
        '<p class="b">Footnotes</p>'
        '<p class="jn"><nt>1</nt> FAKE: Article 1673 of the Civil Code.</p>'
    )
    return header + body + foot


def test_synthetic_resolution_with_footnote_citation():
    body = (
        '<p class="cb">The Facts</p><p class="j">FAKE facts.<nt>1</nt></p>'
        '<p class="cb">Our Ruling</p><p class="j">FAKE ruling under Rule 70, Section 2.</p>'
        '<p class="j"><b>SO ORDERED.</b></p><p class="i">FAKE, JJ., concur.</p>'
    )
    d = parse_decision(fake_page(body), source_url="u", **PROV)
    assert d.meta.all_gr_numbers == ["GR-000001", "GR-000003"] and d.meta.division == "en_banc"
    assert [p.unit_id for p in d.passages] == ["GR-000001:facts:1", "GR-000001:ruling:1"]
    assert d.passages[0].cites == ["CC-1673"]  # cited through footnote 1
    assert d.passages[1].cites == ["ROC70-2"]
    assert d.meta.cites == ["ROC70-2", "CC-1673"] and d.meta.civil_relevance == 1


def test_synthetic_fallback_without_disposition():
    body = '<p class="j">FAKE only paragraph.</p><p class="j">SO ORDERED.</p>'
    d = parse_decision(fake_page(body), source_url="u", **PROV)
    assert d.meta.segmentation == "fallback"
    assert {p.segment for p in d.passages} == {"other"}


@pytest.mark.parametrize(
    "missing, header",
    [
        ("G.R. line", '<p class="cb">EN BANC</p><p>FAKE</p>'),
        ("division", '<p class="cb">[ G.R. No. 000001, March 4, 2025 ]</p>'),
        (
            "D E C I S I O N",
            '<p class="cb">EN BANC</p><p class="cb">G.R. No. 000001, March 4, 2025</p>',
        ),
        (
            "ponente",
            '<p class="cb">EN BANC</p><p class="cb">G.R. No. 000001, March 4, 2025</p>'
            '<p class="cb">D E C I S I O N</p><p>No ponente here.</p>',
        ),
    ],
)
def test_malformed_pages_raise(missing, header):
    with pytest.raises(
        ValueError, match=missing.split()[0] if missing != "D E C I S I O N" else "D E C"
    ):
        parse_decision(fake_page("", header=header), source_url="u", **PROV)


@pytest.mark.parametrize(
    "spec, ids",
    [
        ("251903", ["GR-251903"]),
        ("262727-28", ["GR-262727", "GR-262728"]),
        ("262727 – 262729", ["GR-262727", "GR-262728", "GR-262729"]),
        ("1 & 2", ["GR-1", "GR-2"]),
        ("100, 200 and 300", ["GR-100", "GR-200", "GR-300"]),
        ("262727-262700", ["GR-262727", "GR-262700"]),  # not an increasing range: both kept
    ],
)
def test_gr_numbers(spec, ids):
    assert gr_numbers(spec) == ids


@pytest.mark.parametrize(
    "heading, segment",
    [
        ("Antecedents", "facts"),
        ("The Antecedents", "facts"),
        ("The Facts", "facts"),
        ("Factual Antecedents", "facts"),
        ("The Case", "facts"),
        ("Ruling of the CSC", "facts"),
        ("The Assailed Rulings of the RTC", "facts"),
        ("The Ruling of the Court of Appeals", "facts"),
        ("Proceedings before the Labor Arbiter", "facts"),
        ("Issues", "issues"),
        ("The Issue", "issues"),
        ("Ruling of the Court", "ruling"),
        ("The Ruling of the Court", "ruling"),
        ("Our Ruling", "ruling"),
        ("The Court's Ruling", "ruling"),
        ("Ruling", "ruling"),
        ("Ruling of this Court", "ruling"),
        ("Ruling of the Court of Tax Appeals", "facts"),
        ("Petitioner's Arguments", "other"),
        ("I", "other"),
    ],
)
def test_segment_of(heading, segment):
    assert segment_of(heading) == segment
