"""Route R2, the cross-lingual bridge, on the FAKE fixture corpus with the stub LLM (P3.3).

Runbook P3.3, done when: a test confirms that no generated text ever reaches the
generator's context (`test_no_generated_text_reaches_the_context`).
"""

import json

import pytest
from conftest import build_route_corpus, route_searcher

from lexroute.assemble import assemble
from lexroute.llm import LLMError
from lexroute.llm.stub import StubBackend
from lexroute.routes import r2

# A Tagalog-shaped FAKE question with none of the fixture corpus's words: only the bridge
# (the rewrite, in the corpus's "English") can find CC-9001.
QUESTION = "FAKE: pwede ba akong paalisin agad ng may-ari ng bahay?"
REWRITE = "FAKEMARKERREWRITE rupati kupapo roto finavo tesa"
PASSAGE = "FAKEMARKERHYDE the kidu of a rupati shall kupapo the roto"


class Recording(StubBackend):
    """The stub, keeping every prompt it was sent and the thinking setting of each call."""

    def __init__(self, **kw):
        super().__init__(**kw)
        self.prompts: list[tuple[str, str, bool]] = []

    def _generate(self, prompt_name, prompt):
        self.prompts.append((prompt_name, prompt, self.thinking))
        return super()._generate(prompt_name, prompt)


def stub(**extra):
    responses = {
        "rewrite": json.dumps({"query": REWRITE}),
        "hyde": json.dumps({"passage": PASSAGE}),
    }
    responses.update(extra)
    return Recording(model="stub-generator", responses=responses)


@pytest.fixture(scope="module")
def corpus():
    return build_route_corpus()


def test_r2_lists_without_hyde(corpus):
    r = r2.run(QUESTION, route_searcher(corpus, "c3"), stub())
    assert r.route == "R2"
    assert [x.name for x in r.lists] == ["rewrite_bm25", "rewrite_dense", "dense"]
    assert r.retrieval_ops == 3 and r.n_lists == 3
    assert [c.purpose for c in r.llm_calls] == ["rewrite"]
    assert r.llm_calls[0].prompt_version == "rewrite_v1"
    assert r.llm_calls[0].model == "stub-generator"
    assert r.queries == {"rewrite": REWRITE}


def test_r2_lists_with_hyde(corpus):
    llm = stub()
    r = r2.run(QUESTION, route_searcher(corpus, "c3"), llm, hyde=True)
    assert [x.name for x in r.lists] == ["rewrite_bm25", "rewrite_dense", "hyde", "dense"]
    assert r.retrieval_ops == 4
    assert [(c.purpose, c.prompt_version) for c in r.llm_calls] == [
        ("rewrite", "rewrite_v1"),
        ("hyde", "hyde_v1"),
    ]
    # HyDE writes from the rewrite (decided 2026-11-13), never from the raw question.
    hyde_prompt = llm.prompts[1][1]
    assert f"QUESTION: {REWRITE}" in hyde_prompt and QUESTION not in hyde_prompt
    # The rewrite prompt is the spec's, filled with the question.
    assert llm.prompts[0][1].rstrip().endswith('Return only JSON: {"query": "..."}')
    assert f"QUESTION: {QUESTION}" in llm.prompts[0][1]


def test_the_bridge_finds_what_the_question_alone_cannot(corpus):
    r = r2.run(QUESTION, route_searcher(corpus, "c3"), stub())
    assert "CC-9001" not in r.list_ids("dense")[:3]  # the question as written: no shared words
    assert r.list_ids("rewrite_bm25")[0] == "CC-9001"
    assert r.list_ids("rewrite_dense")[0] == "CC-9001"
    assert r.fused[0].unit_id == "CC-9001"


def test_no_generated_text_reaches_the_context(corpus):
    """Runbook P3.3: the rewrite and the HyDE passage are search aids only."""
    r = r2.run(QUESTION, route_searcher(corpus, "c3"), stub(), hyde=True)
    a = assemble(r.fused, corpus["records"], n_lists=r.n_lists)
    context = a.render()
    assert a.entries, "the context should not be empty"
    for marker in ("FAKEMARKERREWRITE", "FAKEMARKERHYDE", REWRITE, PASSAGE):
        assert marker not in context
    # Every context entry is a corpus unit, with the unit's own text and nothing else.
    for e in a.entries:
        assert e.text == corpus["records"][e.unit_id].text
    # The context depends only on the fused unit IDs: the same IDs give the same context.
    assert assemble(r.fused, corpus["records"], n_lists=r.n_lists).render() == context


def test_a_bad_reply_is_retried_and_every_try_is_counted(corpus):
    llm = stub(rewrite=["not json", json.dumps({"query": REWRITE})])
    r = r2.run(QUESTION, route_searcher(corpus, "c3"), llm)
    assert [c.purpose for c in r.llm_calls] == ["rewrite", "rewrite"]  # both tries cost tokens
    assert r.queries["rewrite"] == REWRITE


@pytest.mark.parametrize("bad", ["not json", json.dumps({"query": "  "}), json.dumps(["x"])])
def test_a_rewrite_still_bad_after_two_retries_fails_the_question(corpus, bad):
    """No fallback to R1's lists (decided 2026-11-13): the error reaches the run."""
    llm = stub(rewrite=bad)
    with pytest.raises(LLMError, match="rewrite_v1: no valid reply after 3 tries"):
        r2.run(QUESTION, route_searcher(corpus, "c3"), llm)
    assert len(llm.prompts) == 3


def test_a_bad_hyde_reply_fails_the_question(corpus):
    with pytest.raises(LLMError, match="hyde_v1"):
        r2.run(QUESTION, route_searcher(corpus, "c3"), stub(hyde="{}"), hyde=True)


def test_helper_calls_use_the_aux_thinking_setting(corpus):
    llm = stub()
    r2.run(QUESTION, route_searcher(corpus, "c3"), llm, hyde=True)
    assert [t for _, _, t in llm.prompts] == [False, False]  # aux_thinking: off (frozen)
    llm = stub()
    r2.run(QUESTION, route_searcher(corpus, "c3"), llm, thinking=True)
    assert [t for _, _, t in llm.prompts] == [True]


def test_the_default_stub_rewrite_works(corpus):
    """The plain stub (no overrides) gives a valid rewrite, so CI runs need no setup."""
    r = r2.run(QUESTION, route_searcher(corpus, "c3"), StubBackend(), hyde=True)
    assert r.queries["rewrite"].startswith("FAKE STUB")
    assert r.retrieval_ops == 4
