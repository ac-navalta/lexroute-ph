"""Route R3, multi-step with citation links, on FAKE corpora with the stub LLM (P3.4).

Runbook P3.4, done when: tests confirm the sub-question limit, the one-hop limit and the
iteration cap. In the fixture corpus GR-000001:ruling:1 cites CC-9004 and CC-9020, and
GR-000001:facts:1 cites CC-9004, so the graph is CC-9004 -> GR-000001, CC-9020 -> GR-000001.
"""

import json

import pytest
from conftest import CONFIGS, FakeEncoder, build_route_corpus, route_searcher

from lexroute.assemble import assemble
from lexroute.config import ConfigError, load_config
from lexroute.index import Unit
from lexroute.index.bm25 import Bm25Index, build
from lexroute.index.dense import DenseIndex
from lexroute.llm import LLMError
from lexroute.llm.stub import StubBackend
from lexroute.routes import Searcher, r3
from lexroute.schemas import CitationGraph, DecisionPassage

S1 = "masoro duline nive goza tibove"  # CC-9004's FAKE words
S2 = "tusa puba bedavo rodi loli bavu zani voda"  # GR-000001:ruling:1's FAKE words
GRAPH = CitationGraph(
    article_to_decisions={"CC-9004": ["GR-000001"], "CC-9020": ["GR-000001"]},
    decision_to_articles={"GR-000001": ["CC-9004", "CC-9020"]},
)


@pytest.fixture(scope="module")
def corpus():
    c = build_route_corpus()
    c["links"] = r3.Links.build(c["records"].values(), GRAPH)
    return c


def r3cfg(**update):
    return load_config(CONFIGS / "c4.yaml").config.r3.model_copy(update=update)


def stub(subqueries):
    return StubBackend(responses={"decompose": json.dumps({"subqueries": subqueries})})


def run(corpus, subqueries, **update):
    return r3.run(
        "FAKE: a question", route_searcher(corpus, "c4"), stub(subqueries), corpus["links"],
        r3cfg(**update),
    )  # fmt: skip


def test_hand_computed_links_with_a_window_of_one(corpus):
    r = run(corpus, [S1, S2], link_window=1)
    assert [x.name for x in r.lists] == [
        "sub1_bm25", "sub1_dense", "sub2_bm25", "sub2_dense", "links",
    ]  # fmt: skip
    assert r.retrieval_ops == 5 and r.n_lists == 5
    # sub1's window is [CC-9004]: it adds GR-000001's passage most similar to sub1.
    # sub2's window is [GR-000001:ruling:1]: it adds the articles it cites, in order.
    s = route_searcher(corpus, "c4")
    sims = s.similarity(s.encode(S1), corpus["links"].passages_of["GR-000001"])
    best = min(sims, key=lambda u: (-sims[u], u))
    assert r.list_ids("links") == [best, "CC-9004", "CC-9020"]
    # Each link's score is its parent's fused score (both parents are rank 1 in both lists).
    links = next(x for x in r.lists if x.name == "links")
    assert links.scores == pytest.approx((2 / 61, 2 / 61, 2 / 61))
    assert r.queries == {"sub1": S1, "sub2": S2}
    assert [c.purpose for c in r.llm_calls] == ["decompose"]
    assert r.llm_calls[0].prompt_version == "decompose_v1"


def test_at_most_three_subqueries(corpus):
    """Blank and repeated sub-queries are dropped, then the first 3 are kept."""
    subs = [S1, "  ", "MASORO  duline nive goza tibove", S2, "third one", "fourth one"]
    r = run(corpus, subs)
    assert r.queries == {"sub1": S1, "sub2": S2, "sub3": "third one"}
    assert [x.name for x in r.lists if x.name.startswith("sub")] == [
        "sub1_bm25", "sub1_dense", "sub2_bm25", "sub2_dense", "sub3_bm25", "sub3_dense",
    ]  # fmt: skip


def test_one_subquery_is_allowed(corpus):
    r = run(corpus, [S1], link_window=1)
    assert [x.name for x in r.lists] == ["sub1_bm25", "sub1_dense", "links"]


def test_one_hop_only(corpus):
    """Every linked unit is a child of a unit in some sub-query's window; nothing linked is
    expanded again. With the default window of 10."""
    r = run(corpus, [S1, S2])
    s = route_searcher(corpus, "c4")
    links = corpus["links"]
    allowed = set()
    for sub in (S1, S2):
        window = [f.unit_id for f in s.fuse([s.bm25_list(sub), s.dense_list(sub)])][:10]
        vec = s.encode(sub)
        allowed |= {c for _, _, c in r3.link_children(window, vec, s, links, 2)}
    assert set(r.list_ids("links")) == allowed
    # The links list never repeats a unit.
    assert len(r.list_ids("links")) == len(set(r.list_ids("links")))


def test_link_hops_0_turns_linking_off(corpus):
    r = run(corpus, [S1, S2], link_hops=0)
    assert "links" not in [x.name for x in r.lists]
    assert r.retrieval_ops == 4


def test_no_links_list_when_nothing_links(corpus):
    """A sub-query whose window holds no linked unit adds no empty `links` list."""
    r = run(corpus, ["kidu rupati kupapo roto"], link_window=1)  # CC-9001: cited by no one
    assert [x.name for x in r.lists] == ["sub1_bm25", "sub1_dense"]


@pytest.mark.parametrize("n", [2, 3])
def test_iterations_above_1_are_refused(corpus, n):
    with pytest.raises(ConfigError, match=f"r3.max_iterations is {n}: only 1 is accepted"):
        run(corpus, [S1], max_iterations=n)


def test_the_iteration_cap_stays_at_3():
    from pydantic import ValidationError

    from lexroute.config import R3Cfg

    with pytest.raises(ValidationError):
        R3Cfg(max_subqueries=3, link_hops=1, decisions_per_article=2, link_window=10,
              max_iterations=4)  # fmt: skip


@pytest.mark.parametrize(
    "bad", [{"subqueries": []}, {"subqueries": ["  ", ""]}, {"subqueries": "x"}, {"q": ["x"]}]
)
def test_a_decomposition_with_no_subquery_fails_the_question(corpus, bad):
    llm = StubBackend(responses={"decompose": json.dumps(bad)})
    with pytest.raises(LLMError, match="decompose_v1: no valid reply after 3 tries"):
        r3.run("FAKE: q", route_searcher(corpus, "c4"), llm, corpus["links"], r3cfg())


def test_no_subquery_text_reaches_the_context(corpus):
    r = run(corpus, ["FAKEMARKERSUB " + S1, S2])
    context = assemble(r.fused, corpus["records"], n_lists=r.n_lists).render()
    assert "FAKEMARKERSUB" not in context
    assert "CC-9004" in context  # found by sub1 and linked from sub2


def test_the_default_stub_decomposition_works(corpus):
    r = r3.run("FAKE: q", route_searcher(corpus, "c4"), StubBackend(), corpus["links"], r3cfg())
    assert r.queries == {"sub1": "FAKE STUB rule", "sub2": "FAKE STUB exception"}


# Which citing decisions: a synthetic FAKE corpus ----------------------------------------------


def tiny():
    """CC-9101 is cited by three FAKE decisions; their passages differ in how much they share
    with the sub-query `alpha` under the bag-of-words FakeEncoder."""
    statutes = [Unit("CC-9101", "CC-9101", "statute", "alpha alpha alpha")]
    texts = {
        "GR-000201:facts:1": "beta gamma",  # similarity 0 to `alpha`
        "GR-000202:facts:1": "alpha beta",  # 1/sqrt(2)
        "GR-000203:facts:1": "delta",  # 0
        "GR-000203:ruling:1": "alpha alpha",  # 1
    }
    passages = [
        DecisionPassage(unit_id=u, cite_id=u.split(":")[0], segment=u.split(":")[1], part=1,
                        text=t, cites=["CC-9101"])
        for u, t in texts.items()
    ]  # fmt: skip
    units = statutes + [Unit(p.unit_id, p.cite_id, "decision", p.text) for p in passages]
    enc = FakeEncoder()
    dense = DenseIndex([u.unit_id for u in units], [u.cite_id for u in units],
                       enc.encode([u.text for u in units]), enc.info())  # fmt: skip
    cfg = load_config(CONFIGS / "c4.yaml").config.retrieval
    s = Searcher(cfg, bm25=Bm25Index.from_build(build(units)), dense=dense, encoder=enc)
    graph = CitationGraph(article_to_decisions={"CC-9101": ["GR-000201", "GR-000202", "GR-000203"]})
    statute = type("S", (), {"unit_id": "CC-9101", "cite_id": "CC-9101", "type": "statute"})()
    return s, r3.Links.build([statute, *passages], graph)


def test_the_most_similar_decisions_are_kept():
    s, links = tiny()
    children = r3.link_children(["CC-9101"], s.encode("alpha"), s, links, decisions_per_article=2)
    # GR-000203 by its ruling passage (1.0), then GR-000202 (0.71); GR-000201 (0) is left out.
    assert children == [(1, 0, "GR-000203:ruling:1"), (1, 1, "GR-000202:facts:1")]


def test_a_cited_article_adds_every_part():
    s, _ = tiny()
    links = r3.Links(
        article_to_decisions={},
        passages_of={},
        cites_of={"GR-000301:ruling:1": ["CC-9201", "CC-9999"]},  # CC-9999 is not in the corpus
        units_of={"CC-9201": ["CC-9201#p1", "CC-9201#p2"]},
        types={"GR-000301:ruling:1": "decision"},
    )
    children = r3.link_children(["GR-000301:ruling:1"], s.encode("alpha"), s, links, 2)
    assert children == [(1, 0, "CC-9201#p1"), (1, 1, "CC-9201#p2")]


def test_clean_subqueries():
    assert r3.clean_subqueries(["a", "A ", " b  c", 3, None, "b c", "d", "e"], 3) == [
        "a",
        "b c",
        "d",
    ]


def test_the_links_list_is_cut_to_per_list_k_like_every_other_list(corpus):
    """What is logged is what was fused (2026-11-15): with per_list_k 2, the three linked
    units of the hand-computed case become two, and fusing the logged lists with no further
    cut gives the run's own ranking."""
    from lexroute.assemble import lists_from_retrieved, rrf

    s = route_searcher(corpus, "c4", per_list_k=2)
    r = r3.run("FAKE: a question", s, stub([S1, S2]), corpus["links"], r3cfg(link_window=1))
    links = next(x for x in r.lists if x.name == "links")
    assert len(links.unit_ids) == 2 and all(len(x.unit_ids) <= 2 for x in r.lists)
    rebuilt = rrf(lists_from_retrieved(r.retrieved()), per_list_k=10**9)
    assert [(f.unit_id, f.score) for f in rebuilt] == [(f.unit_id, f.score) for f in r.fused]


def test_a_sub_query_is_encoded_once(corpus):
    """R3 searches with a sub-query and ranks linked passages by the same vector; the
    searcher keeps the last vector, so the encoder runs once per sub-query, not twice."""
    s = route_searcher(corpus, "c4")
    calls = []
    real = s._encoder.encode
    s._encoder.encode = lambda texts: calls.append(list(texts)) or real(texts)
    r3.run("FAKE: a question", s, stub([S1, S2]), corpus["links"], r3cfg())
    assert calls == [[S1], [S2]]
