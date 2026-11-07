# Conventions (P0.2)

These are the naming and versioning rules every file, command and commit follows. They come from `docs/Build-specs.md` and the runbook. Items marked *proposed* fill a gap the spec leaves open; confirm or change them before ticking the agreement box at the end.

## Unit and citation IDs

A **unit** is one retrievable piece of text. A **cite\_id** is what an answer cites. The parts of one article share their article's cite\_id.

| Source | `cite_id` | `unit_id` | Notes |
| --- | --- | --- | --- |
| Civil Code (RA 386) | `CC-1673` | `CC-1673`, or `CC-1673#p2` for part 2 of a split article | Article numbers are strings, so `CC-1673-A` works |
| RA 9653 (Rent Control Act of 2009) | `RA9653-9` | `RA9653-9` | Section number after the dash |
| Rules of Court, Rule 70 | `ROC70-2` | `ROC70-2` | Section number after the dash |
| SC decision | `GR-123456` | `GR-123456:ruling:3` | decision : segment (`facts`, `issues`, `ruling`, `other`) : part, counted from 1 |

- **Law codes:** `CC` for the Civil Code; `RA<number>` for other Republic Acts; `ROC<rule>` for a Rule of Court. A new source gets a new code here first.
- **Splitting a long article:** `#pN` is added only when the article is split; the parts are numbered from 1 in source order.
- **G.R. numbers:** "G.R. No. 123456" becomes `GR-123456`. A letter prefix is kept with its hyphen: "G.R. No. E-01837" becomes `GR-E-01837` (agreed 2026-11-03). A consolidated case lists every number in `all_gr_numbers`. *Proposed:* the primary `cite_id` is the first G.R. number printed in the caption. Digits are kept as printed, with no padding.
- **Citation pattern:** answers cite with square brackets, `[CC-1673]` or `[GR-123456]`. The checker accepts `CC-`, `RA…-`, `ROC…-` and `GR-` IDs.
- **Fake placeholders:** fixtures and tests use clearly fake IDs: `CC-9001` and up, `GR-000001` and up. Fake text says FAKE. Real legal text enters only through the scrapers (CLAUDE.md rule 5).

## Seed and question IDs

- **Seeds:** `S0001`, `S0002`, …: four digits, never reused.
- **Questions:** the seed ID plus the language, `S0001-EN` and `S0001-FIL`. Every seed holds both versions.

## Data versions

- **v0** is the M0-scale pass (the v0c corpus, the M0 questions and runs) and **v1** onward is full scale, so the two never mix. Files are named `<name>_vN.<ext>`, e.g. `statutes_v0.jsonl`, `index/dense_v0/`.
- **Never overwritten.** Every command that writes data takes `--version` and refuses an existing version. A fix is a new version.
- **A parser fix is a re-parse, not a re-crawl.** A new version that only applies code fixes to an existing corpus is made from the same saved pages with `ingest decisions --pages-from <old>`, so the fixes are its only difference (v0c from v0b, 2026-11-05). A new crawl is for new data (v1).
- **Promotion:** if a v0 output comes out byte-identical at full scale (same SHA-256), it is promoted to v1 instead of rebuilt.
- **Data cards:** each version's card records the file names, line counts and SHA-256 hashes (`lexroute card corpus`, `questions_card_v1.md`).
- **Raw is read-only.** Only the scrapers write into `data/raw/`, and they only add files. Statute and decision pages are shared by every version; the decision listing pages are kept per version under `data/raw/decisions/_listings/<version>/` (agreed 2026-11-04).

## Splits and the test seal

- **Split names:** `train`, `dev`, `test`, plus `m0` for M0-scale seeds. An M0 seed joins train only if every gold unit is byte-identical in v1 (`questions carry`); never test.
- **The seal:** any file whose name starts with `test_` is sealed. Code refuses to read it unless it passes `sealed_test_ok=True`, which only the P6 test run and P7 scoring may do.

## Runs and the registry

- **Run IDs:** condition\_split\_date\_commit, e.g. `C3_m0_20261110_a1b2c3d` (date `YYYYMMDD`, 7-character commit). Resuming a run keeps its ID. A new run that would reuse an ID gets `_2`, `_3`, …
- **Register first:** every run adds its row to `runs/registry.csv` with status `running` before it starts, then sets `done` or `failed`. Rows are never deleted.
- **Hardware:** the GPU name from `nvidia-smi`, or the API model ID, read at run start.

## Gates, tags and code

- **Gate tags:** `gate-P0`, `gate-P1`, `gate-G2a` (writers and bands at M0 scale), `gate-P3`, `gate-M0`, `gate-P2`, … on the commit that passes the gate. Colab notebooks install the package at a tag, never at a branch.
- **Step tags:** when a notebook needs code before the next gate, tag the merge commit on `main` with the scope and step, e.g. `m0-p1.6` (agreed 2026-11-04). Never move a tag; a fix gets a new one (`m0-p1.6b`).
- **Commit messages** start with the runbook step ID: `P1.2: parse article headings`.
- **Random seed:** `2026`, stored as `seed` in `configs/base.yaml`. Frozen at P0.2.
- **Configs:** `configs/base.yaml` plus one `cN.yaml` per condition that sets `condition` and only what differs.
- **Dates and times:** ISO 8601. Timestamps are UTC with a `Z`, e.g. `2026-11-03T16:10:42Z`.
- **Prompts:** `prompts/<name>_vN.txt`. Once used in a registered run, a prompt is never edited; a change goes into `_v(N+1)`.

## Models (P2, P3.6, P4.3, P4.4; agreed 2026-11-06)

- **Names:** every model has one short key in `configs/models.yaml` (`gemma-4-31b`, `glm-5.2`, `muse-glimmer-30b`, …). Configs, logs and the registry use that key; the file maps it to the Hugging Face ID or API model ID.
- **Pinning:** open models are pinned to a weights commit, hosted models to a dated API version, recorded as `revision`. A changed revision is a new model for the registry.
- **Hosted providers:** call the official API. If a model is only reachable through OpenRouter, pin the provider (fallbacks off), because OpenRouter can otherwise serve the same ID from different hosts and precisions. Log the provider on every call. MiniMax M3 is the one exception: it goes through OpenRouter, pinned to MiniMax, because the official minimum top-up was out of reach (decided 2026-11-07; Build specs, `configs/models.yaml`). Run hosted batch jobs in off-peak hours where the provider charges less (DeepSeek: off-peak is half price; peak is 01:00–04:00 and 06:00–10:00 UTC, Monday to Friday).
- **Model family:** two models are in the same family if (1) the same organization trained them, (2) one is fine-tuned, distilled or merged from the other, or both from the same base, or (3) its model card or paper says a main part of its training data came from the other's outputs. Writing, answering and judging never share a family (Design, *How the models are chosen*). Record each model's family in `models.yaml` from its model card, with the date read.
- **Keys:** API keys live in `.env` under the names in `.env.example`, never in git.

## Code-switch counting (P2.4, P3.1; agreed 2026-11-06)

The algorithm is in Build specs (*Code-switch ratio*); this section records its word lists and hand lists. Decided 2026-11-06 (D4, option B′), filled in at P2.4 rather than P3.1 because the writer bars use the band.

- Tokens: runs of letters, keeping hyphenated words whole. Words with digits (numbers, peso amounts, unit IDs) are skipped, and so is a capitalised word without a hyphen that doesn't start a sentence (a name or an acronym), except the pronoun *I*.
- Tagging order, first match wins:
  1. The homograph list below → **Tagalog**.
  2. Filipino Zipf ≥ English Zipf + 1.0 → **Tagalog** (so *isang*, *ibig*, *ilang*, *pala* never reach the affix rule).
  3. A Tagalog prefix on an English stem → **English** (*i-evict*, *magfile*, *nagfa-file*).
  4. English Zipf ≥ Filipino Zipf and ≥ 2.5 → **English** (*security*, *okay*, *file*).
  5. A hyphenated word whose parts agree → that language (*araw-araw*).
  6. Otherwise lingua (English vs Tagalog) at confidence ≥ 0.80, else *unknown* and left out.
- ratio = English ÷ (English + Tagalog).
- Bands: low below 0.10, mid 0.10–0.30, high above 0.30 (proposed; confirmed at M0 scale, frozen at P6.1).

**The word lists**

- [x] **Tagalog wordlist:** wordfreq 3.1.1, the Filipino list (`fil`, the "small" list, 30,270 words), read with `zipf_frequency(word, "fil")`. Code: Apache-2.0. Data: CC BY-SA 4.0, as wordfreq's README states (it credits the sources it was built from). The data ships inside the package, and `uv.lock` pins 3.1.1, so the same word always gets the same score.
- [x] **English wordlist:** wordfreq 3.1.1, the English list (`en`), read with `zipf_frequency(word, "en")`. Same licences.
- [x] **Language ID for leftover words and the whole-question check:** lingua 2.1.1 (`lingua-language-detector`, Apache-2.0), limited to English and Tagalog, offline.

**The hand lists**

- [x] **Prefixes** (rule 3): *i, ipa, ipag, mag, nag, ma, na, pa, mang, maka, naka, pinag, mai, nai*. Each may be followed by a hyphen and by one repeated syllable of 1–3 letters with a hyphen (*nagfa-file*, *mag-a-apply*). The stem must have English Zipf ≥ 2.5 and must not be clearly Tagalog by rule 2. The spec's first list (*i, mag, nag, ma, pa, ipa, mang*) plus the common completed and abilitative forms (*na, naka, maka, nai, mai*) and *ipag, pinag*.
- [x] **Enclitics and *nang*/*ng*:** *ba, na, pa, po, nang, ng* are on the homograph list, so they always count as Tagalog words (each counts once, like any word). Their Filipino Zipf is 2.1–4.0 above English, so rule 2 would catch them too; the list makes the rule explicit.
- [x] **Homograph list** (rule 1), 24 words. Built on 2026-11-06 by listing every word in the Filipino list with Zipf ≥ 3.5 that is within 1.0 of its English score (4,392 words, nearly all English words used in Taglish, or names) and keeping the Tagalog words a legal question could contain:

| Word | Tagalog sense | Why it needs the list |
| --- | --- | --- |
| may | there is, has | English *may* (Filipino 6.82, English 5.98) |
| para | for, so that | Also Spanish/English *para*; kept for the spec's examples |
| na, pa, ba, po | enclitics | Short English collisions (*na*, *pa*, *po*) |
| ako, ko | I, my | Kept for the spec's examples |
| nang, ng | linkers | *ng* collides with abbreviations |
| at | and | English *at* |
| man | even, also | English *man* |
| ring | also (after a vowel) | English *ring* |
| sang | one (short for *isang*) | English *sang* |
| dating | former; arriving | English *dating* |
| ate | older sister | English *ate* |
| bale | so, basically | English *bale* |
| halo | mixed | English *halo* |
| san | where (short for *saan*) | Name prefix *San* (skipped when capitalised mid-sentence) |
| un | that (short for *iyon*/*yun*) | French/English *un-* |
| ha | tag question | English *ha* |
| napa | was made to | English *Napa* |
| e | particle (*e kasi*) | Single letter |
| nay | mother (*Nay*) | English *nay* |

Known misses (listed in review guide RG-03 so reviewers don't re-report them): a Tagalog word that is also English and not on the list counts as English; nativised spellings (*kontrata*, *aplay*) count as Tagalog; *okay* and *ok* count as English.

## Agreement

- [ ] Calimlim, Leander Keith A.
- [ ] Estrella, Eriza Cheyenne B.
- [ ] Navalta, Anthony Cedric B.
