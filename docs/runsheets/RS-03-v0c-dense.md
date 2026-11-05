# RS-03: Build and check the v0c meaning index on Colab

| | |
| --- | --- |
| **Step** | P1.6 (Build the indexes): the dense part |
| **Produces** | `index/dense_v0c/` on Drive (never committed); the dense sections of `docs/cards/sanity_queries_v0c.md` (committed) |
| **Who** | Cedric, or any member with Colab access |
| **Time** | About 15 minutes, including the one-time model download (bge-m3, about 2 GB) |
| **Written for** | Notebook `notebooks/colab_index.ipynb` from `main`, installing code at tag `m0-p1.6c` (commit `96c21a2`: the first tag with the known-item sample's quoted-text rule, so Colab draws the same 40 cards as RS-02's report; an older tag would draw different ones and the self-test would refuse to add to the report) |
| **You need** | RS-02 done and its pull request merged, so `docs/cards/sanity_queries_v0c.md` (with its Sample and BM25 sections) is on `main`. The Drive folder *My Drive › lexroute-ph* set up as in your setup guide, with `configs/` uploaded |

## What this run does

The meaning index needs a big GPU, so it's built on Colab. Colab reads the v0c cards from Drive,
turns each card into 1,024 numbers with the bge-m3 model, and saves the index back to Drive.
Then the self-test checks that every sampled card finds itself first. Its results are added to
the same report RS-02 started, next to the keyword index's 40 of 40.

## Steps

### 1. Put the inputs on Drive

Upload into *My Drive › lexroute-ph*:

- `data/`: your laptop's `data\statutes_v0c.jsonl` and `data\decisions_v0c.jsonl`
- `docs/cards/`: the repository's `docs\cards\sanity_queries_v0c.md` (from `main`, after RS-02
  merged)

`configs/` should already be there. If `configs/` changed in the repository since you uploaded
it, upload it again.

### 2. Open the notebook

In Colab: **File → Open notebook → GitHub**, `ac-navalta/lexroute-ph`, then
`notebooks/colab_index.ipynb`. Then **Runtime → Change runtime type →** a GPU (the G4,
RTX PRO 6000, if offered).

### 3. Build

In the settings cell: `TAG = "m0-p1.6c"`, `VERSION = "v0c"`, `COMMAND = BUILD`. Then
**Runtime → Run all**, and allow the Drive access it asks for.

**Expect:**
- Cell 4: your GPU's name, then `lexroute 0.1.0 at m0-p1.6c 96c21a21620a…`. Anything else:
  stop.
- Cell 5: `corpus v0c: 2,270 statute units + P decision passages = U units` (the same numbers
  as RS-02 step 4), then `dense: wrote index/dense_v0c: U entries for U units (OK); …` and four
  fingerprints.

> **Predict first (Q1):** will this index's `units.jsonl` match the one from the v0b build?

### 4. Self-test

Change only `COMMAND = SANITY` in the settings cell, then **Run all** again.

**Expect:**

```
wrote docs/cards/sanity_queries_v0c.md: added Dense, Dense self-retrieval
BM25: kept as written (check passed)
sample: 40 units from 10 strata
Dense: U entries for U units; passed D of 40; check a diagnostic
  miss: … (one line per miss)
Dense self-retrieval: U entries for U units; passed 40 of 40; check passed
```

`D` is the first-12-words diagnostic. It was 33 of 40 on v0b and doesn't decide anything. The
pass bar is **Dense self-retrieval: 40 of 40**.

### 5. Bring the report back

Download `docs/cards/sanity_queries_v0c.md` from Drive into your repository's `docs\cards\`,
replacing the copy there. Then:

```powershell
git checkout main
git pull
git switch -c rs-03-v0c-dense
git add docs/cards/sanity_queries_v0c.md
git diff --cached --stat
```

**Expect:** one file changed, with lines only **added** (the Dense sections). If any line is
removed, the report was replaced rather than added to: stop and report.

```powershell
git commit -m "P1.6: v0c dense sanity sections (RS-03)"
git push -u origin rs-03-v0c-dense
```

Open the pull request GitHub offers.

## Checks

- [ ] Cell 4 printed tag `m0-p1.6c` and commit `96c21a21620a…`.
- [ ] Build: `U entries for U units (OK)`, with `U` the same as RS-02 step 4.
- [ ] Self-test: BM25 kept as passed; Dense self-retrieval 40 of 40.
- [ ] The committed report only gained lines.

## If something doesn't match

Stop. Leave the Drive folder as it is, and open a Run report with the full output of the cell
that went wrong. The troubleshooting table in your setup guide covers the usual Colab problems:
the wrong tag, the token, the folder path, and no GPU.

## Report

**Issues → New issue → Run report**, sheet `RS-03`. Paste the cell 4 and cell 5 output of both
runs, the GPU name, and the link to your pull request.

## Answers

<details>
<summary>Open after you've answered</summary>

**Q1.** No. `units.jsonl` lists every card's ID in order. v0c has different passages: the
ruling pieces joined up, and GR-266039 became GR-260233. So the list, and its fingerprint,
differ from v0b's. The statute part of the list is the same. For two builds of the same
version, `units.jsonl` matches exactly, because no GPU arithmetic goes into it.

</details>
