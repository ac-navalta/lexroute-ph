"""Route R2: the cross-lingual bridge (Build specs: Route mechanics; Design: Retrieval routes;
P3.3).

1. One call to `rewrite_v1.txt` turns the question into a short English legal search query.
2. With `r2.hyde` on, one call to `hyde_v1.txt` writes a hypothetical English provision from
   the rewrite (a search aid; it does not need to be right).
3. Lists: BM25 and dense on the rewrite, dense on the HyDE passage (if on), dense on the
   question as written; fused with RRF.

The generated text is only ever a query. The route returns unit IDs; the generator's context
is built by `assemble.py` from corpus units alone, so no rewrite or HyDE text can reach it
(Design: generated text is a search aid only; tested in `test_routes_r2.py`).
"""

from __future__ import annotations

from lexroute.llm import LLMBackend
from lexroute.routes import RouteResult, Searcher, json_call, nonempty_text
from lexroute.schemas import LlmCall

ROUTE = "R2"


def run(
    question: str,
    searcher: Searcher,
    llm: LLMBackend,
    *,
    hyde: bool = False,
    rewrite_prompt: str = "prompts/rewrite_v1.txt",
    hyde_prompt: str = "prompts/hyde_v1.txt",
    thinking: bool = False,
) -> RouteResult:
    calls: list[LlmCall] = []
    rewrite = json_call(
        llm, "rewrite", rewrite_prompt, calls, nonempty_text("query"),
        thinking=thinking, question=question,
    )["query"].strip()  # fmt: skip
    queries = {"rewrite": rewrite}
    lists = [
        searcher.bm25_list(rewrite, "rewrite_bm25"),
        searcher.dense_list(rewrite, "rewrite_dense"),
    ]
    if hyde:
        passage = json_call(
            llm, "hyde", hyde_prompt, calls, nonempty_text("passage"),
            thinking=thinking, query=rewrite,
        )["passage"].strip()  # fmt: skip
        queries["hyde"] = passage
        lists.append(searcher.dense_list(passage, "hyde"))
    lists.append(searcher.dense_list(question, "dense"))
    return RouteResult(
        route=ROUTE,
        lists=tuple(lists),
        fused=searcher.fuse(lists),
        retrieval_ops=len(lists),
        llm_calls=calls,
        queries=queries,
    )
