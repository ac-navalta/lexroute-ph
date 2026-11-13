# RS-07: Set up the question sheet and push the M0-scale questions

| | |
| --- | --- |
| **Steps** | P2.4a (the blind rating tabs) and the sheet for P2.4–P2.6 |
| **Produces** | A Google Sheet with the `questions` tab and three blind `rate_` tabs; a key file on your laptop (never committed) |
| **Who** | Cedric (setup, once); then the three members rate with review guide RG-03 |
| **Time** | About 30 minutes the first time; a push takes seconds |
| **Written for** | `main` with Session 4 merged, or later |
| **You need** | RS-06 finished, so every seed is PASS or DROP, and its final `data\questions_v0b.jsonl` on your laptop; a Google account |

## What this run does

The JSONL file stays the source of truth. The sheet is just where people work. `sheet push` writes the seeds into the sheet; `sheet pull` (RS-08) reads people's ratings back.

- **The `questions` tab** shows everything: spec, Stage A, both questions and every check, with failing checks in red and PASS in green. People only read it.
- **The rating tabs** (`rate_CN`, `rate_LC`, `rate_EE`): each member gets their own tab with only the English and Filipino questions. No writer, level, band or situation is shown, and each tab has its own shuffled order. Each PASS seed goes to two of the three members. Where the two disagree, the next push adds the seed to the third member's tab.

The code reaches the sheet through a **service account**: a robot Google account with its own key file. You share the sheet with it, as you would with a person.

## Steps

### 1. Create the service account (once)

1. Go to **console.cloud.google.com** and create a project, e.g. `lexroute-ph`.
2. **APIs & Services → Library**: enable **Google Sheets API** and **Google Drive API**.
3. **APIs & Services → Credentials → Create credentials → Service account**. Name it `lexroute-sheet`, skip the roles, **Done**.
4. Open the new account → **Keys → Add key → Create new key → JSON**. A file downloads.
5. Move it **outside the repository**, e.g. `C:\Users\My PC\lexroute-keys\sheets-key.json`. Never put it inside `lexroute-ph\`.
6. Copy the account's email (it ends in `iam.gserviceaccount.com`).

### 2. Create the sheet and share it

1. In Google Sheets, create a blank sheet named `LexRoute-PH questions v0b`.
2. **Share** it with the service account's email as **Editor** (untick "Notify").
3. Copy the sheet's ID from its URL: the long part between `/d/` and `/edit`.

### 3. Tell the code where they are

```powershell
notepad .env
```

Add (or fill) these two lines, then save:

```
LEXROUTE_SHEETS_KEY_FILE=C:\Users\My PC\lexroute-keys\sheets-key.json
LEXROUTE_SHEET_ID=<the ID from step 2>
```

Install the sheet library:

```powershell
uv sync --extra sheets
```

### 4. Push the questions tab, twice

```powershell
uv run lexroute sheet push --version v0b
```

**Expect:** `changed: questions`. Open the sheet:

- a `questions` tab has a header row and 55 rows;
- the `fil_generated` column is hidden;
- failing check cells are red, PASS cells green.

Push again:

```powershell
uv run lexroute sheet push --version v0b
```

**Expect:** `changed: nothing (the sheet was up to date)`. Pushing twice changes nothing.

### 5. Push the rating tabs

> **Predict first (Q1):** with 55 PASS seeds and two raters each, about how many seeds does each member rate?

```powershell
uv run lexroute sheet push --version v0b --tab rate --raters CN,LC,EE
```

**Expect** (if every seed is PASS):

```
55 of 55 seeds are PASS and go to raters; the others wait
  rate_CN: 37 seeds
  rate_LC: 37 seeds
  rate_EE: 36 seeds
changed: rate_CN, rate_LC, rate_EE
```

The three numbers can differ by one or two, and are smaller if some seeds are DROP. Pushing again prints `changed: nothing (the sheet was up to date)`.

### 6. Make the tabs blind in practice

The code hides the writer, but anyone with the sheet can open another member's tab. So, once:

1. Delete the empty default tab (`Sheet1`), if there is one.
2. For each `rate_` tab: right-click it → **Protect sheet** → **Set permissions** → only you, the service account and that member may edit.
3. Share the sheet with the three members as **Editor**, with this message: "Open only your own `rate_` tab. Don't open the `questions` tab or the other `rate_` tabs until RS-08 is done." The rating stays blind by agreement; RG-03 says so too.

## Checks

1. *Right if* each `rate_` tab's columns are exactly `seed_id, en_text, fil_text, naturalness_en, naturalness_fil, equivalent, minutes, notes`, with dropdowns in the three rating columns.
2. *Right if* the rows in `rate_CN` and `rate_LC` are in different orders.
3. *Right if* a seed ID appears in exactly two of the three tabs (spot-check three IDs with Ctrl+F).
4. *Right if* the `.env` and key file do not show in `git status --short`.

## If something doesn't match

**Not a fault, fix and push again:** `error: no sheet with ID '…' that the service account can open`. The ID in `.env` is wrong, or the sheet isn't shared with the service account. The message names the three things to check (steps 2 and 3).

Stop and file a Run report if:

- push fails with `header row …` (someone edited a tab's header: undo it);
- a `rate_` tab shows a writer or a level;
- the second push writes anything.

## Report

**Issues → New issue → Run report.** Paste the output of steps 4 and 5 and the four checks. **Never paste the key file or the sheet's sharing link** into the report.

## Answers

<details><summary>Q1</summary>

55 × 2 ÷ 3 ≈ 37. The pairs cycle (CN+LC, LC+EE, EE+CN) over each writer's seeds in seed-ID order. `v0b` has one writer, GLM 5.2 (decided 2026-11-10), so the cycle simply runs over all 55 seeds. At about 1.5 minutes a seed, that is about an hour each (RG-03).
</details>
