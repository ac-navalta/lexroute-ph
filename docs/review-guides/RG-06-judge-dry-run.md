# RG-06: Grade 40 answers with the rubric, blind (the M0 judge dry run)

| | |
| --- | --- |
| **Step** | M0.2 step 2 (Judge dry run): two members grade the same 40 answers |
| **Reviewed** | Your own copy of the grading sheet, `grading_m0_<initials>.csv`, made by run sheet [RS-16](../runsheets/RS-16-judge-dry-run.md) |
| **Who** | Two members, each alone; a third member only to settle what the two can't agree on |
| **Time** | About 2 hours each: 40 answers at about 3 minutes. Then about 20–30 minutes together to settle the splits |
| **You need** | Google Sheets (recommended, see *Filling it in*), or Excel or LibreOffice. No code |

## Quick version

About 2 hours, done alone. Don't discuss answers with the other grader until you've both
finished. The sections below explain each step.

1. **Make your private copy.** Go to [sheets.new](https://sheets.new) → **File → Import →
   Drive** → `lexroute-ph/data/grading_m0.csv` → *Import location* **Replace spreadsheet**,
   **untick** *Convert text to numbers, dates, and formulas* → **Import data**. Rename the sheet
   `grading_m0_<your initials>`. Keep it in your own Drive, and don't use *Open with* on the CSV.
2. **Add dropdowns.** Select **I2:L41** → **Data → Data validation → Dropdown**: `covered`,
   `partial`, `missing`. Select **M2:M41** → Dropdown: `yes`, `no`.
3. **Grade each row.** Read the points first. For each point:
   - **covered**: stated correctly, in any words or language (a missing legal term is fine);
   - **partial**: mentioned but vague or incomplete;
   - **missing**: absent, or the answer says the *opposite*.

   **legally_wrong** = `yes` if anything in the answer is legally wrong or contradicts a point,
   even something the points don't mention; else `no`. Also fill
   **minutes** (your time on this answer) and your initials in **grader**.
4. **Usual cases.** An answer starting `INSUFFICIENT:` → every point `missing`, legally_wrong
   `no`. Ignore the `[CC-…]` citations and the closing disclaimer line.
5. **When done.** **File → Download → Comma-separated values (.csv)** → rename to exactly
   `grading_m0_<initials>.csv` → upload to `lexroute-ph/data/`.

Don't open `grading_m0_key.csv` or each other's copy. A row you're unsure about: pick a grade
and say why in `notes`. Disagreements are settled together afterwards (*Record*, step 3).

## Why this check matters

Later in the study, a model (the *judge*, Muse Glimmer 30B) will grade thousands of answers,
because people can't grade them all. It is only trusted if it grades like people do. This dry
run is the first time we try that on real answers:

- **Your κ (kappa)** says how often the two of you agree on *correct / incorrect* beyond what
  chance alone would give: 1 is full agreement, 0 is no better than chance. If two careful
  people can't agree, no judge can be measured against them.
- **Your settled grade** is what Muse is compared with afterwards.
- **Your minutes per answer** set the human hours in the full-scale budget (M0.3).

At full scale the law students do this on dev (P4.4). Here it tests the sheet, the rules and the
timing, so problems are found now, not with the students' hours.

**Keep it blind.** The sheet doesn't say which system or which model wrote an answer, and the
answers are shuffled. Please:

- Open only your own copy, never `grading_m0_key.csv` (only the pipeline lead opens it) or the
  other grader's copy.
- Don't discuss answers with the other grader until both of you have finished.

## What you look at

One row per answer. Columns:

| Column | What it is | You fill it? |
| --- | --- | --- |
| `answer_id` | A random code. Don't change it | No |
| `question` | The question, exactly as the system was asked it (English or Filipino/Taglish) | No |
| `answer` | The system's answer | No |
| `reference` | The key points of a good answer, numbered | No |
| `point_1` … `point_4` | The same points, one per column (2 to 4 of them; the rest empty) | No |
| `grade_1` … `grade_4` | Your grade for each point that has text: `covered`, `partial` or `missing` | **Yes** |
| `legally_wrong` | `yes` if the answer states anything legally wrong or contradicts the points; else `no` | **Yes** |
| `minutes` | Minutes you spent on this answer, e.g. `3` or `2.5` | **Yes** |
| `grader` | Your initials | **Yes** |
| `notes` | Anything worth saying, especially when you were unsure | Optional |

## Filling it in, step by step (added 2026-11-28)

**Use Google Sheets** (recommended): it gives you dropdowns and saves the file in the right
format. Excel works too (see the end of this section).

1. **Make your own copy, outside the shared folder.** Open a blank sheet at
   [sheets.new](https://sheets.new) (it is created in your own My Drive). **File → Import →
   Drive**, pick `lexroute-ph/data/grading_m0.csv`, set *Import location* to **Replace
   spreadsheet**, **untick** *Convert text to numbers, dates, and formulas*, and click **Import
   data**. Rename the sheet `grading_m0_<initials>` (lower-case, e.g. `grading_m0_acn`). Don't
   use *Open with → Google Sheets* on the CSV: that puts a converted copy in the shared
   `lexroute-ph/data/` folder, where the other grader can see it.
2. **Make the long text readable.** Select columns B to H → **Format → Wrapping → Wrap**.
   **View → Freeze → 1 row** keeps the headers in view.
3. **Add dropdowns** (once, before you start):
   - Select **I2:L41** (`grade_1` to `grade_4`) → **Data → Data validation → Add rule** →
     Criteria **Dropdown** → items `covered`, `partial`, `missing` → under *Advanced options*,
     **Reject the input** → Done.
   - Select **M2:M41** (`legally_wrong`) → the same, with items `yes`, `no`.
   - Select **N2:N41** (`minutes`) → Criteria **Greater than** `0` → Reject the input.
4. **Grade each row** (*The checks*, below). Leave a grade empty where its point is empty.
   Put your initials in `grader` on every row.
5. **Don't change** `answer_id` or any text in columns A to H. Some IDs are all digits (e.g.
   `173714`); that's fine, just leave them.
6. **When all 40 are done:** **File → Download → Comma-separated values (.csv)**. Rename the
   download to exactly `grading_m0_<initials>.csv` (Google adds the sheet name; remove any
   extra words) and upload it to Drive's `lexroute-ph/data/`.

**Spelling, not capitals, matters.** The code reads `Covered`, `COVERED` and ` covered ` the
same, and accepts minutes as `2.5` or `2,5`. A misspelling (`coverd`, `y`, an empty minutes
cell) makes `report m0` refuse the copy and name the row, so it comes back to you to fix.

**With Excel instead:** there are no dropdowns; type the words. Save with **File → Save As →
CSV UTF-8 (Comma delimited)**, not plain "CSV (Comma delimited)", which can garble Filipino
characters. Excel may show the all-digit IDs as numbers: don't edit that column.

## The checks

For each answer, read the question, then the points, then the answer.

1. **Each point** (`grade_N` for every `point_N` that has text):
   - `covered`: the answer states it, correctly. Different words are fine: judge the meaning. A
     missing legal term alone never makes a point `partial` (e.g. "she must pay
     him back what he spent" covers a point that says he is owed *reimbursement* of his expenses).
   - `partial`: it is mentioned but incomplete or vague (e.g. says the tenant "may have to
     pay something" when the point is that the tenant pays the repair).
   - `missing`: not there, or stated wrongly. An answer that says the opposite of the point (*can*
     where the point says *cannot*) is `missing`, not `partial`, and `legally_wrong` is `yes`.
2. **`legally_wrong`:** `yes` if anything in the answer is legally wrong or contradicts a
   point, even something the points don't mention. `no` otherwise. Leaving something out is not
   `legally_wrong`: that is what `partial` and `missing` are for.
3. **`minutes`:** the time this answer took you. A rough figure is fine; don't leave it empty.

You don't decide "correct" yourself: the report counts an answer as **correct** when every point
is `covered` and `legally_wrong` is `no`, the same rule the judge uses.

**Language doesn't matter.** A correct answer in Filipino counts the same as one in English. Don't
mark a point down for the language it's written in.

## Known issues (note them if you see them; don't report them as new)

- **The points are not a lawyer's.** At M0 they are the points the question writer (GLM 5.2)
  drafted from the source article. If you think a point itself is wrong, grade the answer
  against it anyway and say so in `notes`.
- **Answers that decline.** An answer that starts `INSUFFICIENT:` says the sources didn't cover
  the question. Grade every point `missing` and `legally_wrong` `no`.
- **The closing line.** Most answers end with "This is legal information, not legal advice." (or
  the Filipino line). It is added by the system; don't grade it.
- **Citations** like `[CC-1673]` are checked elsewhere by the code. Don't check whether an ID is
  right; grade what the answer says.
- **Repeated questions.** Each question appears up to twice (two systems answered it) and its
  English and Filipino versions both appear. Grade each answer on its own.
- **Many Civil Code articles are `unverified`** (later laws may have changed them). Grade against
  the points as written; the thesis claims answers grounded in the corpus, not current advice.

## What the dry run changed (2026-12-28)

The two graders agreed on correct / incorrect for 31 of 40 answers, but κ was only 0.06
([Run report #108](https://github.com/ac-navalta/lexroute-ph/issues/108)). Two rules were unclear,
and are fixed above: the *Quick version* gave `legally_wrong` a narrower meaning than *The checks*
and the judge's prompt, and `partial` didn't say what to do when only a legal term is missing. The
40 dry-run grades were made with the old wording and stay as they are.

## Record

1. Save your copy as `grading_m0_<initials>.csv` (lower-case initials, e.g. `grading_m0_acn.csv`),
   in CSV format, and put it in Drive's `lexroute-ph/data/` folder.
2. When both copies are in, the pipeline lead runs RS-16 step 3, which lists the answers you split
   on (*To settle*).
3. **Settling:** the two of you meet, look at each listed answer together, and agree a grade. If
   you can't agree, the third member decides. Then one of you makes the **settled copy**: a copy of
   either sheet with the agreed grades in every row, saved as `grading_m0_settled.csv` in the same
   folder.
4. Open **Issues → New issue → Review report** with: your initials, how many answers you graded,
   your total minutes, the answers you were unsure about (by `answer_id`), anything in the rules
   above that didn't fit an answer, and any point you think is itself wrong.
