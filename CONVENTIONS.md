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

- **v0** is the corpus built at M0 scope (done 2026-11-05) and **v1** onward is the study, so the two never mix. Since 2026-11-06 there is no separate M0 run: questions and runs start at v1. Files are named `<name>_vN.<ext>`, e.g. `statutes_v0.jsonl`, `index/dense_v0/`.
- **Never overwritten.** Every command that writes data takes `--version` and refuses an existing version. A fix is a new version.
- **A parser fix is a re-parse, not a re-crawl.** A new version that only applies code fixes to an existing corpus is made from the same saved pages with `ingest decisions --pages-from <old>`, so the fixes are its only difference (v0c from v0b, 2026-11-05). A new crawl is for new data (v1).
- **Promotion:** if a v0 output comes out byte-identical at full scale (same SHA-256), it is promoted to v1 instead of rebuilt.
- **Data cards:** each version's card records the file names, line counts and SHA-256 hashes (`lexroute card corpus`, `questions_card_v1.md`).
- **Raw is read-only.** Only the scrapers write into `data/raw/`, and they only add files. Statute and decision pages are shared by every version; the decision listing pages are kept per version under `data/raw/decisions/_listings/<version>/` (agreed 2026-11-04).

## Splits and the test seal

- **Split names:** `train`, `dev`, `test`. (`m0` was for prototype seeds and is unused since 2026-11-06.) First-batch seeds are split like the rest.
- **The seal:** any file whose name starts with `test_` is sealed. Code refuses to read it unless it passes `sealed_test_ok=True`, which only the P6 test run and P7 scoring may do.

## Runs and the registry

- **Run IDs:** condition\_split\_date\_commit, e.g. `C3_m0_20261110_a1b2c3d` (date `YYYYMMDD`, 7-character commit). Resuming a run keeps its ID. A new run that would reuse an ID gets `_2`, `_3`, …
- **Register first:** every run adds its row to `runs/registry.csv` with status `running` before it starts, then sets `done` or `failed`. Rows are never deleted.
- **Hardware:** the GPU name from `nvidia-smi`, or the API model ID, read at run start.

## Gates, tags and code

- **Gate tags:** `gate-P0`, `gate-P1`, `gate-G2a` (the first P2 batch), `gate-P2`, `gate-P3`, … on the commit that passes the gate. (`gate-M0` is no longer used.) Colab notebooks install the package at a tag, never at a branch.
- **Step tags:** when a notebook needs code before the next gate, tag the merge commit on `main` with the scope and step, e.g. `m0-p1.6` (agreed 2026-11-04). Never move a tag; a fix gets a new one (`m0-p1.6b`).
- **Commit messages** start with the runbook step ID: `P1.2: parse article headings`.
- **Random seed:** `2026`, stored as `seed` in `configs/base.yaml`. Frozen at P0.2.
- **Configs:** `configs/base.yaml` plus one `cN.yaml` per condition that sets `condition` and only what differs.
- **Dates and times:** ISO 8601. Timestamps are UTC with a `Z`, e.g. `2026-11-03T16:10:42Z`.
- **Prompts:** `prompts/<name>_vN.txt`. Once used in a registered run, a prompt is never edited; a change goes into `_v(N+1)`.

## Models (P2, P3.6, P4.3, P4.4; agreed 2026-11-06)

- **Names:** every model has one short key in `configs/models.yaml` (`gemma-4-31b`, `glm-5.2`, `muse-glimmer-30b`, …). Configs, logs and the registry use that key; the file maps it to the Hugging Face ID or API model ID.
- **Pinning:** open models are pinned to a weights commit, hosted models to a dated API version, recorded as `revision`. A changed revision is a new model for the registry.
- **Hosted providers:** call the official API. If a model is only reachable through OpenRouter, pin the provider (fallbacks off), because OpenRouter can otherwise serve the same ID from different hosts and precisions. Log the provider on every call. Run hosted batch jobs in off-peak hours where the provider charges less (DeepSeek: off-peak is half price; peak is 01:00–04:00 and 06:00–10:00 UTC, Monday to Friday).
- **Model family:** two models are in the same family if (1) the same organization trained them, (2) one is fine-tuned, distilled or merged from the other, or both from the same base, or (3) its model card or paper says a main part of its training data came from the other's outputs. Writing, answering and judging never share a family (Design, *How the models are chosen*). Record each model's family in `models.yaml` from its model card, with the date read.
- **Keys:** API keys live in `.env` under the names in `.env.example`, never in git.

## Code-switch counting (P2.4, P3.1)

*Filled in at P3.1.* The algorithm is in Build specs (*Code-switch ratio*):

- Tokens split on spaces and punctuation, keeping hyphenated words whole. Numbers, peso amounts, unit IDs and personal or place names are skipped.
- Tagging order:
  1. A Tagalog prefix on an English stem counts as **English** (*i-evict*, *magfile*).
  2. A word in the Tagalog wordlist counts as **Tagalog** (ties go to Tagalog: *may*, *para*, *ako*).
  3. A word in the English wordlist counts as **English**.
  4. Anything else gets language ID, or *unknown* if confidence is low.
- ratio = English ÷ (English + Tagalog).
- Bands: low below 0.10, mid 0.10–0.30, high above 0.30 (proposed; confirmed on the first P2 batch, frozen at P6.1).

Still to record at P3.1:

- [ ] The Tagalog wordlist: source, version, licence
- [ ] The English wordlist: source, version, licence
- [ ] The prefix list and how enclitics (*ba*, *na*, *pa*, *po*) and *nang*/*ng* are handled

## Agreement

- [ ] Calimlim, Leander Keith A.
- [ ] Estrella, Eriza Cheyenne B.
- [ ] Navalta, Anthony Cedric B.
