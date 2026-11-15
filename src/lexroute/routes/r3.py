"""Route R3: multi-step with citation links (Build specs: Route mechanics; Design: Retrieval
routes; P3.4).

1. One call to `decompose_v1.txt` splits the question into at most `r3.max_subqueries` (3)
   English sub-queries.
2. R1's two lists for each sub-query: `sub1_bm25`, `sub1_dense`, `sub2_bm25`, ...
3. One hop of links from each sub-query's fused top `r3.link_window` units: an article adds up
   to `decisions_per_article` citing decisions (each by its passage most similar to the
   sub-query); a decision passage adds the articles it cites (every part).
4. The linked units enter fusion as one more list, `links`, ordered by their parent's rank and
   cut to `retrieval.per_list_k` like every other list.

Like R2, the generated sub-queries are search text only; the context is built from corpus
units by `assemble.py`.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from lexroute.config import R3Cfg, check_iterations
from lexroute.eval.retrieval import cite_of
from lexroute.llm import LLMBackend
from lexroute.routes import RankedList, RouteResult, Searcher, json_call
from lexroute.schemas import CitationGraph, DecisionPassage, LlmCall, StatuteUnit

ROUTE = "R3"


@dataclass(frozen=True)
class Links:
    """The citation links R3 follows, by ID (Build specs: Route mechanics, R3 in detail)."""

    article_to_decisions: Mapping[str, Sequence[str]]  # article cite_id -> decision cite_ids
    passages_of: Mapping[str, Sequence[str]]  # decision cite_id -> its passage unit_ids
    cites_of: Mapping[str, Sequence[str]]  # passage unit_id -> article cite_ids it cites
    units_of: Mapping[str, Sequence[str]]  # article cite_id -> its unit_ids (parts, in order)
    types: Mapping[str, str] = field(default_factory=dict)  # unit_id -> statute | decision

    @classmethod
    def build(cls, units: Iterable[StatuteUnit | DecisionPassage], graph: CitationGraph) -> Links:
        passages_of: dict[str, list[str]] = {}
        cites_of: dict[str, list[str]] = {}
        units_of: dict[str, list[str]] = {}
        types: dict[str, str] = {}
        for u in units:
            types[u.unit_id] = u.type
            if isinstance(u, DecisionPassage):
                passages_of.setdefault(u.cite_id, []).append(u.unit_id)
                cites_of[u.unit_id] = list(u.cites)
            else:
                units_of.setdefault(u.cite_id, []).append(u.unit_id)
        return cls(graph.article_to_decisions, passages_of, cites_of, units_of, types)


def clean_subqueries(raw: Sequence[Any], cap: int) -> list[str]:
    """Drop blanks and repeats (ignoring case and spacing); keep the first `cap`."""
    out: list[str] = []
    seen: set[str] = set()
    for q in raw:
        if not isinstance(q, str):
            continue
        text = " ".join(q.split())
        key = text.casefold()
        if text and key not in seen:
            seen.add(key)
            out.append(text)
    return out[:cap]


def _valid_decomposition(data: Any) -> bool:
    return (
        isinstance(data, dict)
        and isinstance(data.get("subqueries"), list)
        and bool(clean_subqueries(data["subqueries"], 3))
    )


def link_children(
    window: Sequence[str],
    vec,
    searcher: Searcher,
    links: Links,
    decisions_per_article: int,
) -> list[tuple[int, int, str]]:
    """(parent rank, order under the parent, child unit_id) for one sub-query's window."""
    out: list[tuple[int, int, str]] = []
    for rank, uid in enumerate(window, start=1):
        kind = links.types.get(uid)
        if kind == "statute":
            best: list[tuple[float, str, str]] = []  # (similarity, decision, passage)
            for d in links.article_to_decisions.get(cite_of(uid), ()):
                sims = searcher.similarity(vec, links.passages_of.get(d, ()))
                if sims:
                    p = min(sims, key=lambda u: (-sims[u], u))
                    best.append((sims[p], d, p))
            best.sort(key=lambda t: (-t[0], t[1]))
            out += [(rank, i, p) for i, (_, _, p) in enumerate(best[:decisions_per_article])]
        elif kind == "decision":
            children = [c for a in links.cites_of.get(uid, ()) for c in links.units_of.get(a, ())]
            out += [(rank, i, c) for i, c in enumerate(children)]
    return out


def run(
    question: str,
    searcher: Searcher,
    llm: LLMBackend,
    links: Links,
    r3: R3Cfg,
    *,
    decompose_prompt: str = "prompts/decompose_v1.txt",
    thinking: bool = False,
) -> RouteResult:
    check_iterations(r3)
    calls: list[LlmCall] = []
    data = json_call(
        llm, "decompose", decompose_prompt, calls, _valid_decomposition,
        thinking=thinking, question=question,
    )  # fmt: skip
    subs = clean_subqueries(data["subqueries"], r3.max_subqueries)
    lists: list[RankedList] = []
    linked: list[tuple[int, int, int, str, float]] = []  # rank, sub, order, unit, parent score
    for n, sub in enumerate(subs, start=1):
        pair = [searcher.bm25_list(sub, f"sub{n}_bm25"), searcher.dense_list(sub, f"sub{n}_dense")]
        lists += pair
        if r3.link_hops == 0:
            continue
        fused = searcher.fuse(pair)[: r3.link_window]
        score = {f.unit_id: float(f.score) for f in fused}
        window = [f.unit_id for f in fused]
        vec = searcher.encode(sub)
        for rank, order, child in link_children(
            window, vec, searcher, links, r3.decisions_per_article
        ):
            linked.append((rank, n, order, child, score[window[rank - 1]]))
    linked.sort(key=lambda t: (t[0], t[1], t[2], t[3]))
    first: dict[str, float] = {}
    for _, _, _, child, parent_score in linked:
        first.setdefault(child, parent_score)
    if first:
        # Cut to per_list_k like every other list, so the logged list is exactly what fusion
        # used and a rescore from the log rebuilds the same ranking (Build specs: Route
        # mechanics, the `links` list).
        kept = list(first.items())[: searcher.k]
        lists.append(RankedList("links", tuple(u for u, _ in kept), tuple(s for _, s in kept)))
    return RouteResult(
        route=ROUTE,
        lists=tuple(lists),
        fused=searcher.fuse(lists),
        retrieval_ops=len(lists),
        llm_calls=calls,
        queries={f"sub{n}": q for n, q in enumerate(subs, start=1)},
    )
