# RS-05: Generate the M0-scale questions (Stage A and B) on your laptop

| | |
| --- | --- |
| **Steps** | P2.2 (Stage A: provision to situation) and P2.3 (Stage B: situation to questions), at M0 scale |
| **Produces** | The `stage_a` and `questions` fields in `data/questions_v0.jsonl`; every prompt and reply in `data/qgen_calls_v0.jsonl` (neither committed; copied to Drive at the end) |
| **Who** | Cedric. The calls cost money, so only one person runs them |
| **Time** | About 1–1.5 hours: 55 Stage A calls and 110 Stage B calls, each a few seconds to a minute (the writers think first) |
| **Cost** | About ₱190–370 for the whole M0 scale, checks included (ETHICS.md). Step 4 checks it on 2 seeds before you spend the rest |
| **Written for** | `main` with Session 4 merged (the writers' model IDs filled in on 2026-11-06) |
| **You need** | RS-04 done; the ETHICS.md *Hosted model providers* rows filled in; API keys from Z.ai and MiniMax |

## What this run does

Each seed goes to its own writer (GLM 5.2 or MiniMax M3) twice:

- **Stage A** reads the seed's legal source(s) and writes a lay situation, the legal issue, and 2–4 answer points. It is told the article's *banned terms* (its most distinctive legal words) and must not use them.
- **Stage B** sees only the situation, the persona, the question type and the target band, never the law. It writes the English question, then, in a separate call, the Filipino one.

That way the questions can't copy the law's wording. A test in the code proves no provision text reaches a Stage B prompt (CLAUDE.md rule 7).

## Steps

Open PowerShell in your folder (`cd "C:\Users\My PC\Thesis\lexroute-ph"`), then `git checkout main`, `git pull`, `uv sync`.

### 1. Check the writers' model IDs (once, before anything else)

The model IDs and endpoints in `configs/models.yaml` were copied from the providers' own pages on 2026-11-06 (the URLs are at the top of the writers' block):

| Writer | `api_model` | `base_url` | Thinking switch (`request_extra`) |
| --- | --- | --- | --- |
| `glm-5.2` | `glm-5.2` | `https://api.z.ai/api/paas/v4` | `thinking: {type: enabled}` |
| `minimax-m3` | `MiniMax-M3` | `https://api.minimax.io/v1` | `thinking: {type: adaptive}`, `reasoning_split: true` |

Before the first call, open the four documentation URLs listed in `configs/models.yaml` and check that the IDs and URLs still read the same. Providers rename models. If one differs, stop and report it: the file changes on a branch and through a PR, never on your laptop only.

Also confirm the ETHICS.md *Hosted model providers* rows are complete. MiniMax's terms must be read by a person in a browser, because they couldn't be read automatically.

Note the commit you are on: `git rev-parse --short HEAD`.

### 2. Put the keys in `.env`

```powershell
Copy-Item .env.example .env
```

```powershell
notepad .env
```

Fill in `ZAI_API_KEY=` and `MINIMAX_API_KEY=`, then save. Then:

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

Both seeds can belong to the same writer, as here. If `thinking` shows 0, the provider didn't report its thinking tokens separately. Neither provider's documentation lists that field, so expect 0. The thinking is then already inside `out`, which is still the billed output: use `out + thinking` either way.

**Work out the cost of those calls:**

₱ = (tokens in × price in + (out + thinking) × price out) ÷ 1,000,000 × 58

Use the prices on the provider's page today. On 2026-11-06 they were GLM 5.2 US$1.40 in / $4.40 out per million tokens, and MiniMax M3 $0.30 / $1.20. With the example above:

(1,612 × 1.40 + 2,444 × 4.40) ÷ 1,000,000 × 58 = ₱0.75 for 2 calls, about ₱0.38 per Stage A call.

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
