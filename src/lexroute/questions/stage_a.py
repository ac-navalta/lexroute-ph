"""P2.2 Stage A: provision to situation (Build specs: Stage A prompt; Banned terms).

For each seed, its own writer reads the source units (D6: for an L3 seed, the decision's
passages that cite the primary article) and writes a lay situation, the legal issue and 2-4
answer points, each tied to one of the seed's sources. The banned terms, the article's most
distinctive words, are computed here and given to the writer to avoid.

Out-of-scope seeds get their topic instead of sources (`qgen_oos_v1`), and the code sets
their one fixed answer point.

A seed's prompt set (`provenance.prompts`, Build specs: Prompt sets) picks the files. Set v2
also asks for a brief, `ask` and `key_facts`, which both Stage B calls receive; so the reply
checks keep source wording out of it (no run of 8 words from SOURCES), and the banned terms
follow the v2 rule (multi-word terms and two fixed lists of legal words).
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass

from lexroute.index.bm25 import STOPWORDS as BM25_STOPWORDS
from lexroute.questions import BRIEF_SETS, fill, load_prompt, note
from lexroute.questions.plan import Article, shares_run, words
from lexroute.questions.writers import CallLog, current_try, json_call, stage_done
from lexroute.schemas import AnswerPoint, DecisionPassage, Seed, StageA

PROMPT = "qgen_a_v1"
PROMPT_OOS = "qgen_oos_v1"
PROMPTS = {
    "v1": ("qgen_a_v1", "qgen_oos_v1"),
    "v2": ("qgen_a_v2", "qgen_oos_v2"),
    "v3": ("qgen_a_v2", "qgen_oos_v2"),  # set v3 changes only the check prompt
}
TOP_TERMS = 8
SOURCE_RUN = 8  # Build specs, Every tunable number: Stage A source-run guard (set v2)
KEY_FACTS = (2, 3)
OOS_POINT = (
    "The question falls outside the civil-law sources; the answer must say so and point the "
    "person to the right kind of help (the government office that handles it)."
)

# Build specs, Banned terms, item 2: the fixed list of legal role words.
ROLE_WORDS = frozenset(
    "lessor lessee vendor vendee obligor obligee heir donor donee mortgagor mortgagee bailor "
    "bailee depositor depositary usufructuary testator devisee legatee pledgor pledgee".split()
)
# Build specs, Banned terms, from prompt set v2, item 3: the fixed legal terms of art.
TERMS_OF_ART = frozenset(
    "usufruct easement servitude novation rescission accretion alluvion avulsion solidary "
    "legitime collation antichresis subrogation quasi-delict laches".split()
)
# Stopwords for the TF-IDF terms: the BM25 list plus common English function words and the
# Code's own boilerplate, so the top terms are content words. (A small choice; see the
# commit message.)
STOPWORDS = BM25_STOPWORDS | frozenset(
    """about above after again against all also am any because been before being below between
    both can could did do does doing down during each few from further had has have having he
    her here hers herself him himself his how i its itself just me more most my myself nor now
    off once only other ought our ours ourselves out over own same she should so some than
    those through too under until up upon very we were what when where which while who whom
    why would you your yours yourself shall may must article articles provided preceding
    following thereof therein hereof herein whereby said one two three""".split()
)
_TOKEN = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*")
_ARTICLE_REF = re.compile(r"\b(?:art(?:icle)?s?\.?\s*\d|civil code|\[?(?:CC|GR)-[0-9A-Z])", re.I)


def tokens(text: str) -> list[str]:
    """Lower-case words without digits, stopwords dropped (single letters too)."""
    return [t for t in _TOKEN.findall(text.casefold()) if t not in STOPWORDS and len(t) > 1]


def _terms(toks: list[str]) -> list[str]:
    return toks + [f"{a} {b}" for a, b in zip(toks, toks[1:], strict=False)]


@dataclass
class BannedTerms:
    """TF-IDF over every Civil Code article (unigrams and bigrams, stopwords removed)."""

    articles: dict[str, Article]

    def __post_init__(self) -> None:
        self.tf = {cid: Counter(_terms(tokens(a.text))) for cid, a in self.articles.items()}
        df: Counter = Counter()
        for counts in self.tf.values():
            df.update(counts.keys())
        n = len(self.tf)
        self.idf = {t: math.log((1 + n) / (1 + d)) + 1 for t, d in df.items()}

    def for_article(self, cite_id: str, rule: str = "v1") -> list[str]:
        a = self.articles[cite_id]
        tf = self.tf[cite_id]
        present = set(tokens(a.text))

        def has(w: str) -> bool:
            return w in present or f"{w}s" in present

        roles = sorted(w for w in ROLE_WORDS if has(w))
        if rule == "v1":
            ranked = sorted(tf, key=lambda t: (-tf[t] * self.idf[t], t))[:TOP_TERMS]
            heading = _terms(tokens(a.heading or ""))
            return list(dict.fromkeys([*ranked, *heading, *roles]))
        # v2: multi-word TF-IDF terms, the whole heading and its two-word terms, and single
        # words only from the two fixed lists.
        multi = [t for t in tf if " " in t]
        ranked = sorted(multi, key=lambda t: (-tf[t] * self.idf[t], t))[:TOP_TERMS]
        head = tokens(a.heading or "")
        heading = [" ".join(head)] if len(head) > 1 else []
        heading += [t for t in _terms(head) if " " in t]
        art = sorted(w for w in TERMS_OF_ART if has(w))
        return list(dict.fromkeys([*ranked, *heading, *roles, *art]))

    def for_seed(self, seed: Seed) -> list[str]:
        terms: list[str] = []
        for u in seed.spec.source_units:
            if u in self.articles:
                terms += self.for_article(u, seed.provenance.prompts)
        persona = set(seed.spec.persona.casefold().split())
        return [t for t in dict.fromkeys(terms) if not set(t.split()) <= persona]


def contains_banned(text: str, banned: list[str]) -> list[str]:
    """The banned terms (or their simple plurals) found in a text, matched as whole words."""
    low = " " + " ".join(_TOKEN.findall(text.casefold())) + " "
    hits = []
    for term in banned:
        t = term.casefold()
        if any(f" {form} " in low for form in (t, t + "s", t + "es")):
            hits.append(term)
    return hits


def sources_text(
    seed: Seed, articles: dict[str, Article], passages: dict[str, DecisionPassage]
) -> str:
    """D6: `[cite_id] text` for each unit Stage A reads (`provenance.stage_a_units`)."""
    blocks = []
    for uid in seed.provenance.stage_a_units:
        if uid in articles:
            blocks.append(f"[{uid}] {articles[uid].text}")
        else:
            p = passages[uid]
            blocks.append(f"[{p.cite_id}] (decision passage, {p.segment}) {p.text}")
    return "\n\n".join(blocks)


def build_prompt(seed: Seed, sources: str, banned: list[str]) -> tuple[str, str]:
    sp = seed.spec
    prompt, prompt_oos = PROMPTS[seed.provenance.prompts]
    if seed.out_of_scope:
        return prompt_oos, fill(
            load_prompt(prompt_oos),
            persona=sp.persona,
            question_type=sp.question_type,
            topic=sp.topic or "",
        )
    return prompt, fill(
        load_prompt(prompt),
        persona=sp.persona,
        question_type=sp.question_type,
        level=sp.level,
        sources=sources,
        banned_terms="; ".join(banned) or "(none)",
    )


def _brief_problem(data: dict, banned: list[str], sources: str) -> str | None:
    """Prompt set v2: the brief is there, and it and the situation carry no source wording."""
    ask, facts = data.get("ask"), data.get("key_facts")
    if not isinstance(ask, str) or not ask.strip():
        return "no ask"
    lo, hi = KEY_FACTS
    if (
        not isinstance(facts, list)
        or not lo <= len(facts) <= hi
        or not all(isinstance(f, str) and f.strip() for f in facts)
    ):
        return f"key_facts must be a list of {lo}-{hi} facts"
    for name, text in [("the ask", ask)] + [(f"key fact {i}", f) for i, f in enumerate(facts, 1)]:
        if _ARTICLE_REF.search(text):
            return f"{name} names an article, the Code or a source ID"
        if hits := contains_banned(text, banned):
            return f"{name} uses banned terms: {', '.join(hits)}"
    src = words(sources)
    fields = [("the situation", data["situation"]), ("the ask", ask)]
    fields += [(f"key fact {i}", f) for i, f in enumerate(facts, 1)]
    for name, text in fields:
        if shares_run(words(text), src, SOURCE_RUN):
            return f"{name} repeats {SOURCE_RUN} or more words of a source"
    return None


def reply_problem(seed: Seed, data, banned: list[str], sources: str = "") -> str | None:
    """Why a Stage A reply can't be used (None if it can)."""
    if not isinstance(data, dict):
        return "not a JSON object"
    situation, issue = data.get("situation"), data.get("legal_issue")
    if not isinstance(situation, str) or not situation.strip():
        return "no situation"
    if not isinstance(issue, str) or not issue.strip():
        return "no legal_issue"
    if _ARTICLE_REF.search(situation):
        return "the situation names an article, the Code or a source ID"
    if hits := contains_banned(situation, banned):
        return f"the situation uses banned terms: {', '.join(hits)}"
    if seed.provenance.prompts in BRIEF_SETS and (problem := _brief_problem(data, banned, sources)):
        return problem
    if seed.out_of_scope:
        return None
    points = data.get("answer_points")
    if not isinstance(points, list) or not 2 <= len(points) <= 4:
        return "answer_points must be a list of 2-4 points"
    allowed = {u for u in seed.spec.source_units}
    for p in points:
        if not isinstance(p, dict) or not isinstance(p.get("point"), str) or not p["point"]:
            return "an answer point has no text"
        if p.get("source") not in allowed:
            return f"an answer point cites {p.get('source')!r}, not one of the seed's sources"
    if (
        seed.provenance.prompts in BRIEF_SETS
        and seed.spec.level in ("L2", "L3")
        and len({p["source"] for p in points}) < 2
    ):
        return "the answer points cite only one source (L2 and L3 need both)"
    return None


def needs_stage_a(seed: Seed) -> bool:
    if seed.checks.status == "DROP":
        return False
    if seed.stage_a is None:
        return True
    return (
        seed.checks.status == "REGENERATE"
        and seed.checks.answerable is False
        and not (current_try(seed) == seed.provenance.try_ and stage_done(seed, "stage_a"))
    )


def run_seed(
    seed: Seed,
    backend,
    log: CallLog,
    banned_terms: BannedTerms,
    articles: dict[str, Article],
    passages: dict[str, DecisionPassage],
) -> str | None:
    """Stage A for one seed; returns a problem, or None when the seed got its output."""
    regenerating = seed.stage_a is not None
    seed.provenance.try_ = current_try(seed)
    banned = [] if seed.out_of_scope else banned_terms.for_seed(seed)
    sources = sources_text(seed, articles, passages)
    name, prompt = build_prompt(seed, sources, banned)
    data, problem = json_call(
        log,
        backend,
        seed,
        "stage_a",
        name,
        prompt,
        lambda d: reply_problem(seed, d, banned, sources),
    )
    if data is None:
        return problem
    if seed.out_of_scope:
        points = [AnswerPoint(point=OOS_POINT, source=None)]
    else:
        points = [
            AnswerPoint(point=p["point"].strip(), source=p["source"]) for p in data["answer_points"]
        ]
    seed.stage_a = StageA(
        situation=data["situation"].strip(),
        legal_issue=data["legal_issue"].strip(),
        answer_points=points,
        banned_terms=banned,
    )
    if seed.provenance.prompts in BRIEF_SETS:
        seed.stage_a.ask = data["ask"].strip()
        seed.stage_a.key_facts = [f.strip() for f in data["key_facts"]]
    note(
        seed,
        "P2.2",
        f"stage A try {seed.provenance.try_} by {backend.model}"
        + (" (regenerated)" if regenerating else ""),
    )
    return None


def load_sources(seeds: list[Seed], data=None):
    """(articles, passages by unit_id, banned terms) from the seeds' corpus version (D8).

    Refuses if a unit a seed names is not in that version's files."""
    from pathlib import Path

    from lexroute import io
    from lexroute.questions import DATA
    from lexroute.questions.plan import articles_of
    from lexroute.questions.writers import corpus_version_of
    from lexroute.schemas import StatuteUnit

    data = Path(data) if data else DATA
    v = corpus_version_of(seeds)
    st_path, pa_path = data / f"statutes_{v}.jsonl", data / f"decisions_{v}.jsonl"
    for p in (st_path, pa_path):
        if not p.exists():
            raise FileNotFoundError(f"{p} not found; the seeds were planned on corpus {v}")
    articles = articles_of(io.read_jsonl(st_path, StatuteUnit))
    passages = {p.unit_id: p for p in io.read_jsonl(pa_path, DecisionPassage)}
    missing = sorted(
        {
            u
            for s in seeds
            for u in s.provenance.stage_a_units
            if u not in articles and u not in passages
        }
    )
    if missing:
        raise ValueError(
            f"corpus {v} does not have {', '.join(missing[:5])}"
            + (" …" if len(missing) > 5 else "")
            + "; the files don't match the plan"
        )
    return articles, passages, BannedTerms(articles)
