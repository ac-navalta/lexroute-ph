# RS-13: The live demo on Colab (rehearse it, then run it for the panel)

> **The demo is now a web page: [RS-14](RS-14-live-demo-page.md) (2026-11-14).** This text demo stays as the backup, cell 8 of the same notebook.

| | |
| --- | --- |
| **Step** | None: the proof-of-concept demo (Build specs, *Commands by runbook step*, `demo`) |
| **Produces** | Nothing. The demo writes no run log, no registry row and no data file. Keep the notebook's printed output as the rehearsal record |
| **Who** | Anyone with Colab Pro and a Hugging Face account. Whoever presents should do step 5 themselves at least once |
| **Time** | First rehearsal about 45 min: install 3–5 min, model download 5–10 min, model load 3–8 min, then about 10–40 s per question (RS-12 measured about 12 s per answer on an A100; R2 and R3 add one helper call each). On the day: start 20–30 min before you present, so the model is loaded when you start |
| **Cost** | Colab compute units only; no paid API |
| **Written for** | Tag `m0-demo1` (see *Before you start*) |
| **You need** | The v0c corpus and both indexes on Drive (as for RS-11); a Hugging Face read token in Colab's Secrets; a G4 runtime, or an A100 80 GB |

## What this run does

It loads one answering model once, then answers each question you type, showing every stage on screen: the question's language and complexity, the route the router picks and the reason, any search text a model generated, the top five units the search found, the context, the answer, whether each citation was in the context, and the cost. It runs the same code as the M0 runs (`Pipeline.answer`), with condition C5, the rule router: the adaptive system as built so far. The learned router (C7) comes at P5, after the full-scale question set exists.

The router is three rules, applied before any search (Build specs, *Rule router*):

1. **Complex** (2 or more connectives, or 30 or more words) → **R3**, multi-step.
2. Otherwise, **Filipino with a code-switch ratio of 0.30 or less** (mostly Tagalog) → **R2**, the English bridge.
3. Otherwise (English, or heavy Taglish) → **R1**, one hybrid search.

## Before you start

### The tag

The demo's PR is merged; Claude names the merge commit when it asks for the tag. On your laptop:

```powershell
git fetch origin
```

```powershell
git tag m0-demo1 <merge commit>
```

```powershell
git push origin m0-demo1
```

### Drive

The folder `lexroute-ph/` on Drive must hold, at the same paths as the repository (all already there from RS-11 and RS-12):

- `data/statutes_v0c.jsonl`, `data/decisions_v0c.jsonl`, `data/graph_v0c.json`
- `index/bm25_v0c/` and `index/dense_v0c/`
- `configs/`, copied fresh from the repository at the tag

No questions file is needed, and `runs/` is not touched.

### Open the notebook

Colab → **File → Open notebook → GitHub**, repository `ac-navalta/lexroute-ph`, branch `main`, file `notebooks/colab_demo.ipynb`. Then **Runtime → Change runtime type → G4** (or A100).

## Steps

### 1. Install

Run cells 1, 3, 4 and 5 (leave cell 2's settings as they are for now; run it too).

**Expect** from cell 4: the GPU name, then a line like

```
lexroute 0.1.0 at m0-demo1 <commit>
```

*Right if* it says `m0-demo1`. Anything else: stop and report.

### 2. Rehearse with no model (2 minutes)

In cell 2, set:

```python
BACKEND = "stub"
QUESTIONS = [
    "Can my landlord evict me before my lease ends?",
    "Pwede ba akong paalisin ng may-ari ng bahay kahit hindi pa tapos ang upa ko?",
]
```

Run cell 2, then cell 6.

**Expect** first:

```
Ready: C5 with gemma-4-31b on corpus v0c. Type a question, or an empty line to stop.
```

then one block per question. The first block starts like this (exactly):

```
== C5 · gemma-4-31b ==================================================
Question   Can my landlord evict me before my lease ends?
Language   English · code-switch ratio 1.00 · 9 words · 1 connective (before) · type permission (can my)
Router     R1 · English
Found      2 lists (bm25, dense); top 5 after fusion:
```

followed by five real articles or decision passages from v0c, a `Context` line, an answer that starts `FAKE STUB answer` (the stub, not a model), and a `Cost` line. The second block has `Router     R2 · mostly Tagalog: ratio 0.00` and a `Searched   rewrite: …` line. The demo ends with `Demo ended after 2 questions.`

*Right if* both blocks appear and the five Found units look like real Civil Code articles. This checks Drive, the indexes and the install, with no model.

### 3. Check that typing works (stub, 1 minute)

In cell 2, set `QUESTIONS = []` (keep `BACKEND = "stub"`). Run cell 2, then cell 6.

**Expect:** the `Ready:` line, then a `Question:` prompt with a text box under the cell. Type `Can my landlord evict me before my lease ends?` and press Enter. The same block as in step 2 appears, then a new `Question:` prompt. Press Enter on an empty box: `Demo ended after 1 question.`

**If no text box appears,** the demo can't take typed questions on this Colab. Stop and report it. Meanwhile, the fallback is `QUESTIONS = [...]` with the questions written in cell 2 (step 2's way).

### 4. Load the real model

In cell 2, set `BACKEND = "vllm"` and `QUESTIONS = []`. Run cell 2, then cell 6. Note the time.

**Expect** many lines from vLLM while the model downloads and loads (5–15 min the first time in a runtime), then the `Ready:` line and a `Question:` prompt. Write down how long it took to reach `Ready:`.

### 5. The rehearsal questions

Type these one at a time. For each, the `Language` and `Router` lines must be **exactly** as shown: the router reads only the question's words, so they don't depend on the model or the corpus.

| # | Type this | Language line | Router line | What to look for in the answer |
| --- | --- | --- | --- | --- |
| 1 | `Can my landlord evict me before my lease ends?` | `English · code-switch ratio 1.00 · 9 words · 1 connective (before) · type permission (can my)` | `R1 · English` | An answer **in English**, with citations |
| 2 | `Pwede ba akong paalisin ng may-ari ng bahay kahit hindi pa tapos ang upa ko?` | `Filipino · code-switch ratio 0.00 · 15 words · 1 connective (kahit) · type permission (pwede)` | `R2 · mostly Tagalog: ratio 0.00` | A `Searched   rewrite: …` line in English legal words; an answer in Filipino ending `Ito ay impormasyong legal, hindi legal na payo.` |
| 3 | `Pwede ba i-terminate ng landlord yung lease contract ko kung late lang ako ng one month sa rent?` | `Filipino · code-switch ratio 0.44 · 18 words · 1 connective (kung) · type permission (pwede)` | `R1 · heavy code-switching: ratio 0.44` | No `Searched` line: heavy Taglish skips the bridge (its English legal words already match). Answer in Filipino |
| 4 | `My father died without a will. Who inherits his house, and can my siblings sell it if I do not agree?` | `English · code-switch ratio 1.00 · 21 words · 2 connectives (and, if) · type permission (can my)` | `R3 · complex: 2 connectives, 21 words` | `Searched   sub1: …`, `sub2: …` (up to 3), one per need; `links` among the Found lists |
| 5 | `Namatay ang tatay ko nang walang testamento. Sino ang magmamana ng bahay niya, at pwede bang ibenta ito ng mga kapatid ko kung hindi ako pumayag?` | `Filipino · code-switch ratio 0.00 · 26 words · 2 connectives (at, kung) · type permission (pwede)` | `R3 · complex: 2 connectives, 26 words` | English sub-queries for a Filipino question; answer in Filipino |
| 6 | `How do I renew my driver's license?` | `English · code-switch ratio 1.00 · 8 words · 0 connectives · type procedure (how do)` | `R1 · English` | Outside the corpus: the answer should start `INSUFFICIENT:` |

Then try 3 or 4 questions of your own, the kind the panel might ask. Write down any whose answer looks wrong.

To end, press Enter on an empty box.

## Checks

For every answer in step 5:

1. **Routes:** the Language and Router lines match the table exactly.
2. **Citations:** the `Citations` line says `in context` for every ID. *Right if* no `NOT in context` appears. One that does means the model cited something it wasn't given: write down the question.
3. **Language:** English questions get English answers; Filipino questions get Filipino answers ending with the Filipino disclaimer line.
4. **Out of scope:** question 6 starts `INSUFFICIENT:` and cites nothing.
5. **Times:** the `Cost` line's total is under about a minute for each question.

## If something doesn't match

Stop and file a Run report if:

- step 1 doesn't show `m0-demo1`;
- step 2 stops with `lexroute demo: …` (usually a missing file on Drive: the message names it);
- step 3 shows no text box;
- a Language or Router line differs from the table;
- a question prints `failed     …` (the demo carries on, but report the line);
- an answer has `NOT in context`, an English question gets a Filipino answer, or question 6 is answered instead of `INSUFFICIENT:`.

These are findings about the model or the code, not your mistakes. The demo can still be shown while they are fixed; pick questions that behave.

## On the day

- Start the runtime and run cells 1–6 20–30 minutes before you present, so `Ready:` is on screen when you begin.
- Don't run cell 6 again between questions: that reloads the model. Keep the one run going and type each question at its prompt.
- Keep this rehearsal's notebook output (File → Save a copy in Drive). If Colab has no GPU free on the day, it shows the panel what the system does.
- `CONDITIONS = ["c1", "c5"]` in cell 2 shows plain RAG (C1, dense search on the question only) above the router (C5) for every question, with one model load. It doubles the time per question.

## Report

**Issues → New issue → Run report.**

- The commit from step 1, the GPU, and the time to `Ready:` in step 4.
- The full output of step 5 (copy it from the cell), with the five checks.
- Any of your own questions whose answer looked wrong, and why.
