# RS-05: Generate the M0-scale questions (Stage A and B) on your laptop

> **From 2026-11-10, [RS-05b](RS-05b-questions-v0b-one-writer.md) continues this run.** GLM 5.2's 28 seeds were generated with this sheet (version `v0`). MiniMax M3 could not be paid for (OpenRouter declined every card), so its 27 seeds are written again by GLM 5.2 in a new version, `v0b`. Don't run this sheet's MiniMax steps.

| | |
| --- | --- |
| **Steps** | P2.2 (Stage A: provision to situation) and P2.3 (Stage B: situation to questions), at M0 scale |
| **Produces** | The `stage_a` and `questions` fields in `data/questions_v0.jsonl`; every prompt and reply in `data/qgen_calls_v0.jsonl` (neither committed; copied to Drive at the end) |
| **Who** | Cedric. The calls cost money, so only one person runs them |
| **Time** | About 1–1.5 hours: 55 Stage A calls and 110 Stage B calls, each a few seconds to a minute (the writers think first) |
| **Cost** | About ₱210–400 for the whole M0 scale, checks included (ETHICS.md). Step 4 checks it on 2 seeds before you spend the rest |
| **Written for** | `main` with Session 4 merged (the writers' model IDs filled in on 2026-11-06); `--writer` needs the 2026-11-07 PR that adds it (`git pull` after it merges) |
| **You need** | RS-04 done; the ETHICS.md *Hosted model providers* rows confirmed; a Z.ai API key with credit (check its minimum top-up on Z.ai's billing page); an OpenRouter account with $5 of credit (step 1), or, to do GLM's seeds first, only the Z.ai key (*One writer at a time*, below) |

## What this run does

Each seed goes to its own writer (GLM 5.2 or MiniMax M3) twice:

- **Stage A** reads the seed's legal source(s) and writes a lay situation, the legal issue, and 2–4 answer points. It is told the article's *banned terms* (its most distinctive legal words) and must not use them.
- **Stage B** sees only the situation, the persona, the question type and the target band, never the law. It writes the English question, then, in a separate call, the Filipino one.

That way the questions can't copy the law's wording. A test in the code proves no provision text reaches a Stage B prompt (CLAUDE.md rule 7).

## Steps

Open PowerShell in your folder (`cd "C:\Users\My PC\Thesis\lexroute-ph"`), then `git checkout main`, `git pull`, `uv sync`.

**While it runs,** the screen is never silent. In PowerShell or VS Code you see a green ✓ for each seed saved, a red ✗ with the reason for each that failed, and a moving bottom line with the seed being written, the count, the time so far and the time left. Something like (your seeds, times and estimate will differ; a real call takes 10–60 seconds, because the writer thinks first):

```
 ✓ S0003 (glm-5.2)  21 s  saved
 ✗ S0007 (glm-5.2)  58 s  the situation uses banned terms: lessee
 ⠋ S0014 (glm-5.2)  working… ━━━━━━╺━━━━━━━━━━━━━━━━━━━━━  6/26  23% • 0:03:12 • about 11 min left
```

The bottom line disappears when the run ends, and the summary follows. A failed seed doesn't stop the run. If the bar looks broken in your terminal, type `$env:LEXROUTE_PLAIN = "1"` once in that window, and every seed prints two plain lines instead (`[6/26] S0012 (glm-5.2) working ...`, then `... done in 26 s; saved; about 11 min left`). The *Expect* blocks below show only the summary lines.

### 1. Check the writers' model IDs (once, before anything else)

The model IDs and endpoints in `configs/models.yaml` were copied from the providers' own pages on 2026-11-06 (the URLs are at the top of the writers' block):

| Writer | `api_model` | `base_url` | Thinking switch (`request_extra`) |
| --- | --- | --- | --- |
| `glm-5.2` | `glm-5.2` | `https://api.z.ai/api/paas/v4` | `thinking: {type: enabled}` |
| `minimax-m3` | `minimax/minimax-m3` (through OpenRouter, pinned to MiniMax) | `https://openrouter.ai/api/v1` | `reasoning: {effort: max}`; `provider: {order: [minimax], allow_fallbacks: false, require_parameters: true}` |

Before the first call, open the four documentation URLs listed in `configs/models.yaml` and check that the IDs and URLs still read the same. Providers rename models. If one differs, stop and report it: the file changes on a branch and through a PR, never on your laptop only.

Also confirm the ETHICS.md *Hosted model providers* rows are complete, the new OpenRouter row included.

**MiniMax goes through OpenRouter** (decided 2026-11-07): MiniMax's own API needs a US$25 top-up, OpenRouter's minimum is $5. It's the same model, served by MiniMax itself, at the same price. Set it up once:

1. Create an account at openrouter.ai and buy **$5** of credit. The checkout adds OpenRouter's card fee and 12% Philippine VAT: on 2026-11-08 a $5 top-up came to **US$6.50** ($5.00 + $0.80 fee + $0.70 VAT), or ₱426.49 if you pick pesos. Credits may expire after 365 days.
2. **Settings → Privacy:** switch on routing to providers that **may train on your data** for **paid** models. MiniMax's terms let it use inputs to improve its services (accepted 2026-11-07, ETHICS.md), so OpenRouter refuses to route to it otherwise. Leave prompt logging **off**.
3. Open `https://openrouter.ai/minimax/minimax-m3`, find the **MiniMax** provider, and copy its slug with the copy button. If it is anything other than `minimax`, stop and send it to Claude: `configs/models.yaml` pins `minimax`.
4. **Keys → Create key.** Name it `lexroute-ph`, and set a credit limit of **$5** on the key, so a mistake can't spend more.

Note the commit you are on: `git rev-parse --short HEAD`.

### 2. Put the keys in `.env`

```powershell
Copy-Item .env.example .env
```

```powershell
notepad .env
```

Fill in `ZAI_API_KEY=` and `OPENROUTER_API_KEY=`, then save. Then:

```powershell
git status --short
```

**Expect:** `.env` does **not** appear. git ignores it, and it must never be committed.

### 3. Dry run

```powershell
uv run lexroute questions stage-a --version v0 --dry-run
```

**Expect:**

```
Stage A: 55 of 55 seeds to do (glm-5.2 28, minimax-m3 27); this run: 55; backend api
would update data\questions_v0.jsonl and append to data\qgen_calls_v0.jsonl
```

### One writer at a time (if MiniMax isn't paid yet)

Add `--writer glm-5.2` to **every** `stage-a` and `stage-b` command in steps 3–6 (decided 2026-11-07). Only GLM's 28 seeds are done, and only the Z.ai key is needed, so you can skip the OpenRouter part of step 1 and leave `OPENROUTER_API_KEY` empty. For example:

```powershell
uv run lexroute questions stage-a --version v0 --writer glm-5.2 --dry-run
```

**Expect:**

```
Stage A: 55 of 55 seeds to do (glm-5.2 28, minimax-m3 27); this run: 28 (--writer glm-5.2); backend api
would update data\questions_v0.jsonl and append to data\qgen_calls_v0.jsonl
not run: minimax-m3 27 (another --writer)
```

Every run then ends with that `not run:` line, and the tokens lines show only `glm-5.2`. A `minimax-m3` tokens line means something is wrong: stop and report. Stage B prints no `not run:` line, because MiniMax's seeds have no Stage A yet. When MiniMax is set up, do steps 1 and 4–6 again with `--writer minimax-m3` (or with no `--writer`: only MiniMax's 27 are left). RS-06 (the checks) waits until both writers are done, because each writer's seeds are checked by the other.

### 4. The first 2 seeds, and the cost check

> **Predict first (Q1):** the reply's thinking tokens are billed as output. If a writer thinks for 2,000 tokens to write a 300-token reply, what share of that call's output cost is thinking?

```powershell
uv run lexroute questions stage-a --version v0 --limit 2
```

**Expect** (your token numbers will differ):

```
Stage A: 55 of 55 seeds to do (glm-5.2 28, minimax-m3 27); this run: 2; backend api
Stage A: 2 done, 0 failed, 53 left; saved data\questions_v0.jsonl
calls and tokens this run:
  glm-5.2: 2 calls; tokens in 1,612, out 410, thinking 2,034
```

Both seeds can belong to the same writer, as here. Both writers report their thinking tokens: GLM's first two calls on 2026-11-07 showed 2,381, although Z.ai's documentation doesn't list the field. If `thinking` ever shows 0, the provider didn't report it separately, and the thinking is then already inside `out`. Either way `out + thinking` is the billed output.

**Work out the cost of those calls:**

₱ = (tokens in × price in + (out + thinking) × price out) ÷ 1,000,000 × 63

Use the prices on the provider's page today. On 2026-11-06 they were GLM 5.2 US$1.40 in / $4.40 out per million tokens, and MiniMax M3 $0.30 / $1.20 (the same through OpenRouter's MiniMax provider; OpenRouter's fee and the VAT are charged when you buy credit, not per call). In the tokens lines, MiniMax's calls show the provider OpenRouter reported in the call log (`openrouter.ai/MiniMax`); a reply from any other provider stops the run. With the example above:

(1,612 × 1.40 + 2,444 × 4.40) ÷ 1,000,000 × 63 = ₱0.82 for 2 calls, about ₱0.41 per Stage A call.

The whole M0 scale makes about 55 Stage A, 110 Stage B and 230 check calls. Stage B calls are shorter.

- **Continue** if one Stage A call costs under about ₱1.
- **Stop and report** if it is far above that. Something is off: thinking may be running away, or a price is wrong.

Now open `data\questions_v0.jsonl` (Alt+Z wraps lines) and read the two seeds' `stage_a`. *Right if:*

- the situation is plain, first-person facts with no article numbers or legal terms;
- the 2–4 answer points each name one of the seed's `source_units`.

### 5. The rest of Stage A

```powershell
uv run lexroute questions stage-a --version v0
```

**Expect:** `Stage A: 53 of 55 seeds to do …` then `Stage A: 53 done, 0 failed, 0 left; …` and one tokens line per writer.

- **If a seed fails,** you'll see `S00NN: no usable reply after 3 tries (<why>)` and the command exits with an error. The other seeds are saved. Run the same command again: it does only what is missing. If the same seed fails again, report it with the reason.
- **If it stops** with `stopped: … HTTP 401 …` (a bad key) or `gave up after retries` (the provider is down), the finished seeds are saved. Fix the key, or wait, then rerun.

### 6. Stage B: 2 seeds, then the rest

```powershell
uv run lexroute questions stage-b --version v0 --limit 2
```

```powershell
uv run lexroute questions stage-b --version v0
```

**Expect:** `Stage B: 2 done, 0 failed, 53 left`, then `Stage B: 53 done, 0 failed, 0 left`, each with its tokens lines. Stage B makes 2 calls per seed.

## Checks

Open `data\questions_v0.jsonl` and read 5 seeds, at least one per writer and one out-of-scope. For each:

1. **The situation** contains no article number, no "Civil Code" and none of the seed's `banned_terms`. Stage A already refuses those, so seeing one is a bug.
2. **The English question** (`questions.EN.text`) uses only facts in the situation, sounds like a layperson, and is under about 40 words.
3. **The Filipino question** (`questions.FIL.text`) reads like a person typed it, not like a translation of the English. It is roughly in its target band (`spec.fil_band_target`: low is almost all Tagalog, high is heavy Taglish).
4. **The persona** in the question fits the seed's persona.
5. **An out-of-scope seed** has a situation about its topic (passport, licence, …) and one answer point saying it falls outside the civil-law sources.

These are first impressions. The automatic checks (RS-06) and the blind ratings (RG-03) do the real judging.

## If something doesn't match

Stop and file a Run report if:

- the cost in step 4 is far above the estimate;
- a seed fails twice in a row;
- a situation quotes the law, or an answer point names a source the seed doesn't have.

## Report

**Issues → New issue → Run report.**

- The commit from step 1.
- The screen output of steps 4–6, including every tokens line, and your cost calculation.
- The five checks.

Then copy `data\questions_v0.jsonl` and `data\qgen_calls_v0.jsonl` to the Drive folder `lexroute-ph/data/`. Note the SHA-256 of `questions_v0.jsonl` (`(Get-FileHash data\questions_v0.jsonl).Hash`): RS-06 starts from exactly that file.

## Answers

<details><summary>Q1</summary>

2,000 ÷ (2,000 + 300) ≈ 87%. Most of a thinking model's output bill is the thinking. That's why the cost check counts `out + thinking` at the output price, and why thinking was decided once for both writers (Build specs, `configs/models.yaml`).
</details>
