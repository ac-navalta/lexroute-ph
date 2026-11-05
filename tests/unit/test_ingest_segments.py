"""Decision parser and segmenter (P1.4), on the three saved LawPhil decisions plus
small synthetic pages (marked FAKE) for edge cases."""

from pathlib import Path

import pytest

from lexroute import io
from lexroute.ingest.segments import gr_numbers, parse_decision, parse_long_date, segment_of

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


def test_sub_headings_and_numbering_keep_the_segment():
    # Build specs, Decision segmentation item 3 (2026-11-05, code review): a heading that
    # matches no cue stays `ruling` inside the Court's ruling, and "I"/"II" keep the segment.
    # Before the Court's ruling, such a heading is still `other`.
    body = (
        '<p class="c">The Facts</p><p class="j">FAKE facts.</p>'
        '<p class="c">Petitioner\'s Arguments</p><p class="j">FAKE argument.</p>'
        '<p class="c">Issues</p><p class="j">FAKE issues are:</p>'
        '<p class="c">I</p><p class="j">FAKE first issue?</p>'
        '<p class="c">II</p><p class="j">FAKE second issue?</p>'
        '<p class="c">The Court\'s Ruling</p><p class="j">FAKE ruling.</p>'
        '<p class="c">RULE 1 FAKE Caption</p><p class="j">FAKE quoted rule.</p>'
        '<p class="j">WHEREFORE, FAKE disposition.</p><p class="j">SO ORDERED.</p>'
    )
    d = parse_decision(fake_page(body), source_url="u", **PROV)
    assert d.meta.segmentation == "cues"
    assert [p.unit_id for p in d.passages] == [
        "GR-000001:facts:1",
        "GR-000001:other:1",
        "GR-000001:issues:1",
        "GR-000001:ruling:1",
    ]
    assert d.passages[2].text.endswith("FAKE second issue?")
    assert d.passages[3].text.endswith("WHEREFORE, FAKE disposition.\nSO ORDERED.")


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
            "ponente",
            '<p class="cb">EN BANC</p><p class="cb">G.R. No. 000001, March 4, 2025</p>'
            '<p class="cb">D E C I S I O N</p><p>No ponente here.</p>',
        ),
    ],
)
def test_malformed_pages_raise(missing, header):
    with pytest.raises(ValueError, match=missing.split()[0]):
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
        ("E-000001", ["GR-E-000001"]),  # letter prefix kept, digits as printed
        ("E-000001 & 000002", ["GR-E-000001", "GR-E-000002"]),  # the prefix carries
        ("E-000001-02", ["GR-E-000001", "GR-E-000002"]),  # zero padding kept in a range
        ("000099-01", ["GR-000099", "GR-000100", "GR-000101"]),  # suffix rolls over: carry
        ("000099-50", ["GR-000099"]),  # carry would span 51 numbers: never made up
        ("262727-99", ["GR-262727", "GR-262799"]),  # increasing but too long: both
        # Code review: "AND" and a lowercase prefix are read; a prefix stops at "G.R. No."
        ("000001 AND 000002", ["GR-000001", "GR-000002"]),
        ("e-000001", ["GR-E-000001"]),
        ("E-000001 and G.R. No. 000002", ["GR-E-000001", "GR-000002"]),
        ("2 61757", []),  # a stray space: never guessed
    ],
)
def test_gr_numbers(spec, ids):
    assert gr_numbers(spec) == ids


def test_an_unreadable_gr_number_is_a_parse_error_not_a_crash():
    from lexroute.ingest.segments import ingest_decisions
    from lexroute.schemas import ScrapeLogRow

    header = '<p class="cb">THIRD DIVISION</p><p>G.R. No. 0 00001, March 4, 2025</p>'
    page = fake_page('<p class="j">FAKE only paragraph.</p>', header=header)
    with pytest.raises(ValueError, match="no G.R. number"):
        parse_decision(page, source_url="u", **PROV)
    raw = Path("bad.html")
    raw.write_text(page, encoding="cp1252")
    row = ScrapeLogRow(
        gr_number="GR-000001", url="u", status="ok", attempts=1, fetched_at="t", raw_path=str(raw)
    )
    res = ingest_decisions([row])
    assert res.metas == [] and res.errors[0][0] == "u"


def test_a_consolidated_header_with_upper_case_and_keeps_the_first_number():
    header = _header(title="D E C I S I O N").replace(
        "G.R. No. 000001,", "G.R. No. 000001 AND G.R. No. 000002,"
    )
    body = '<p class="j">FAKE only paragraph.</p><p class="j">SO ORDERED.</p>'
    m = parse_decision(fake_page(body, header=header), source_url="u", **PROV).meta
    assert m.cite_id == "GR-000001" and m.all_gr_numbers == ["GR-000001", "GR-000002"]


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
        ("The Court\u2019s Ruling", "ruling"),  # curly apostrophe, as LawPhil prints it
        ("THIS COURT\u2019S RULING", "ruling"),
        ("Ruling of the Supreme Court", "ruling"),
        ("Ruling of the Honorable Supreme Court", "ruling"),
        ("Decision of the Court", "other"),  # the Supreme Court, not a lower court
        ("Proceedings before the Court", "other"),
        ("Proceedings before this Court", "other"),
        ("Ruling", "ruling"),
        ("Ruling of this Court", "ruling"),
        ("Ruling of the Court of Tax Appeals", "facts"),
        ("Petitioner's Arguments", "other"),
        ("I", "other"),
    ],
)
def test_segment_of(heading, segment):
    assert segment_of(heading) == segment


# Header variants found in the v0 crawl (saved pages, 2026-11-03) ---------------

JURIS = DIR.parents[1]


def parse_saved(rel):
    return parse_decision((JURIS / rel).read_bytes(), source_url=rel, **PROV)


def test_the_courts_disposition_is_ruling_on_saved_pages():
    # Code review: a quoted rule's caption (GR-222312) and per-case sub-headings (GR-260233)
    # inside the Court's ruling had relabelled the rest, disposition included, `other`.
    for rel in ("juri2025/may2025/gr_222312_2025.html", "juri2025/aug2025/gr_260233_2025.html"):
        last = parse_saved(rel).passages[-1]
        assert last.segment == "ruling" and last.text.endswith("SO ORDERED."), rel
    # "I" and "II" under "Issues" no longer turn the issues themselves into `other`.
    issues = [p for p in parse_saved("juri2025/mar2025/gr_257827_2025.html").passages
              if p.segment == "issues"]  # fmt: skip
    assert len(issues) == 1 and issues[0].text.count("Did the SBN err") == 2


@pytest.mark.parametrize(
    "rel, gr, date, division, ponente, caption_start, caption_end",
    [
        # Plain "RESOLUTION" title (second page layout)
        (
            "juri2026/feb2026/gr_268658_2026.html",
            "GR-268658", "2026-02-26", "third", "SINGH, J.",
            "ROBERTO LICUP Y VILLALON, PETITIONER", "MANILA, RESPONDENTS.",
        ),
        # "(Formerly UDK No. 17094)" inside the G.R. line
        (
            "juri2025/feb2025/gr_259051_2025.html",
            "GR-259051", "2025-02-26", "third", "SINGH, J.",
            "EDWARD C. CIACHO, PETITIONER", "RESPONDENTS.",
        ),
        # "SPECIAL THIRD DIVISION"; ponente printed as "LOPEZ, J., J.:"
        (
            "juri2025/mar2025/gr_255602_2025.html",
            "GR-255602", "2025-03-03", "third", "LOPEZ, J., J.",
            "JOY M. VILLARICO, PETITIONER", "GACUTAN, RESPONDENTS.",
        ),
        # "LEONEN, ACTING C.J.:"
        (
            "juri2025/oct2025/gr_260640_2025.html",
            "GR-260640", "2025-10-01", "second", "LEONEN, ACTING C.J.",
            "PELAGIO S. APOSTOL", "RESPONDENTS.",
        ),
        # Ponente before the title
        (
            "juri2025/oct2025/gr_267379_2025.html",
            "GR-267379", "2025-10-15", "third", "SINGH, J.",
            "ANDREI SAGARINO", "TOPLIS SOLUTIONS, INC., RESPONDENT.",
        ),
        # No title line at all
        (
            "juri2025/oct2025/gr_223961_2025.html",
            "GR-223961", "2025-10-06", "third", "GAERLAN, J.",
            "SSGT. ERWIN Z. APLACADOR, PETITIONER", "PHILIPPINES RESPONDENTS.",
        ),
        # Title with a note: "D E C I S I O N (BASED ON COMPROMISE AGREEMENT)"
        (
            "juri2025/dec2025/gr_252875_2025.html",
            "GR-252875", "2025-12-03", "third", "DIMAAMPAO, J.",
            "HARBOUR CENTRE PORT TERMINAL, INC., PETITIONER", "COMPANY, INC., RESPONDENT.",
        ),
    ],
)  # fmt: skip
def test_header_variants(rel, gr, date, division, ponente, caption_start, caption_end):
    d = parse_saved(rel)
    m = d.meta
    assert m.all_gr_numbers == [gr] and str(m.date) == date and m.division == division
    assert m.ponente == ponente
    assert m.caption.startswith(caption_start) and m.caption.endswith(caption_end)
    # The title never leaks into the caption or the passages.
    assert "D E C I S I O N" not in m.caption and "RESOLUTION" not in m.caption.split(", ")[-1]
    assert all(p.text.split("\n")[0] not in ("DECISION", "RESOLUTION") for p in d.passages)
    assert d.passages[0].unit_id == f"{gr}:other:1"


def test_ponente_before_title_starts_body_after_title():
    d = parse_saved("juri2025/oct2025/gr_267379_2025.html")
    assert d.passages[0].text.startswith("Before the Court is a Petition for Review")
    assert d.meta.segmentation == "cues"


def test_page_without_title_still_parses():
    header = (
        '<p class="cb">SPECIAL FIRST DIVISION</p>'
        "<p>[ G.R. No. 000002 (Formerly UDK No. 000009), March 4,2025 ]</p>"
        "<p>FAKE PETITIONER VS. FAKE RESPONDENT</p><p><b>FAKE, ACTING C.J.:</b></p>"
    )
    body = '<p class="j">FAKE only paragraph.</p><p class="j">SO ORDERED.</p>'
    m = parse_decision(fake_page(body, header=header), source_url="u", **PROV).meta
    assert (m.all_gr_numbers, m.division, m.ponente) == (
        ["GR-000002"],
        "first",
        "FAKE, ACTING C.J.",
    )
    assert m.caption == "FAKE PETITIONER VS. FAKE RESPONDENT" and str(m.date) == "2025-03-04"


@pytest.mark.parametrize(
    "text, date",
    [
        ("January 27, 2025", "2025-01-27"),
        ("April 2,2025", "2025-04-02"),
        ("August 6 , 2025", "2025-08-06"),
        ("DECEMBER  03,  2025", "2025-12-03"),
    ],
)
def test_parse_long_date(text, date):
    assert str(parse_long_date(text)) == date


def test_parse_long_date_rejects_other_text():
    with pytest.raises(ValueError, match="not a date"):
        parse_long_date("Sometime in 2025")


def test_letter_prefixed_gr_line():
    header = (
        '<p class="cb">THIRD DIVISION</p><p>G.R. No. E-000002, March 4, 2025</p>'
        '<p>FAKE PETITIONER VS. FAKE RESPONDENT</p><p class="c">DECISION</p><p>FAKE, J.:</p>'
    )
    body = '<p class="j">FAKE only paragraph.</p><p class="j">SO ORDERED.</p>'
    d = parse_decision(fake_page(body, header=header), source_url="u", **PROV)
    assert d.meta.cite_id == "GR-E-000002" and d.meta.all_gr_numbers == ["GR-E-000002"]
    assert d.passages[0].unit_id == "GR-E-000002:other:1"


# Consolidated cases: several G.R. lines in the header (PR #2 review) ---------------


@pytest.mark.parametrize(
    "rel, numbers, caption_start, caption_end, parties",
    [
        # Unbracketed further G.R. lines, en banc
        (
            "juri2025/feb2025/gr_238846_2025.html",
            ["GR-238846", "GR-238852", "GR-238862"],
            "SHELL PHILIPPINES EXPLORATION B.V.", "vs. COMMISSION ON AUDIT, RESPONDENT.",
            3,
        ),
        # Bracketed "[G.R. No. 222313]" lines
        (
            "juri2025/may2025/gr_222312_2025.html",
            ["GR-222312", "GR-222313", "GR-222314", "GR-222315"],
            "MELISSA GAY CASTAÑEDA LIMLINGAN MANGANIP", "LAUNDERING COUNCIL, RESPONDENT.",
            4,
        ),
        # "[G.R. No. 259593 (FORMERLY UDK No. 17265)]", bold, and the plain DECISION title
        (
            "juri2025/mar2025/gr_257827_2025.html",
            ["GR-257827", "GR-257940", "GR-258109", "GR-259593"],
            "THE HEIRS OF LIEUTENANT GENERAL JACINTO C. LIGOT", "RESPONDENT.",
            4,
        ),
        # Two numbers in the first line: "G.R. No. 260233 and G.R. No. 266039, August 12, 2025"
        (
            "juri2025/aug2025/gr_260233_2025.html",
            ["GR-260233", "GR-266039"],
            "JEFFREY GRAMATICA Y LAURISTA, Petitioner", "XXX266039, Accused-appellant.",
            2,
        ),
    ],
)  # fmt: skip
def test_consolidated_header(rel, numbers, caption_start, caption_end, parties):
    d = parse_saved(rel)
    m = d.meta
    assert m.all_gr_numbers == numbers and m.cite_id == numbers[0]
    assert m.caption.startswith(caption_start) and m.caption.endswith(caption_end)
    assert "G.R. No" not in m.caption.upper()  # every G.R. line stays out of the caption
    assert m.caption.upper().count(" VS. ") == parties  # every party line stays in
    assert all(p.unit_id.startswith(numbers[0] + ":") for p in d.passages)


def test_first_printed_number_is_the_cite_id():
    # Before the fix, the parser skipped to the second "G.R. No." and used GR-266039.
    d = parse_saved("juri2025/aug2025/gr_260233_2025.html")
    assert str(d.meta.date) == "2025-08-12" and d.meta.division == "en_banc"
    assert d.meta.criminal_caption is False  # the first caption part decides


def _header(*lines, title="D E C I S I O N"):
    gr = '<p class="cb">THIRD DIVISION</p><p>G.R. No. 000001, March 4, 2025</p>'
    body = "".join(f"<p>{x}</p>" for x in lines)
    return gr + body + f'<p class="c">{title}</p><p>FAKE, J.:</p>'


@pytest.mark.parametrize(
    "line, numbers",
    [
        ("[G.R. No. 000002]", ["GR-000002"]),
        ("G.R. No. 000002", ["GR-000002"]),
        ("[ G.R. Nos. 000002 &amp; 000004 ]", ["GR-000002", "GR-000004"]),
        ("[G.R. No. 000002 and G.R. Nos. 000005-06]", ["GR-000002", "GR-000005", "GR-000006"]),
        ("[G.R. No. 000002 (FORMERLY UDK No. 1)]", ["GR-000002"]),
        ("G.R. No. 000002, March 4, 2025", ["GR-000002"]),
        ("[G.R. No. 000001]", []),  # the first number again: kept once
    ],
)  # fmt: skip
def test_further_gr_lines(line, numbers):
    header = _header("FAKE A VS. FAKE B.", line, "FAKE C VS. FAKE D.")
    body = '<p class="j">FAKE only paragraph.</p><p class="j">SO ORDERED.</p>'
    m = parse_decision(fake_page(body, header=header), source_url="u", **PROV).meta
    assert m.all_gr_numbers == ["GR-000001", *numbers]
    assert m.caption == "FAKE A VS. FAKE B. FAKE C VS. FAKE D."


def test_a_caption_line_that_mentions_a_gr_number_stays():
    header = _header("FAKE A VS. FAKE B, as held in G.R. No. 000009.")
    body = '<p class="j">FAKE only paragraph.</p><p class="j">SO ORDERED.</p>'
    m = parse_decision(fake_page(body, header=header), source_url="u", **PROV).meta
    assert m.all_gr_numbers == ["GR-000001"]
    assert m.caption == "FAKE A VS. FAKE B, as held in G.R. No. 000009."


# Title line: DECISION / RESOLUTION only (PR #2 review) ----------------------------


@pytest.mark.parametrize(
    "title, is_title",
    [
        ("D E C I S I O N", True),
        ("R E S O L U T I O N", True),
        ("DECISION", True),
        ("RESOLUTION", True),
        ("D E C I S I O N (BASED ON COMPROMISE AGREEMENT)", True),
        ("RESOLUTION (FAKE NOTE)", True),
        ("A M E N D E D D E C I S I O N", True),  # a spaced qualifier (code review)
        ("S U P P L E M E N T A L R E S O L U T I O N", True),
        ("A M E N D E D", False),  # any other spaced capitals are not a title
        ("F A K E", False),
        ("DECISIONS", False),
        ("Decision", False),
    ],
)
def test_title_regex(title, is_title):
    header = _header("FAKE A VS. FAKE B.", title=title)
    body = '<p class="j">FAKE only paragraph.</p><p class="j">SO ORDERED.</p>'
    m = parse_decision(fake_page(body, header=header), source_url="u", **PROV).meta
    # A title ends the caption; anything else is part of it.
    assert m.caption == ("FAKE A VS. FAKE B." if is_title else f"FAKE A VS. FAKE B. {title}")
