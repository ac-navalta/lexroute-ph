"""Route R1: single-step hybrid (Build specs: Route mechanics; Design: Retrieval routes; P3.2).

BM25 on the question as written, dense on the question as written, fused with RRF. In
`retrieval.mode: dense_only` (C1) only the dense list is made: RRF over one list keeps its
order, so C1's ranking is the dense ranking. No LLM call.

R1's two lists are also the router's probe (`features.probe_features`), so a question routed
to R1 is not searched twice.
"""

from __future__ import annotations

from lexroute.routes import RouteResult, Searcher

ROUTE = "R1"


def run(question: str, searcher: Searcher) -> RouteResult:
    lists = []
    if searcher.mode == "hybrid":
        lists.append(searcher.bm25_list(question))
    lists.append(searcher.dense_list(question))
    return RouteResult(
        route=ROUTE, lists=tuple(lists), fused=searcher.fuse(lists), retrieval_ops=len(lists)
    )
