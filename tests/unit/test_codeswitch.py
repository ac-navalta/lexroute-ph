"""The code-switch counter on the Filipino fixtures (Build specs: Code-switch ratio, D4 B')."""

from fractions import Fraction

import pytest

from lexroute.questions.codeswitch import band_of, count, language_of, tag_word, words_of

# (word, expected tag, the rule that must decide it)
FIXTURES = [
    ("i-evict", "EN", "affix i+evict"),
    ("i-deduct", "EN", "affix i+deduct"),
    ("magfile", "EN", "affix mag+file"),
    ("nagfa-file", "EN", "affix nag+file"),
    ("mag-a-apply", "EN", "affix mag+apply"),
    ("i-return", "EN", "affix i+return"),
    ("nang", "TL", "homograph"),
    ("ng", "TL", "homograph"),
    ("ba", "TL", "homograph"),
    ("na", "TL", "homograph"),
    ("pa", "TL", "homograph"),
    ("po", "TL", "homograph"),
    ("may", "TL", "homograph"),
    ("at", "TL", "homograph"),
    # The traps: a prefix plus an English-looking rest, but common Tagalog words.
    ("isang", "TL", "clearly Tagalog"),
    ("ibig", "TL", "clearly Tagalog"),
    ("ilang", "TL", "clearly Tagalog"),
    ("pala", "TL", "clearly Tagalog"),
    ("mabait", "TL", "clearly Tagalog"),
    ("pamana", "TL", "clearly Tagalog"),
    # English words Taglish uses: nearly as frequent in the Filipino list as in English.
    ("security", "EN", "English"),
    ("okay", "EN", "English"),
    ("deposit", "EN", "English"),
    ("landlord", "EN", "English"),
    ("araw-araw", "TL", "hyphenated parts agree"),
]


@pytest.mark.parametrize("word, tag, rule", FIXTURES, ids=[f[0] for f in FIXTURES])
def test_fixture_words(word, tag, rule):
    assert tag_word(word) == (tag, rule)


def test_capitals_do_not_change_a_word():
    assert tag_word("Pala") == tag_word("pala")


def test_brief_sample_is_mid():
    q = (
        "Pwede ba nilang i-deduct sa security deposit ko yung repair ng pader kahit luma na "
        "talaga yung crack?"
    )
    cs = count(q)
    english = [w.text for w in cs.words if w.tag == "EN"]
    assert english == ["i-deduct", "security", "deposit", "repair", "crack"]
    assert (cs.english, cs.tagalog, cs.unknown) == (5, 13, 0)
    assert cs.fraction == Fraction(5, 18) and cs.ratio == 0.2778 and cs.band == "mid"


def test_all_tagalog_is_low():
    cs = count(
        "Kailangan ko pa bang ibalik ang isang buwang paunang bayad kung aalis na ako sa "
        "inuupahan ko?"
    )
    assert (cs.english, cs.tagalog, cs.band) == (0, 17, "low")


def test_heavy_taglish_is_high():
    cs = count(
        "Pwede ba akong magfile ng case kasi ayaw i-return ng landlord yung deposit ko after "
        "ko mag-move out?"
    )
    assert (cs.english, cs.tagalog) == (8, 10) and cs.band == "high"


def test_numbers_ids_and_names_are_skipped():
    cs = count("Si Maricel ba ay may utang na P5,000 sa CC-1670 noong 2024?")
    skipped = {w.text: w.rule for w in cs.words if w.tag is None}
    assert skipped == {
        "Maricel": "name",
        "P5": "has digits",
        "000": "has digits",
        "CC-1670": "has digits",
        "2024": "has digits",
    }


def test_mid_sentence_i_is_english_not_a_name():
    cs = count("Pwede ba I-file ko ito o kailangan I sign muna?")
    assert [(w.text, w.tag) for w in cs.words if w.text.startswith("I")] == [
        ("I-file", "EN"),
        ("I", "EN"),
    ]


def test_a_sentence_initial_capital_is_not_a_name():
    starts = [initial for _, initial in words_of("Bayad na. Ako ba? Oo")]
    assert starts == [True, False, True, False, True]


def test_no_counted_words_has_no_band():
    cs = count("123 456")
    assert (cs.fraction, cs.ratio, cs.band) == (None, None, None)


@pytest.mark.parametrize(
    "ratio, band",
    [
        (Fraction(0), "low"),
        (Fraction(1, 11), "low"),
        (Fraction(1, 10), "mid"),
        (Fraction(3, 10), "mid"),
        (0.3, "mid"),
        (Fraction(4, 13), "high"),
        (None, None),
    ],
)
def test_band_edges(ratio, band):
    assert band_of(ratio) == band


def test_whole_question_language():
    assert language_of("My landlord kept my whole deposit. Can he do that?")[0] == "EN"
    assert language_of("Pwede ba akong paalisin agad ng may-ari ng bahay?")[0] == "TL"
    # An English-framed mix reads as English, so it fails as a Filipino question.
    assert language_of("Can I file a case kasi the landlord won't return my deposit?")[0] == "EN"


def test_unsure_language_id_is_unknown(monkeypatch):
    from lexroute.questions import codeswitch

    monkeypatch.setattr(codeswitch, "language_of", lambda w: ("EN", 0.55))
    assert codeswitch.tag_word("zzqxv") == ("UNK", "language ID 0.55 (too low)")
    monkeypatch.setattr(codeswitch, "language_of", lambda w: ("TL", 0.9))
    assert codeswitch.tag_word("zzqxv") == ("TL", "language ID 0.90")
