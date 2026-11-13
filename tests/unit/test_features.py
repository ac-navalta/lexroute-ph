"""Router features (Build specs: Router features; CONVENTIONS: Router features; P3.1).

Expected values are worked by hand from the CONVENTIONS rules. The Filipino questions are
FAKE examples written for these tests, not from any data version.
"""

from fractions import Fraction

import pytest

from lexroute import features as F
from lexroute.features import (
    FEATURE_NAMES,
    GLOSSARY,
    Features,
    cs_ratio,
    features,
    has_article_ref,
    legal_term,
    n_clauses,
    probe_features,
    query_features,
    question_type,
)
from lexroute.index import Unit

# Testing (features.py): the Filipino tokenization fixtures ----------------------------


def test_testing_example_pwede_ba_i_evict():
    """Testing: "Pwede ba akong i-evict ng landlord?" -> Filipino, ratio above 0, i-evict EN."""
    f = query_features("Pwede ba akong i-evict ng landlord?")
    assert f.lang == "fil"
    # EN: i-evict (affix), landlord. TL: Pwede, ba, akong, ng.
    assert f.cs_ratio == round(2 / 6, 4)
    assert f.n_tokens == 6
    assert f.legal_terms == ("evict",)  # the stem of i-evict; landlord is a persona word
    assert f.qtype == "permission" and f.qtype_cue == "pwede"
    assert f.n_connectives == 0 and f.n_clauses == 1 and not f.has_article_ref


def test_pure_english_question_has_ratio_1():
    """Decision 1 (option A): the measured ratio for every question; pure English is 1."""
    f = query_features(
        "Can my landlord keep my deposit if the crack was already there before I moved in?"
    )
    assert f.lang == "en"
    assert f.cs_ratio == 1.0
    assert f.n_tokens == 16
    assert f.connectives == ("if", "before")
    assert f.legal_terms == ("deposit",)
    assert f.qtype == "permission" and f.qtype_cue == "can my"


def test_nag_file_counts_english():
    # EN: Nag-file, complaint. TL: na ako ng pero hindi pa rin umaalis ang umuupa (10).
    f = query_features("Nag-file na ako ng complaint pero hindi pa rin umaalis ang umuupa.")
    assert f.lang == "fil"
    assert f.cs_ratio == round(2 / 12, 4)
    assert f.connectives == ("pero",)
    assert f.legal_terms == ()  # nag-file -> file, which is not a glossary entry
    assert f.qtype == "other"


def test_nang_ng_and_enclitics_count_tagalog():
    # Only `repair` is English; ko po bang nang pa ng are Tagalog (15 words in all).
    f = query_features(
        "Kailangan ko po bang magbayad nang buo kahit hindi pa tapos ang repair ng bahay?"
    )
    assert f.cs_ratio == round(1 / 15, 4)
    # `tapos` here is "finished", and is not on the connective list.
    assert f.connectives == ("kahit",)


def test_build_specs_fake_sample_ratio():
    """Build specs, Code-switch ratio: the FAKE sample is 5 English / 18 = 0.28 (mid)."""
    f = query_features(
        "Pwede ba nilang i-deduct sa security deposit ko yung repair ng pader kahit luma na "
        "talaga yung crack?"
    )
    assert f.cs_ratio == round(5 / 18, 4)
    assert f.n_tokens == 18


def test_paano_kung_is_a_consequence_not_a_procedure():
    f = query_features(
        "Paano kung namatay ang tatay ko at walang iniwang testamento, sino ang magmamana ng lupa?"
    )
    assert f.lang == "fil" and f.cs_ratio == 0.0
    assert f.n_tokens == 15 and f.n_clauses == 2
    assert f.connectives == ("kung", "at")
    assert f.legal_terms == ("testamento", "magmamana")
    assert f.qtype == "consequence" and f.qtype_cue == "paano kung"


# cs_ratio and lang -----------------------------------------------------------


def test_no_counted_words_falls_back_by_language():
    # Every word has a digit, so the counter has no ratio.
    assert cs_ratio("FAKE-1 2026", "en") == 1.0
    assert cs_ratio("FAKE-1 2026", "fil") == 0.0


def test_english_framed_taglish_reads_as_english():
    """CONVENTIONS: an English-framed mix reads as `en`; the label is never used."""
    f = query_features("Can I file a case against my landlord kasi he will not return my deposit?")
    assert f.lang == "en"
    assert 0 < f.cs_ratio < 1  # kasi is Tagalog


def test_blank_question_is_refused():
    with pytest.raises(ValueError, match="at least one word"):
        query_features(" ?! ")


# Connectives ------------------------------------------------------------------


def test_english_question_does_not_count_the_preposition_at():
    f = query_features("Can I stay at the house if the lease ended?")
    assert f.lang == "en"
    assert f.connectives == ("if",)


def test_filipino_question_counts_english_connectives_too():
    f = query_features("Pwede ba akong umalis if hindi pa tapos ang kontrata?")
    assert f.lang == "fil"
    assert f.connectives == ("if",)
    assert f.legal_terms == ("kontrata",)


# Clauses ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "n"),
    [
        ("A FAKE one, two; three. Four? Five!", 5),
        ("Magkano ang multa kung P1,500 ang upa, at may 1.5 buwan na akong late?", 2),
        ("Does Art. 1673 apply here?", 1),
        ("Under Art. 1673 and G.R. No. 123456, can I stay?", 2),
        ("Is it legal, e.g. without notice?", 2),
        ("No punctuation at all", 1),
        ("Trailing commas ,, and dots ..", 2),
    ],
)
def test_n_clauses(text, n):
    assert n_clauses(text) == n


# Article references -------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "Does Art. 1673 apply?",
        "What do Arts. 1670 and 1687 say?",
        "Under Article 1673, can I stay?",
        "Ayon sa artikulo 1673, pwede ba?",
        "art 9001 FAKE",
        "Is G.R. No. 123456 still followed?",
        "Is GR 123456 still good law?",
        "The ruling in G.R. Nos. 1234 and 1235",
        "The ruling in G.R. No. E-01837",
        "Does [CC-9001] apply?",
    ],
)
def test_article_reference_found(text):
    assert has_article_ref(text)


@pytest.mark.parametrize(
    "text",
    [
        "I take an art class on weekends.",
        "Is there an article about this?",
        "The grant of 2000 pesos was late.",
        "My unit is room 1673.",
        "[cc-9001] lower case is not an ID",
    ],
)
def test_no_article_reference(text):
    assert not has_article_ref(text)


# Question type -----------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "qtype", "cue"),
    [
        ("What happens if I do not pay?", "consequence", "what happens"),
        ("What will happen to my deposit?", "consequence", "what will happen"),
        ("Ano ang mangyayari kung hindi ako magbayad ng utang?", "consequence", "mangyayari"),
        ("Paano kung umalis ako?", "consequence", "paano kung"),
        ("How can I get my deposit back?", "procedure", "how can"),
        ("Paano ako magfa-file ng kaso?", "procedure", "paano"),
        ("What is the process for this?", "procedure", "process"),
        ("Ano ang dapat kong gawin?", "procedure", "dapat kong gawin"),
        ("Can I keep the house?", "permission", "can i"),
        ("May karapatan ba akong manatili?", "permission", "karapatan"),
        ("Puwede bang hindi ako magbayad?", "permission", "puwede"),
        ("What is a usufruct?", "definition", "what is"),
        ("What’s a usufruct?", "definition", "what's"),
        ("Ano ang ibig sabihin ng easement?", "definition", "ano ang"),
        ("Sino ang magmamana ng lupa?", "other", None),
        ("Kailangan ko bang magbayad?", "other", None),
    ],
)
def test_question_type_cues(text, qtype, cue):
    assert question_type(text) == (qtype, cue)


def test_cues_match_whole_words_only():
    # `steps` inside `footsteps`, `mean` inside `meantime`: no cue.
    assert question_type("In the meantime, I heard footsteps.") == ("other", None)


# The glossary ---------------------------------------------------------------------


def test_glossary_size_and_parts():
    """CONVENTIONS: 21 role words + 15 terms of art + 41 English + 33 Filipino = 110."""
    assert len(F.ROLE_WORDS) == 21 and len(F.TERMS_OF_ART) == 15
    assert len(F.GLOSSARY_EN) == 41 and len(F.GLOSSARY_FIL) == 33
    assert len(GLOSSARY) == 110  # no entry in two parts


@pytest.mark.parametrize(
    "word",
    "tenant landlord buyer seller borrower lender neighbour landowner co-owner farmer widow "
    "widower will owner may-ari".split(),
)
def test_persona_words_and_traps_are_not_in_the_glossary(word):
    assert word not in GLOSSARY


@pytest.mark.parametrize(
    ("word", "hit"),
    [
        ("lease", "lease"),
        ("leases", "lease"),  # English plural
        ("breaches", "breach"),  # -es
        ("lessees", "lessee"),  # a role word's plural
        ("usufruct", "usufruct"),
        ("i-evict", "evict"),  # last part of a hyphenated word
        ("i-sangla", "sangla"),
        ("pag-aari", "pag-aari"),  # a hyphenated entry, whole
        ("co-ownership", "co-ownership"),
        ("magmamana", "magmamana"),
        ("nag-file", None),  # file is not an entry
        ("nagrent", None),  # known miss: unhyphenated affixed form
        ("kontratas", None),  # no -s plural for Filipino entries
        ("lupa", None),
    ],
)
def test_legal_term(word, hit):
    assert legal_term(word) == hit


def test_every_occurrence_counts():
    f = query_features("The lease says the lease ends, and the lessee must pay rent.")
    assert f.legal_terms == ("lease", "lease", "lessee", "rent")
    assert f.n_legal_terms == 4


# Probe features: hand-computed -------------------------------------------------------


def _units():
    def u(uid, kind):
        return Unit(uid, uid.split(":", 1)[0], kind, "FAKE")

    return {
        "CC-9001": u("CC-9001", "statute"),
        "RA9999-1": u("RA9999-1", "statute"),
        "GR-000001:ruling:1": u("GR-000001:ruling:1", "decision"),
        "GR-000002:facts:1": u("GR-000002:facts:1", "decision"),
    }


A, B, C, D = "CC-9001", "RA9999-1", "GR-000001:ruling:1", "GR-000002:facts:1"


def test_probe_hand_computed():
    # bm25 [A, B, C], dense [A, C, D]:
    #   A = 1/61 + 1/61 = 2/61; C = 1/63 + 1/62; B = 1/62; D = 1/63. Order A, C, B, D.
    p = probe_features([A, B, C], [A, C, D], _units())
    assert p.probe_top1 == pytest.approx(float(Fraction(2, 61)))
    gap = Fraction(2, 61) - (Fraction(1, 63) + Fraction(1, 62))
    assert p.probe_gap12 == pytest.approx(float(gap))
    assert p.probe_agree == 0.5  # {A, C} / {A, B, C, D}
    assert p.probe_decision_share == 0.5  # C and D of 4
    assert p.probe_n_laws == 2  # CC and RA9999


def test_probe_top1_is_at_most_two_over_61():
    p = probe_features([A], [A], _units())
    assert p.probe_top1 == pytest.approx(2 / 61)
    assert p.probe_gap12 == pytest.approx(2 / 61)  # only one unit: rank 2 scores 0
    assert p.probe_agree == 1.0


def test_probe_per_list_k_cuts_before_fusion():
    p = probe_features([A, B, C], [A, C, D], _units(), per_list_k=1)
    assert p.probe_decision_share == 0.0 and p.probe_n_laws == 1  # only A survives
    assert p.probe_agree == 0.5  # agreement reads the lists' top 10, not the cut


def test_probe_reads_only_the_top_10():
    ids = [f"CC-{9100 + i}" for i in range(12)]
    units = {i: Unit(i, i, "statute", "FAKE") for i in ids}
    units[D] = Unit(D, "GR-000002", "decision", "FAKE")
    # D is rank 12 in BM25 only: outside the fused top 10.
    p = probe_features([*ids[:11], D], ids[:10], units)
    assert p.probe_decision_share == 0.0
    assert p.probe_agree == pytest.approx(10 / 10)  # both top 10s are ids[:10]


def test_probe_with_nothing_found():
    p = probe_features([], [], {})
    assert (p.probe_top1, p.probe_gap12, p.probe_agree) == (0.0, 0.0, 0.0)
    assert (p.probe_decision_share, p.probe_n_laws) == (0.0, 0)


def test_probe_unit_missing_from_the_corpus():
    with pytest.raises(KeyError, match="not in the corpus"):
        probe_features(["CC-0000"], [], _units())


def test_law_code():
    assert F.law_code("CC-1673") == "CC"
    assert F.law_code("RA9653-9") == "RA9653"
    assert F.law_code("ROC70-2") == "ROC70"


# Together ---------------------------------------------------------------------------


def test_as_dict_has_exactly_the_spec_names_and_a_one_hot_type():
    f = features("Pwede ba akong i-evict ng landlord?", bm25=[A, B], dense=[A], units=_units())
    d = f.as_dict()
    assert tuple(d) == FEATURE_NAMES
    assert sum(d[f"qtype_{q}"] for q in F.QTYPES) == 1 and d["qtype_permission"] == 1
    assert d["probe_top1"] == pytest.approx(2 / 61)
    assert d["lang"] == "fil" and d["has_article_ref"] is False


def test_without_a_probe_the_probe_fields_are_none():
    d = features("What is a usufruct?").as_dict()
    assert {d[n] for n in FEATURE_NAMES[-5:]} == {None}
    assert d["qtype_definition"] == 1


def test_a_half_given_probe_is_refused():
    with pytest.raises(ValueError, match="both ranked lists"):
        features("What is a usufruct?", bm25=[A])


def test_same_text_same_features():
    q = "Paano kung hindi ako magbayad ng upa, pwede ba akong paalisin?"
    assert features(q).as_dict() == features(q).as_dict()
    assert isinstance(features(q), Features)
