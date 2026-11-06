# Runbook · M0 prototype

> **Retired on 2026-11-06.** The team decided to run the study at full scale from the start. P0 and P1 were done at M0 scope (the v0 corpus, v0c), and this page stays as their record. The rest of M0 moved into the full-scale runbook: the question checks into the first P2 batch (P2.4a, gate G2a), the measuring run into the P3.9 smoke run and the P4.3–P4.4 round, and the band and decoding decisions with them. Use `Runbook-Full-scale.md` for all new work.

## What M0 covers

M0 makes every box in the architecture work once, end to end, on a small slice. You do P0 in full, thin versions of P1–P3, then one small run and a review. Step IDs match the Full scale view, so you can flip to it at any step to see what changes later.

**Scope: M0 versus full scale**

| Part | M0 prototype | Full scale |
| --- | --- | --- |
| Statutes | The whole Civil Code, with first-pass validity flags. RA 9653 and Rule 70 wait for full scale (team decision, 2026-11-04) | The Civil Code and the special laws the questions need, with the validity check finished |
| Decisions | One year | The chosen date window |
| Questions | About 50 generated seeds from two or three Code books, plus about 5 out-of-scope | About 400 generated seeds across the Code, about 5% out-of-scope |
| Human review | Every item | Every test item; 20% of train and dev |
| Splits | None; M0 seeds later join train, never test | Train / dev / test, grouped by primary article |
| Reviewers | Not needed yet; start lining them up | Required from P2.8 |
| Routes | R1, R2, R3 | Same |
| Router | Rule router only (C5) | + learned routers C6, C7 |
| Generator | One candidate (open or API) | The pilot winner, frozen |
| Conditions run | C1–C5 | C0–C8 |
| Scoring | Retrieval metrics, citation checks, group spot-checks | Full scoring (P7) |

**Versioning.** Every M0 output is version 0: `statutes_v0.jsonl`, `index/dense_v0/`, `questions_v0`, and so on. Full-scale outputs start at v1, so the two never mix. If the statutes come out identical at full scale (same hash), `statutes_v0` is promoted to v1 instead of being rebuilt. M0 results are engineering checks only and are never reported as thesis results.

**Order of work**

1. P0, all steps.
2. P1.1–P1.7 at M0 scope.
3. P2.1–P2.4 and P2.6 at M0 scope. P2.5 and P2.7–P2.9 are full scale only.
4. P3, all steps. The pipeline is built once, here.
5. M0.1: run C1–C5 on the M0 seeds.
6. M0.2: review, then pass the M0 gate.

## P0 · Setup and conventions

P0 is done once, here, and serves both scales. It is the same as in the Full scale view, except where a step says **In M0**.

### P0.1 Create the repository and environment

- **Do:**
  1. In `ac-navalta/lexroute-ph`, create the package layout: `src/lexroute/`, `tests/`, `configs/`, `notebooks/`, with `data/` and `runs/` git-ignored.
  2. Pin every dependency in a lockfile.
  3. Add a GitHub Actions workflow that runs the tests on every push.
  4. Make a Colab template notebook that mounts Google Drive, installs the package from a git tag, and prints the GPU name.
- **Output:** the repo skeleton, the lockfile, the CI workflow, `notebooks/colab_template.ipynb`.
- **Done when:** CI passes on a placeholder test, and the Colab template installs the package and prints the GPU.

### P0.2 Write the naming conventions

- **Do:** write `CONVENTIONS.md`, covering:
  - **Unit IDs:** `CC-1673`, `RA9653-9`, `ROC70-2`, `GR-123456:ruling:3`.
  - **Seed and question IDs:** `S0001`, `S0001-EN`, `S0001-FIL`.
  - **Data versions:** v0 for M0 and v1 onward for full scale, each with a SHA-256 hash in its data card.
  - **Run IDs:** condition\_split\_date\_commit, e.g. `C3_m0_20261110_a1b2c3d`. A second new run with the same ID gets `_2`, `_3`, …; resuming keeps the ID. M0 runs use `m0` as the split name.
  - **Gate tags:** `gate-P0`, `gate-M0`, `gate-P1`, and so on.
  - **Random seed:** one fixed value, stored in the configs.
- **Output:** `CONVENTIONS.md`.
- **Done when:** all three members have read it and agree.

### P0.3 Set up the run registry

- **Do:** create `runs/registry.csv` with these columns: run\_id, condition, split, step, code\_tag, corpus\_version, questions\_version, index\_version, generator and version, judge, hardware, started, finished, status, notes. Then log one dummy run.
- **Output:** `runs/registry.csv`.
- **Done when:** the dummy run has a complete row.

### P0.4 Line up reviewers and draft the annotation guidelines

- **Do:** ask the lawyer and UC College of Law, and draft `guidelines_v1.md`, exactly as in the Full scale view.
- **In M0:** start this now, but M0 does not wait for it. Reviewers are first needed at full-scale P2.8.
- **Done when (for M0):** the requests have been sent.

### P0.5 Check source terms and ethics

- **Do:** read each source site's robots.txt and terms, set rate limits, fix the not-legal-advice line, and confirm questions will contain no personal data.
- **In M0:** cover the sources M0 uses first. Add the rest before full-scale P1.
- **Output:** `ETHICS.md`.
- **Done when:** every M0 source is listed with its limits.

**Gate G0 (M0)**

- [ ] CI is green, and the Colab template prints the GPU.
- [ ] `CONVENTIONS.md` is agreed, including v0/v1 versioning.
- [ ] The registry holds a complete test row.
- [ ] Reviewer requests sent (confirmation can come later).
- [ ] `ETHICS.md` covers the M0 sources.
- [ ] Tag `gate-P0`.

## P1 · Build the corpus (M0 slice)

M0 parses the whole Civil Code and one year of decisions. RA 9653 and Rule 70 wait for full scale (team decision, 2026-11-04). Every output is v0. The whole Code gives M0 retrieval real distractors, surfaces parsing edge cases early, and may carry straight to full scale. Lead: Data lead.

### P1.1 Collect the statutes

- **Do:** download the whole Civil Code, and the Family Code page its validity flags read. Save the raw files unchanged, and log each URL and retrieval date.
- **Output:** `data/raw/statutes/`, `sources.csv`.
- **Done when:** both sources are present and logged.

### P1.2 Parse the statutes into article units

- **Do:**
  1. Split by article headings and assign unit IDs.
  2. Attach the hierarchy and cross-references.
  3. Flag validity, first pass only: use the source's own amendment notes, and mark the Book I family provisions replaced by the Family Code. Mark every other article *unverified*; the check is finished at full scale.
- **Output:** `statutes_v0.jsonl`.
- **Done when:**
  - Article numbering runs without unexplained gaps.
  - The golden-file tests pass (e.g., Art. 1673 parses whole).
  - 20 random articles match their source word for word.
  - First-pass validity flags are recorded.

### P1.3 Scrape the decisions

- **Do:** scrape the most recent full year only, through the page cache, with rate limits. Log every failure and retry it once.
- **Output:** `data/raw/decisions/`, `scrape_log_v0.csv`.
- **Done when:** every listed G.R. number is fetched or logged as failed, and coverage is reported.

### P1.4 Parse, deduplicate and segment the decisions

- **Do:** deduplicate by G.R. number, extract the metadata, and segment into facts, issues and ruling, with the fixed-size fallback.
- **Output:** `decisions_v0.jsonl`.
- **Done when:** the fallback rate is reported and 10 random decisions have been checked by eye.

### P1.5 Tag the decisions and build citation links

- **Do:** find statute citations, link decisions to articles, compute the civil-relevance score, and write the graph.
- **Output:** `citation_graph_v0.json`.
- **Done when:** 15 random links have been checked by hand and the share correct is recorded.
- **In M0:** count the citing decisions per Code book. P2.1 picks M0's two or three books from where L3 material exists.

### P1.6 Build the indexes

- **Do:**
  1. Build BM25 (on a laptop) and the bge-m3 dense index (on the Colab G4) over the whole Code and the decisions.
  2. Run the automatic known-item check (Build specs: *Known-item index check*). It draws 4 units from each stratum (each Code book, each decision segment) with the project seed. BM25 searches each one with its first 12 words; the dense index searches with its whole text, and with its first 12 words as a diagnostic.
  3. Record the results: BM25 first, then the dense sections from Colab.
- **Output:** `index/bm25_v0/`, `index/dense_v0/`, `docs/cards/sanity_queries_v0.md`.
- **Done when:** index sizes equal unit counts, BM25 ranks every sampled unit in its own top 5 from its first 12 words, and the dense index ranks every sampled unit first from its whole text (all by `cite_id`).
- **Why:** the question set is fully synthetic, with no hand-written questions (Design: *Question set and gold labels*). The check needs none.

### P1.7 Write the corpus data card

- **Do:** a short card covering:
  - counts by source, book and tag
  - hashes
  - the fallback rate
  - validity status (verified or first pass)
  - citing decisions per book
- **Output:** `docs/cards/corpus_card_v0.md`.
- **Done when:** all three members have looked it over.

**Gate G1 (M0)**

- [ ] The whole Civil Code is parsed, the golden tests pass, and first-pass validity flags are recorded.
- [ ] One year of decisions is scraped, segmented and tagged.
- [ ] The v0 indexes are built and the known-item check recorded.
- [ ] `corpus_card_v0.md` is done.

## P2 · Build the question set (M0 slice)

M0 makes about 50 seeds from two or three Code books: enough to exercise every route, every check and the abstention path. The steps are the same as at full scale, just smaller, with no splits and no legal reviewers yet. Everything happens in one shared sheet. Lead: Questions lead.

### P2.1 Plan the generation sample

- **Do:**
  1. Pick two or three Code books where P1.5 found citing decisions.
  2. Draw about 50 seeds: a third per level, a mix of personas and question types, and a target code-switch band for each Filipino version (about a third per band).
  3. Add about 5 out-of-scope seeds, each with a topic outside the corpus.
  4. Use the fixed random seed, and write each seed as a row in the sheet.
- **In M0:** if L3 pairs are scarce, take what exists and note the shortfall.
- **Output:** `generation_plan_v0.csv`.
- **Done when:** the plan is written.

### P2.2 Stage A: provision to situation

- **Do:** same as full scale. For each seed, the question writer reads the source units and writes the situation, the legal issue and draft answer points, with the article's banned terms forbidden. Log everything.
- **In M0:** the question-writer family chosen here stays fixed for full scale.
- **Output:** the situation, issue and answer-point columns; `prompts/qgen_a_v1.txt`.
- **Done when:** every seed has all three.

### P2.3 Stage B: situation to questions

- **Do:** same as full scale. A separate call sees only the situation, persona, question type and target band. It writes the English question, then, in another call, the Filipino one.
- **Output:** the English and Filipino columns; `prompts/qgen_b_v1.txt`.
- **Done when:** every seed has both questions.

### P2.4 Run the automatic checks

- **Do:** run the six checks (banned terms, necessity, answerability, near-duplicate, language ID, band match), record overlap, flag the top 10%, and regenerate, relabel or drop failures.
- **In M0, also test the band cut-offs.** If the generator hits every band within two tries and no band is nearly empty, keep 0.10 and 0.30. Otherwise adjust once and record why.
- **Output:** check columns; `check_report_v0.md`.
- **Done when:** every seed shows PASS and the band decision is recorded.

### P2.5 · Full scale only

Splits are assigned at full scale. All M0 seeds join train later.

### P2.6 Human review

- **Do:** review every M0 item:
  - naturalness and pair equivalence
  - every top-overlap item
  - out-of-scope confirmation

  Edit or regenerate, then rerun the checks on changed rows.
- **Output:** `questions_v0.jsonl`, exported from the sheet.
- **Done when:** every pair passes both judgments.

### P2.7–P2.9 · Full scale only

Sealing, test-gold validation and reference answers wait for full scale, when a test split exists.

**Gate G2 (M0)**

- [ ] About 50 seeds generated in two stages, with prompts and outputs logged.
- [ ] Every seed passes the six checks, and check report v0 is written.
- [ ] Band cut-offs confirmed or adjusted once, with the reason recorded.
- [ ] Every item human-reviewed, and `questions_v0.jsonl` exported.

## P3 · Build the pipeline (built once, here)

The whole pipeline is built during M0, with its tests. At full scale you only check it against the bigger data and repeat the smoke run. Lead: Pipeline lead. Test cases and coverage targets are in the Testing tab.

### P3.1 Query features

- **Do:** write the code-switch counting rules (affixed English stems, names, numbers, legal terms) into CONVENTIONS.md, then implement language ID, the code-switch ratio, the complexity features and the probe features. Write Filipino tokenization fixtures: *i-evict*, *nag-file*, *nang/ng*, enclitics.
- **Output:** `features.py` and its tests.
- **Done when:** the tests pass, including the Filipino fixtures.

### P3.2 Route R1: single-step hybrid

- **Do:** BM25 + dense retrieval, fused with RRF, with a reranker switch in the config (off by default).
- **Output:** `routes/r1.py` and its integration tests on the fixture corpus.
- **Done when:** the fixture questions retrieve their expected units.

### P3.3 Route R2: cross-lingual bridge

- **Do:** write the rewrite prompt (v1), add a HyDE switch, retrieve on all inputs, and fuse.
- **Output:** `routes/r2.py`, `prompts/rewrite_v1.txt`, tests.
- **Done when:** a test confirms that no generated text reaches the generator's context.

### P3.4 Route R3: multi-step with citation links

- **Do:** write the decomposition prompt (at most three sub-questions), retrieve per sub-question, follow one hop of links, and add an iteration cap.
- **Output:** `routes/r3.py`, `prompts/decompose_v1.txt`, tests.
- **Done when:** tests confirm the sub-question limit, the one-hop limit and the iteration cap.

### P3.5 Context assembly and abstention

- **Do:** fuse, deduplicate, apply the budget, order strongest first, label each unit, and abstain below the threshold.
- **In M0:** use a provisional threshold. It is tuned at full-scale P4.5.
- **Output:** `assemble.py` and its unit tests.
- **Done when:** the unit tests pass at the 95% coverage target.

### P3.6 Generator wrapper

- **Do:**
  1. Put one interface over two backends: vLLM for open models, provider SDKs for API models.
  2. Write the prompt contract (v1).
  3. Set temperature 0 and a fixed maximum output length.
  4. Checkpoint and resume after every question.
  5. Log one line per call: route, unit IDs, tokens, latency, and the GPU or API model.
- **In M0:** connect just one candidate generator. The other backend can wait until the P4.3 pilot, but keep the interface.
- **Output:** `generate.py`, `prompts/answer_v1.txt`, tests with a stub LLM.
- **Done when:** a killed run resumes with no missing or duplicated questions.

### P3.7 Scoring code

- **Do:** retrieval metrics, the citation checker (exists, in force, retrieved), answer-language fidelity, and the cost tally.
- **Output:** `eval/` and its unit tests, using hand-computed cases.
- **Done when:** the tests pass at the 95% coverage target.

### P3.8 Rule router and condition configs

- **Do:**
  1. Write the rule router (C5).
  2. Write the configs `c0.yaml` to `c5.yaml`.
  3. Make one run command that takes a config and a split, adds a registry row, and writes the log.
- **Output:** `router.py` (rules), `configs/`, the run command.
- **Done when:** every config runs from the one command.

### P3.9 Smoke run

- **Do:** run 10 M0 seeds through each config.
- **Output:** smoke logs, with their registry rows.
- **Done when:** every log passes the schema check.

**Gate G3 (M0)**

- [ ] Unit and integration tests pass in CI.
- [ ] Coverage targets met for `eval/` and `assemble.py`.
- [ ] Configs C0–C5 run from one command.
- [ ] Smoke run complete, with logs passing the schema check.
- [ ] Tag `gate-P3`.

## M0 run, review and gate

These two steps exist only in M0. They replace P4–P8 for the prototype: one small run, then an honest look at what broke.

### M0.1 Run C1–C5 on the M0 seeds

- **Do:** run C1–C5 on all M0 questions (English, Filipino and out-of-scope) with the one connected generator. Give every run a registry row first, with split name `m0`.
- **Output:** one raw log per condition.
- **Done when:** every condition has answered every M0 question with no manual patching.

### M0.2 Score and review

- **Do:**
  1. Compute retrieval metrics, using each question's generation source as gold. No pooling in M0.
  2. Run the automatic citation checks.
  3. Have the group spot-check about 20 answers with the rubric.
  4. Measure GPU-seconds, tokens and LLM calls per question for each condition.
  5. Write the M0 report: what broke, what was slow, what was unclear in this runbook, and the budget for full scale.
- **Output:** `scores_m0/`, `m0_report.md`.
- **Done when:** the report is written and every fix it lists is either done or logged as an issue.

**M0 gate**

- [ ] C1–C5 ran end to end on every M0 seed, with no manual patching.
- [ ] Every log line passes the schema check.
- [ ] Retrieval metrics and citation checks computed from the raw logs.
- [ ] GPU-seconds and tokens per question measured for each condition (this sets the full-study budget).
- [ ] A short M0 report: what broke, what changed, the updated budget, and the confirmed code-switch cut-offs.
- [ ] Tag the commit `gate-M0`.

### P4–P8 · Full scale only

These phases need things M0 does not have: dev and test splits, a shortlist of models, trained routers and reviewers. After the M0 gate, switch to the Full scale view. Rerun P1 and P2 at full scope (v1 outputs), repeat the P3.9 smoke run on the full data, then continue with P4.
