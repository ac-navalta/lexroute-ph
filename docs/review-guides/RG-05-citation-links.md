# RG-05: Check the citation links

| | |
| --- | --- |
| **Step** | P1.5 (Tag the decisions and build citation links): "30 random links checked by hand" |
| **Reviewed** | `data/graph_v0c.json` and `data/decisions_v0c.jsonl` (later: v1), against the decisions on LawPhil |
| **Who** | The data lead, or any member |
| **Time** | About 2 hours: 30 links at 1–2 minutes, 10 decisions at 5–8 minutes |
| **You need** | The data from Drive, VS Code, a browser |

## Why this check matters

A link says "this decision cites this Civil Code article". The links decide two things in
the thesis: which article and decision pairs can become L3 questions, and which decisions
route R3 adds when it follows an article. A link that is wrong sends R3 to the wrong case. A
link that is missing hides a decision from both. The links are found by a text pattern, and
no one has yet measured how often it is right or how much it misses. The runbook asks for
this check; it was not recorded for v0c.

## What you look at

- **Precision (are the links right?):** 30 links drawn at random.
- **Recall (what was missed?):** 10 decisions, read for every Civil Code article they cite.

Draw both samples with the project seed, so anyone can draw the same ones:

```powershell
uv run python -c "import json, random; g = json.load(open('data/graph_v0c.json', encoding='utf-8')); links = sorted((a, d) for a, ds in g['article_to_decisions'].items() for d in ds); r = random.Random(2026); print(*r.sample(links, 30), sep='\n'); print('decisions:', *r.sample(sorted(g['decision_to_articles']), 10))"
```

**Expect** 30 lines like `('CC-1170', 'GR-262376')`, then one line of 10 G.R. numbers.

## The checks

### 1. Precision: 30 links

For each pair, open the decision (search `decisions_v0c.jsonl` for the G.R. number, or the
page on LawPhil) and find where it names the article.

| Mark | When |
| --- | --- |
| **right** | The decision cites that article of the Civil Code, in its text or a footnote |
| **wrong law** | The number is there, but it belongs to another law (the Family Code, the Labor Code, the old Spanish Code) |
| **wrong number** | The article number was misread (a range, a paragraph number, a typo) |
| **not found** | You cannot find the citation at all |

### 2. Recall: 10 decisions

Read each decision through, footnotes included, and list every Civil Code article it cites
in any form. Then compare your list with the decision's entry in
`graph_v0c.json` → `decision_to_articles`.

| Count | What |
| --- | --- |
| **found** | Articles on your list that are in the graph |
| **missed** | Articles on your list that are not in the graph; copy the sentence that cites each |

## Known issues (don't report these as new)

The pattern needs the Civil Code named next to the article number. It is known to miss:

- **"NCC"** in corpus versions built before 2026-11-15, such as v0c ("Art. 1191, NCC"). The
  code reads it now; v1 will have these links.
- **"of the same Code"**, **"thereof"**, and an article named in a later sentence than the
  Code ("The Civil Code is clear. Article 1403 provides…"). These are left out on purpose:
  the sentence before would have to be read, and a wrong guess would link another law's
  article.
- A paragraph number is dropped ("Article 2208 (11)" links to CC-2208).

Count each missed citation under its kind; the split decides whether a miss is worth a fix.

## Record

**Issues → New issue → Review report**, with:

- precision: right ÷ 30, and each link that was not right, with its mark;
- recall: found ÷ (found + missed) over the 10 decisions, and each missed citation with its
  sentence and its kind (NCC, same Code, thereof, later sentence, other);
- the two sample lists you drew.

The two numbers go into the corpus card's notes and the thesis: they say how far the L3
pool and R3's links can be trusted.
