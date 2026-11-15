"""P2.1 `questions plan` on a generated FAKE corpus (Build specs: M0 seed grid)."""

from collections import Counter
from pathlib import Path

import pytest
from conftest import build_plan_corpus, write_plan_corpus

from lexroute import cli, io
from lexroute.questions import plan as qp
from lexroute.questions.stage_a import ROLE_WORDS
from lexroute.schemas import Seed

WRITERS = ("glm-5.2", "minimax-m3")


def make(corpus=None, seed=2026, **kw):
    st, me, pa, g = corpus or build_plan_corpus()
    args = dict(corpus_version="vt", books=("IV", "III", "II"), writers=WRITERS, n=50, seed=seed)
    args.update(kw)
    return qp.make_plan(st, me, pa, g, **args)


@pytest.fixture(scope="module")
def plan():
    return make()


def ins(plan):
    return [s for s in plan.seeds if not s.out_of_scope]


def test_the_grid_is_met_exactly(plan):
    seeds = ins(plan)
    assert len(seeds) == 50 and len(plan.seeds) == 55 and plan.shortfall == {}
    for lv in qp.LEVELS:
        mine = [s for s in seeds if s.spec.level == lv]
        assert Counter(s.spec.book for s in mine) == qp.LEVEL_BOOKS[lv]
        assert Counter(s.spec.fil_band_target for s in mine) == qp.LEVEL_BANDS[lv]
    assert Counter(s.spec.writer for s in seeds) == {"glm-5.2": 25, "minimax-m3": 25}
    qt = Counter(s.spec.question_type for s in seeds)
    assert qt == {"definition": 13, "permission": 13, "procedure": 12, "consequence": 12}


def test_writers_alternate_within_each_cell(plan):
    cells = Counter()
    for s in ins(plan):
        sp = s.spec
        cells[(sp.level, sp.fil_band_target, sp.book, sp.writer)] += 1
    for (lv, band, book, _w), n in cells.items():
        other = [w for w in WRITERS if (lv, band, book, w) not in cells or True]
        counts = [cells.get((lv, band, book, w), 0) for w in WRITERS]
        assert max(counts) - min(counts) <= 1, (lv, band, book, counts, other, n)


def test_out_of_scope_seeds(plan):
    oos = [s for s in plan.seeds if s.out_of_scope]
    assert [
        s.spec.topic
        for s in sorted(
            oos,
            key=lambda s: qp.OOS_TOPICS.index(
                next(t for t in qp.OOS_TOPICS if t[0] == s.spec.topic)
            ),
        )
    ] == [t for t, _ in qp.OOS_TOPICS]
    assert Counter(s.spec.fil_band_target for s in oos) == {"low": 2, "mid": 2, "high": 1}
    assert Counter(s.spec.writer for s in oos) == {"glm-5.2": 3, "minimax-m3": 2}
    for s in oos:
        assert s.spec.source_units == [] and s.spec.primary_article is None
        assert s.spec.book is None and s.gold.statutes == []
        assert dict(qp.OOS_TOPICS)[s.spec.topic] == s.spec.persona


def test_every_primary_article_differs_and_is_eligible(plan):
    st, *_ = build_plan_corpus()
    arts = qp.articles_of(st)
    prim = [s.spec.primary_article for s in ins(plan)]
    assert len(set(prim)) == 50
    for s in ins(plan):
        for u in s.spec.source_units:
            if u.startswith("CC-"):
                assert arts[u].eligible and arts[u].book in (s.spec.book, arts[u].book)
        assert arts[s.spec.primary_article].book == s.spec.book
        assert s.gold.statutes == [u for u in s.spec.source_units if u.startswith("CC-")]
        assert s.provenance.corpus_version == "vt"


def test_levels_have_the_right_units(plan):
    _, metas, passages, graph = build_plan_corpus()
    seg = {m.cite_id: m.segmentation for m in metas}
    by_id = {p.unit_id: p for p in passages}
    for s in ins(plan):
        units, lv = s.spec.source_units, s.spec.level
        if lv == "L1":
            assert len(units) == 1 and s.provenance.stage_a_units == units
        elif lv == "L2":
            a, b = units
            assert b in graph.cross_refs.get(a, []) and s.provenance.stage_a_units == units
        else:
            a, d = units
            assert d.startswith("GR-") and d in graph.article_to_decisions[a]
            assert s.provenance.segmentation == seg[d]
            shown = s.provenance.stage_a_units
            assert shown[0] == a and 1 <= len(shown) - 1 <= 3
            for uid in shown[1:]:
                assert by_id[uid].cite_id == d and a in by_id[uid].cites
        if lv != "L3":
            assert s.provenance.segmentation is None


def test_l3_passages_ruling_first_and_at_most_three():
    from lexroute.schemas import DecisionPassage

    def p(uid, seg, cites):
        return DecisionPassage(
            unit_id=uid, cite_id="GR-000001", segment=seg, part=1, text="FAKE", cites=cites
        )

    ps = [
        p("GR-000001:facts:1", "facts", ["CC-9001"]),
        p("GR-000001:ruling:1", "ruling", []),
        p("GR-000001:ruling:2", "ruling", ["CC-9001"]),
        p("GR-000001:other:1", "other", ["CC-9001"]),
        p("GR-000001:ruling:3", "ruling", ["CC-9001"]),
    ]
    assert qp.l3_passages("CC-9001", "GR-000001", ps) == [
        "GR-000001:ruling:2",
        "GR-000001:ruling:3",
        "GR-000001:facts:1",
    ]


def test_personas_fit_the_title(plan):
    st, *_ = build_plan_corpus()
    arts = qp.articles_of(st)
    for s in ins(plan):
        a = arts[s.spec.primary_article]
        allowed = qp.PERSONAS_BY_TITLE.get((a.book, a.title), qp.PERSONAS_BY_BOOK[a.book])
        assert s.spec.persona in allowed
    lease = [
        s for s in ins(plan) if arts[s.spec.primary_article].title == "VIII" and s.spec.book == "IV"
    ]
    assert lease and {s.spec.persona for s in lease} <= {"tenant", "landlord"}


def test_no_persona_is_a_role_word():
    every = {
        p for ps in [*qp.PERSONAS_BY_TITLE.values(), *qp.PERSONAS_BY_BOOK.values()] for p in ps
    } | {p for _, p in qp.OOS_TOPICS}
    for persona in every:
        assert not set(persona.split()) & ROLE_WORDS, persona


def test_same_seed_same_files_other_seed_differs(plan):
    again = make()
    assert qp.plan_csv(again.seeds) == qp.plan_csv(plan.seeds)
    assert [s.model_dump() for s in again.seeds] == [s.model_dump() for s in plan.seeds]
    assert qp.plan_csv(make(seed=7).seeds) != qp.plan_csv(plan.seeds)


def test_seed_ids_are_shuffled(plan):
    ids = [s.seed_id for s in plan.seeds]
    assert ids == [f"S{k:04d}" for k in range(1, 56)]
    # Writers alternate within cells, but not along the seed IDs.
    by_id = [s.spec.writer for s in plan.seeds]
    assert by_id != [WRITERS[k % 2] for k in range(55)]
    assert [s.spec.level for s in plan.seeds] != sorted(s.spec.level for s in plan.seeds)


def test_plan_csv_columns(plan):
    head, first = qp.plan_csv(plan.seeds).splitlines()[:2]
    assert head.split(",") == list(qp.PLAN_COLUMNS)
    assert first.split(",")[0] == "S0001"


def test_shortfall_is_reported_not_fatal():
    st, me, pa, g = build_plan_corpus()
    keep = {m.cite_id for m in me if m.cite_id <= "GR-000103"}  # only 3 decisions left
    me = [m for m in me if m.cite_id in keep]
    pa = [p for p in pa if p.cite_id in keep]
    from lexroute.ingest.citations import build_graph

    p = make((st, me, pa, build_graph(st, me)))
    assert p.shortfall and all(k[0] == "L3" for k in p.shortfall)
    assert any(line.startswith("SHORTFALL") for line in qp.summary(p))
    l3 = sum(s.spec.level == "L3" for s in p.seeds)
    assert l3 == 16 - sum(p.shortfall.values())


@pytest.mark.parametrize(
    "kw, msg",
    [
        ({"n": 40}, "only the M0 grid"),
        ({"books": ("IV", "III")}, "set for IV,III,II"),
        ({"writers": ()}, "one writer, or two different writers"),
        ({"writers": ("glm-5.2", "glm-5.2")}, "one writer, or two different writers"),
        ({"prompts": "v9"}, "the prompt sets are v1, v2, v3"),
        ({"n": 20}, "needs --after"),
    ],
)
def test_bad_inputs(kw, msg):
    with pytest.raises(qp.PlanError, match=msg):
        make(**kw)


def test_summary_lines(plan):
    text = "\n".join(qp.summary(plan))
    assert "seeds: 55 (50 in scope + 5 out of scope)" in text
    assert "  L1: 17  books IV 7 / III 5 / II 5  bands low 6 / mid 6 / high 5" in text
    assert "writers: glm-5.2 25 + 3 out of scope, minimax-m3 25 + 2 out of scope" in text
    assert "shortfall: none" in text


# The command ------------------------------------------------------------------------------

ARGS = [
    "questions",
    "plan",
    "--version",
    "v0",
    "--corpus",
    "vt",
    "--n",
    "50",
    "--books",
    "IV,III,II",
    "--writers",
    "glm-5.2,minimax-m3",
]


def test_command_writes_both_files_once(tmp_path, repo_configs, capsys):
    write_plan_corpus(Path("data"), "vt")
    assert cli.main(ARGS) == 0
    out = capsys.readouterr().out
    assert "out-of-scope topics: index/bm25_vt not found" in out.replace("\\", "/")
    seeds = io.read_jsonl("data/questions_v0.jsonl", Seed)
    assert len(seeds) == 55
    csv_sha = io.sha256_file("data/generation_plan_v0.csv")
    assert f"wrote data/generation_plan_v0.csv (sha256 {csv_sha})" in out.replace("\\", "/")
    assert cli.main(ARGS) == 1
    assert "already exists" in capsys.readouterr().err


def test_command_is_reproducible(tmp_path, repo_configs):
    write_plan_corpus(Path("data"), "vt")
    assert cli.main(ARGS) == 0
    assert cli.main([*ARGS[:3], "v0x", *ARGS[4:]]) == 0
    for name in ("generation_plan_{}.csv", "questions_{}.jsonl"):
        a, b = (io.sha256_file(Path("data") / name.format(v)) for v in ("v0", "v0x"))
        assert a == b


def test_dry_run_writes_nothing(tmp_path, repo_configs, capsys):
    write_plan_corpus(Path("data"), "vt")
    assert cli.main([*ARGS, "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "would write" in out and not Path("data/questions_v0.jsonl").exists()


def test_oos_hits_printed_with_an_index(tmp_path, repo_configs, capsys):
    from lexroute.index import bm25, load_corpus, source_records

    write_plan_corpus(Path("data"), "vt")
    corpus = load_corpus("vt")
    Path("index/bm25_vt").mkdir(parents=True)
    bm25.write(bm25.build(corpus.units), Path("index/bm25_vt"), "vt", source_records(corpus.files))
    assert cli.main(ARGS) == 0
    out = capsys.readouterr().out
    assert "top 5 BM25 hits" in out and "  passport renewal: " in out


def test_command_refuses_a_non_writer(tmp_path, repo_configs, capsys):
    write_plan_corpus(Path("data"), "vt")
    bad = [*ARGS[:-1], "gemma-4-31b,minimax-m3"]
    assert cli.main(bad) == 1
    assert "may play answering, not writing" in capsys.readouterr().err


def test_command_needs_the_corpus(tmp_path, repo_configs, capsys):
    assert cli.main(ARGS) == 1
    assert "not found" in capsys.readouterr().err


def test_command_reports_a_grid_error(tmp_path, repo_configs, capsys):
    write_plan_corpus(Path("data"), "vt")
    assert cli.main([*ARGS[:7], "40", *ARGS[8:]]) == 1
    assert "only the M0 grid" in capsys.readouterr().err


# The M0 rerun (prompt set v2, --after; Build specs: Every tunable number, M0 rerun) ----------


def test_shares_run_counts_consecutive_words():
    a = qp.words("One two three four five six")
    assert qp.shares_run(a, qp.words("zero ONE two three four, nine"), 4)
    assert not qp.shares_run(a, qp.words("zero one two three nine four five six"), 4)
    assert not qp.shares_run(a, qp.words("one two three"), 4)  # shorter than the run


@pytest.fixture(scope="module")
def rerun(plan):
    return make(n=20, writers=("glm-5.2",), prompts="v2", after=("v0", plan.seeds, set()))


def test_the_rerun_grid_is_met_exactly(rerun):
    seeds = rerun.seeds
    assert len(seeds) == 20 and not any(s.out_of_scope for s in seeds)
    assert {s.spec.writer for s in seeds} == {"glm-5.2"}
    for lv, bands in qp.RERUN_BANDS.items():
        mine = [s for s in seeds if s.spec.level == lv]
        assert Counter(s.spec.fil_band_target for s in mine) == Counter(bands)
        assert Counter(s.spec.book for s in mine) == Counter(qp.RERUN_BOOKS[lv])
    assert Counter(s.spec.question_type for s in seeds) == Counter(
        {t: 5 for t in qp.QUESTION_TYPES}
    )
    assert all(s.provenance.prompts == "v2" and s.provenance.planned_after == "v0" for s in seeds)


def test_the_rerun_draws_new_articles_and_numbers_after(plan, rerun):
    before = {s.spec.primary_article for s in plan.seeds}
    assert not before & {s.spec.primary_article for s in rerun.seeds}
    assert sorted(s.seed_id for s in rerun.seeds) == [f"S{k:04d}" for k in range(56, 76)]
    by_id = [s.spec.level for s in sorted(rerun.seeds, key=lambda s: s.seed_id)]
    assert by_id != sorted(by_id)  # IDs were given in a shuffled order


def test_the_rerun_also_skips_the_earlier_plans_primaries(plan, rerun):
    """A primary article named only in the earlier plan CSV (e.g. before a relabel) is not
    drawn either."""
    drawn = rerun.seeds[0].spec.primary_article
    p = make(n=20, writers=("glm-5.2",), prompts="v2", after=("v0", plan.seeds, {drawn}))
    assert drawn not in {s.spec.primary_article for s in p.seeds}
    assert p.after_primaries == rerun.after_primaries + 1


def test_the_rerun_prefers_decisions_the_earlier_version_did_not_use(plan, rerun):
    used = {u for s in plan.seeds for u in s.spec.source_units if u.startswith("GR-")}
    l3 = [s.spec.source_units[1] for s in rerun.seeds if s.spec.level == "L3"]
    fresh = [d for d in l3 if d not in used]
    assert len(l3) == 6 and len(fresh) >= 1


def test_rerun_summary_lines(rerun):
    text = "\n".join(qp.summary(rerun))
    assert "seeds: 20 (20 in scope + 0 out of scope)" in text
    assert "  L3: 6  books IV 4 / III 1 / II 1  bands low 2 / mid 2 / high 2" in text
    assert "writers: glm-5.2 20 + 0 out of scope" in text
    assert "(prompt set v2: L3 pairs left out because every citing passage quotes 12+ " in text
    assert "seed IDs S0056-S0075" in text


def _quoting_corpus():
    """The FAKE corpus with one ruling passage that quotes the first article it cites."""
    st, me, pa, g = build_plan_corpus()
    text = {u.cite_id: u.text for u in st}
    ruling = next(p for p in pa if p.segment == "ruling" and p.cites)
    quoted = ruling.cites[0]
    ruling.cites = [quoted]  # it now cites only the article it quotes
    ruling.text = f"FAKE. The article provides: {text[quoted]} FAKE."
    return (st, me, pa, g), quoted, ruling


def test_the_quote_filter_drops_a_pair_whose_only_passage_quotes():
    corpus, quoted, ruling = _quoting_corpus()
    pair = (quoted, ruling.cite_id)
    v1 = make(corpus)
    v2 = make(corpus, prompts="v2")
    book = next(u.book for u in corpus[0] if u.cite_id == quoted)
    assert pair in v1.pools.l3[book] and pair not in v2.pools.l3[book]
    assert v1.pools.l3_quoting is None and v2.pools.l3_quoting[book] == 1
    assert "every citing passage quotes" not in "\n".join(qp.summary(v1))


def test_l3_passages_leave_out_a_quoting_passage():
    from lexroute.schemas import DecisionPassage

    art = "FAKE one two three four five six seven eight nine ten eleven twelve thirteen"

    def p(uid, text):
        return DecisionPassage(
            unit_id=uid, cite_id="GR-000001", segment="ruling", part=1, text=text, cites=["CC-1"]
        )

    ps = [
        p("GR-000001:ruling:1", "It says: one two three four five six seven eight nine ten eleven"),
        p(
            "GR-000001:ruling:2",
            "FAKE one two three four five six seven eight nine ten eleven twelve",
        ),
    ]
    assert qp.l3_passages("CC-1", "GR-000001", ps) == [p.unit_id for p in ps]
    assert qp.l3_passages("CC-1", "GR-000001", ps, art) == ["GR-000001:ruling:1"]


def test_command_plans_the_rerun_after_an_earlier_version(tmp_path, repo_configs, capsys):
    write_plan_corpus(Path("data"), "vt")
    assert cli.main(ARGS) == 0
    capsys.readouterr()
    rerun = [*ARGS[:3], "v0d", *ARGS[4:7], "20", *ARGS[8:-1], "glm-5.2"]
    rerun += ["--after", "v0", "--prompts", "v2"]
    assert cli.main(rerun) == 0
    out = capsys.readouterr().out
    assert "prompt set v2" in out and "seed IDs S0056-S0075" in out
    assert "out-of-scope topics" not in out
    seeds = io.read_jsonl("data/questions_v0d.jsonl", Seed)
    assert len(seeds) == 20 and all(s.provenance.planned_after == "v0" for s in seeds)


def test_command_refuses_a_bad_after(tmp_path, repo_configs, capsys):
    write_plan_corpus(Path("data"), "vt")
    base = [*ARGS[:7], "20", *ARGS[8:-1], "glm-5.2", "--prompts", "v2"]
    assert cli.main([*base, "--after", "v0b"]) == 1
    assert "data/questions_v0b.jsonl not found" in capsys.readouterr().err.replace("\\", "/")
    assert cli.main([*base, "--after", "v0"]) == 1
    assert "must be an earlier one" in capsys.readouterr().err


def test_gold_is_every_statute_source_whatever_its_law(plan):
    """Until 2026-11-15 gold kept only IDs starting `CC-`, so a special law's section
    (RA9653-9, ROC70-2 at full scale) would have left gold without a word."""
    for s in plan.seeds:
        assert s.gold.statutes == [u for u in s.spec.source_units if not u.startswith("GR-")]
    l3 = [s for s in plan.seeds if s.spec.level == "L3"]
    assert l3 and all(len(s.gold.statutes) == 1 and len(s.spec.source_units) == 2 for s in l3)
