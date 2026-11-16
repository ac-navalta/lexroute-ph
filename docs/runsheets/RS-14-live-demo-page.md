# RS-14: The live demo as a web page on Colab (rehearse it, then run it for the panel)

| | |
| --- | --- |
| **Step** | None: the proof-of-concept demo (Build specs, *Commands by runbook step*, `demo`, `--web`) |
| **Produces** | Nothing. The page writes no run log, no registry row and no data file. Its screen output goes to `demo_web.log` in the Drive folder |
| **Who** | Anyone with Colab Pro and a Hugging Face account. Whoever presents should do step 4 themselves at least once |
| **Time** | First rehearsal about 40 min: install 3–5 min, the stub check 5 min, model download and load 6–10 min, then about 10–40 s per question. On the day: start 20–30 min before you present |
| **Cost** | Colab compute units only; no paid API |
| **Written for** | Tag `m0-demo3` (see *Before you start*). Updated 2026-11-14 for the chat layout: the cells and commands are the same as at `m0-demo2` (rehearsed, ac-navalta/lexroute-ph#55); only the page looks different |
| **You need** | The v0c corpus and both indexes on Drive (as for RS-11); a Hugging Face read token in Colab's Secrets. **A G4 runs only Gemma**; SEA-LION and Qwen need an A100 (RS-12) |

## What this run does

The same demo as RS-13, as a web page. Cell 6 starts `lexroute demo --web` in the background; it loads the model once. Cell 7 waits until the model is ready, then gives a link that opens the page in a new browser tab, through Colab's own link (your Google login; no public address). The page is a chat. Type a question in the box at the bottom and press Enter, or, on an empty chat, click one of the six example buttons. Your question appears on the right; the reply on the left shows:

- **the route**: a coloured badge (`R1`, `R2` or `R3`), its name, and why, in a plain sentence (for example "because the question is mostly Tagalog (ratio 0.00)");
- **the answer**, with each citation underlined green if it was among the sources given to the model, and red with a wavy line if not, then one line counting the citations and the time;
- **How it answered**, closed until you click it: the steps (the language it read, the route and the router's exact reason, how it searched, what it gave the model), the top 5 sources the search found, and the numbers.

**New chat** clears the page. Each question is answered on its own: the system keeps no memory of earlier questions, and the line under the box says so.

The router is three rules (Build specs, *Rule router*): a complex question (2 or more connectives, or 30 or more words) goes to **R3**; otherwise a Filipino question with a code-switch ratio of 0.30 or less goes to **R2**; everything else goes to **R1**.

RS-13 (the text demo) stays as the backup: notebook cell 8.

## Before you start

### The tag

The page's PR is merged; Claude names the merge commit when it asks for the tag. On your laptop:

```powershell
git fetch origin
```

```powershell
git tag m0-demo3 <merge commit>
```

```powershell
git push origin m0-demo3
```

### Drive and the notebook

Drive as for RS-13: `data/statutes_v0c.jsonl`, `data/decisions_v0c.jsonl`, `data/graph_v0c.json`, `index/bm25_v0c/`, `index/dense_v0c/`, and `configs/` (no config changed since RS-12).

Colab → **File → Open notebook → GitHub**, repository `ac-navalta/lexroute-ph`, branch `main`, file `notebooks/colab_demo.ipynb`. **Runtime → Change runtime type → G4** (or A100).

## Steps

### 1. Install

Run cells 1 to 5. **Expect** from cell 4 the GPU name, then

```
lexroute 0.1.0 at m0-demo3 <commit>
```

*Right if* it says `m0-demo3`.

### 2. Rehearse with no model (5 minutes)

In cell 2 set `BACKEND = "stub"`. Run cell 2, then cells 6 and 7.

**Expect** cell 7 to print, within about a minute:

```
{"ready": true, "conditions": ["C5"], "model": "gemma-4-31b", "corpus": "v0c"}
```

and a link, **Open the LexRoute-PH demo**. Click it. A new tab opens with the chat; the top bar says *Running C5 with gemma-4-31b on corpus v0c*, and the middle shows *Ask about Philippine civil law* with six example buttons.

Click **Eviction, in English**. **Expect** the reply to start with

```
R1  Single-step hybrid search  because the question is in English
```

then an answer that starts `FAKE STUB answer` (the stub, not a model) and ends `This is legal information, not legal advice.` Click **How it answered**: the steps start exactly like this:

```
1. Read as English
   code-switch ratio 1.00, 9 words and 1 connective (before)
2. R1: Single-step hybrid search
   Why: English
3. Searched with the question as written
4. Gave the model … articles and … decision passages
```

Then stop the stub page: add a cell with `!pkill -f "lexroute demo"` and run it (it prints nothing).

### 3. Load the real model

In cell 2 set `BACKEND = "vllm"`. Run cell 2, then cells 6 and 7. Note the time.

**Expect** cell 7 to wait while the model downloads and loads (5–15 min the first time in a runtime; it checks every 10 s), then print the same `{"ready": true, …}` line and the link. Write down how long it took. If cell 7 prints the end of `demo_web.log` instead, the page did not start: copy that text into a report.

### 4. The rehearsal questions

Open the page and ask the six example questions, one at a time: click a button on the empty chat, or click **New chat** to bring the buttons back. For each, click **How it answered**: its steps 1 and 2 must read **exactly** as shown. The router reads only the question's words, so they don't depend on the model or the corpus.

| Button | Step 1, second line | Step 2 | What to look for |
| --- | --- | --- | --- |
| Eviction, in English | code-switch ratio 1.00, 9 words and 1 connective (before) | R1: Single-step hybrid search, Why: English | An English answer with green citations |
| Eviction, in Tagalog | code-switch ratio 0.00, 15 words and 1 connective (kahit) | R2: Cross-lingual bridge, Why: mostly Tagalog: ratio 0.00 | *Searched with text the model wrote*, a rewrite in English legal words; the answer in Filipino, ending `Ito ay impormasyong legal, hindi legal na payo.` |
| Late rent, in Taglish | code-switch ratio 0.44, 18 words and 1 connective (kung) | R1: Single-step hybrid search, Why: heavy code-switching: ratio 0.44 | *Searched with the question as written*: heavy Taglish skips the bridge |
| Inheritance, in English | code-switch ratio 1.00, 21 words and 2 connectives (and, if) | R3: Multi-step search, Why: complex: 2 connectives, 21 words | Two or three sub-queries under *Searched with text the model wrote* |
| Inheritance, in Tagalog | code-switch ratio 0.00, 26 words and 2 connectives (at, kung) | R3: Multi-step search, Why: complex: 2 connectives, 26 words | English sub-queries for a Filipino question; the answer in Filipino |
| Outside the law covered | code-switch ratio 1.00, 8 words and 0 connectives | R1: Single-step hybrid search, Why: English | An answer that starts `INSUFFICIENT:` and cites nothing |

Then type 3 or 4 questions of your own, the kind the panel might ask. Earlier questions and replies stay above in the chat; scroll up to see them.

### 5. Optional: plain RAG beside the router

To show what routing changes, stop the page (`!pkill -f "lexroute demo"`), set `CONDITIONS = ["c1", "c5"]` in cell 2, and run cells 2, 6 and 7 again. The model loads again (a few minutes). Each question is then answered twice, side by side: C1 (conventional RAG, dense search only, no router) and C5. It doubles the time per question.

## Checks

For every answer in step 4:

1. **Routes:** steps 1 and 2 under *How it answered* match the table exactly.
2. **Citations:** the line under the answer says `N sources cited, all given to the model.` A red `Cited without being given: …` means the model cited a source it wasn't given: write down the question.
3. **Language:** English questions get English answers; Filipino questions get Filipino answers. The last line is always the disclaimer in the question's language (the generator writes it, since `m0-m0.1b`).
4. **Out of scope:** the last question starts `INSUFFICIENT:`.
5. **Times:** each answer says *Answered in … s*, under about a minute.

## If something doesn't match

Stop and file a Run report if:

- step 1 doesn't show `m0-demo3`;
- cell 7 prints the end of `demo_web.log` instead of `{"ready": true, …}`;
- the link opens a page that says *Not connected* (the background command stopped: check `demo_web.log`);
- steps 1 or 2 under *How it answered* differ from the table;
- a condition shows *This condition could not answer: …* (the page carries on; copy the message);
- a citation is red, an English question gets a Filipino answer, or the last question is answered instead of `INSUFFICIENT:`.

These are findings about the model or the code, not your mistakes. The demo can still be shown while they are fixed: use the questions that behave.

## On the day

- Run cells 1 to 7 20–30 minutes before you present, so the link is ready when you begin. Open the page in its own tab and keep the Colab tab open behind it.
- Don't run cell 6 again between questions: that starts a second copy. The page keeps the model loaded; just ask the next question.
- If the page can't open at all, run cell 8 (the text demo, RS-13) after `!pkill -f "lexroute demo"`.
- Keep this rehearsal's screenshots or the notebook output: if no GPU is free on the day, they show the panel what the system does.

## Report

**Issues → New issue → Run report.**

- The commit from step 1, the GPU, and the time to `ready` in step 3.
- A screenshot of the page for each of the six example questions.
- The five checks, and any question of your own whose answer looked wrong, and why.
