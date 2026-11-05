# RS-01: Rebuild the v0b keyword index

| | |
| --- | --- |
| **Step** | P1.6 (Build the indexes) |
| **Produces** | `index/bm25_v0b/` on your laptop (not committed; it's in `.gitignore`) |
| **Who** | Any team member. A good first run |
| **Time** | About 15 minutes, most of it the download |
| **Written for** | `main` at `ca45b0d` or later. The keyword-index code hasn't changed since the v0b index was built (`8324b92`), so your files should match exactly |
| **You need** | The setup in [`../Getting-started.md`](../Getting-started.md) done; access to the team Drive folder; a Windows PowerShell terminal (VS Code's terminal is fine) |

## What this run does

The v0b library is 2,270 Civil Code article cards and 7,920 Supreme Court decision passages.
This run downloads that library from Drive and builds the **keyword index** from it: the
search catalogue that finds cards by the words they share with a question (Station 3 in
[`../Repo-tour.md`](../Repo-tour.md)). Then you compare fingerprints with the ones recorded in
`docs/PROGRESS.md`.

If they match, you've shown with your own hands that the data on Drive plus the code on GitHub
gives exactly the result we reported. That's what *reproducible* means.

A **fingerprint** (SHA-256 hash) is a 64-character code computed from a file's bytes. Change a
single character in the file and the fingerprint changes completely. Two files with the same
fingerprint are identical.

## Steps

Open a terminal in your `lexroute-ph` folder (in VS Code: **Terminal → New Terminal**).

### 1. Bring your copy up to date

```powershell
git checkout main
git pull
uv sync
```

**Expect:** `git pull` says *Already up to date* or lists changed files; `uv sync` ends without
an error.

### 2. Download the library and check it arrived intact

From the team Drive folder, download `corpus_v0b_2026-11-03.tar.gz` (10.7 MB) into your
**Downloads** folder. Keep it there, outside the repo.

```powershell
(Get-FileHash $HOME\Downloads\corpus_v0b_2026-11-03.tar.gz).Hash.ToLower() -eq "322ed10227092622e78f7c9518241dd2a2d2895aca49a51b63746f784a9fb65e"
```

**Expect:** `True`. `False` means the download is damaged or it's a different file. Download it
again; if it's still `False`, stop and report.

### 3. Unpack it into the repo

First look inside the archive without unpacking it, so nothing lands in the wrong place:

```powershell
tar -tzf $HOME\Downloads\corpus_v0b_2026-11-03.tar.gz | Select-Object -First 5
```

**Expect:** five file paths. What you do next depends on how they start:

- They start with `data/` (e.g. `data/statutes_v0b.jsonl`): unpack at the repo root.

  ```powershell
  tar -xzf $HOME\Downloads\corpus_v0b_2026-11-03.tar.gz
  ```

- They don't (e.g. `statutes_v0b.jsonl` or `./raw/…`): unpack into a new `data` folder.

  ```powershell
  mkdir data
  tar -xzf $HOME\Downloads\corpus_v0b_2026-11-03.tar.gz -C data
  ```

- Anything else (another folder name first): stop and report the five lines.

**Expect:** no output from the unpack. A `data` folder now sits in your repo folder, holding
`statutes_v0b.jsonl`, `decisions_v0b.jsonl`, `decisions_meta_v0b.jsonl`, `graph_v0b.json`,
`scrape_log_v0b.csv`, the same files for `v0`, `sources.csv`, and a `raw` folder. Run
`git status`: it must not list any of these files. If it does, they landed outside `data`;
stop and report, and don't commit anything. Don't edit anything inside `data`.

### 4. Check the two files the index is built from

```powershell
(Get-FileHash data\statutes_v0b.jsonl).Hash.ToLower() -eq "819c4675b554b65a5075f5dabd3f99ab5be95f2bf8170d0380d3d96f21ba4204"
(Get-FileHash data\decisions_v0b.jsonl).Hash.ToLower() -eq "8fe784dbcef46954905533983895930af3545b44005775b0a3ca15954130f8d4"
```

**Expect:** `True` twice.

> **Predict first (Q1):** the library has 2,270 article cards and 7,920 decision passages. How
> many entries should the index have?

### 5. Build the keyword index

```powershell
uv run lexroute index build --version v0b --part bm25
```

**Expect**, within a few seconds (your time will differ):

```
corpus v0b: 2,270 statute units + 7,920 decision passages = 10,190 units
bm25: wrote index\bm25_v0b: 10,190 entries for 10,190 units (OK); 29,099 terms; 2.2 s
  meta.json  550 bytes  sha256 025b40c3faba9eb588f4ac2ee1c38efe536332a3e403fb12b2f8d0ac155d7567
  postings.jsonl  8,236,612 bytes  sha256 f97a7725d620204575d7f9db501295850a6bb8e962badb13ea5a4965b6ec589b
  units.jsonl  837,300 bytes  sha256 60ef8a6955b7a0fe4d3fac0cecca6d66f620b52d5fa9e703ed4c5ca689735826
```

The three fingerprints must match exactly. The command prints them itself, so compare against
the block above. (On Windows the folder prints as `index\bm25_v0b`; on Mac or Linux, as
`index/bm25_v0b`.)

> **Predict first (Q2):** what happens if you run the exact same command a second time? Guess,
> then try it.

### 6. Look inside the index in VS Code

- Open `index\bm25_v0b\meta.json`. It's short and readable. Find the fingerprints of your two
  input files from step 4 in it.
- Open `index\bm25_v0b\postings.jsonl`. Press **Ctrl+F** and search for `"term":"lessee"`.

> **Q3:** that line has a `df` number and a list of `[number, number]` pairs. What do you think
> `df` counts, and what might each pair mean? Hint: this file is the index's word list, like the
> index at the back of a textbook.

### 7. (Bonus) See a known bug in the real data

Open `data\decisions_v0b.jsonl`, press **Alt+Z** to turn on word wrap, and search for
`GR-266039:other:59`. Read the passage's `segment` and its `text`.

> **Q4:** what is this passage, and is `other` the right label for it?

## Checks

- [ ] Step 2: the archive check printed `True`.
- [ ] Step 4: both input checks printed `True`.
- [ ] Step 5: the counts are 2,270 + 7,920 = 10,190, the size check says `(OK)`, and all three
      fingerprints match.
- [ ] Step 5, second run: it refused to overwrite.
- [ ] `git status` lists nothing under `data/` or `index/` (they must never be committed).

## If something doesn't match

Stop. Don't delete or redo anything. Open a Run report with the full screen output and the step
where it went wrong. A mismatch here would mean the code or the data changed since v0b was
built, and we need to know which.

## Report

Open **Issues → New issue → Run report** and fill in:

- Sheet: `RS-01`
- The commit you ran: the output of `git log -1 --format=%h`
- The step 5 screen output, pasted in full
- Which checks passed
- Your answers to Q1–Q4, and anything that surprised you

## Answers

<details>
<summary>Open after you've answered</summary>

**Q1.** 10,190: one entry per card, 2,270 + 7,920. The `(OK)` in step 5 is the program
checking exactly this.

**Q2.** It refuses: `Error: bm25: index\bm25_v0b already exists; index versions are never
overwritten`. That's the version lock. A built version is never changed; a fix becomes a new
version. This is why every number in the thesis can be traced to one fixed set of files.

**Q3.** `df` (document frequency) is how many cards contain the word *lessee*. Each pair is
`[card number, how many times the word appears in that card]`, where the card number is the
card's line in `units.jsonl`, counting from 0. When you search, words that few cards contain
(small `df`) count for more, because they say more about which card you want. That's the core
idea of BM25.

**Q4.** It's part of the Court's own final order ("he is ORDERED to PAY…"), so it should be
`ruling`. It's labelled `other` because a sub-heading inside the ruling switched the label (the
issue decided on 2026-11-05). The ID is wrong too: this decision's first G.R. number is 260233,
but v0b filed it as `GR-266039` (the header bug fixed in `08fcbd5`). Both are fixed in the code,
but v0b is kept exactly as built, so the bugs stay in this version. Whether to build a corrected
version before the M0 run is an open decision in `docs/PROGRESS.md`.

</details>
