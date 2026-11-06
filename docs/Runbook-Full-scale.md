# Runbook · Full scale

The complete study, P0 to P8. Since 2026-11-06 this is the only runbook: the separate M0 run was dropped, and its checks moved into the first P2 batch (P2.4a), the P3.9 smoke run and the P4 round. The M0 view stays as the record of the v0 corpus. Outputs are version v1 onward.

## P0 · Setup and conventions

P0 makes the study reproducible before any data exists: one codebase, one set of naming rules, one place to log runs, and reviewers lined up. Most of P0 is done. Still open: P0.4 (reviewers) and P0.5 (terms for the v1 sources).

### P0.1 Create the repository and environment

- **Do:**
  1. In `ac-navalta/lexroute-ph`, create the package layout: `src/lexroute/`, `tests/`, `configs/`, `notebooks/`, with `data/` and `runs/` git-ignored.
  2. Pin every dependency in a lockfile.
  3. Add a GitHub Actions workflow that runs the tests on every push.
  4. Make a Colab template notebook that mounts Google Drive, installs the package from a git tag, and prints the GPU name.
- **Output:** the repo skeleton, the lockfile, the CI workflow, `notebooks/colab_template.ipynb`.
- **Done when:** CI passes on a placeholder test, and the Colab template installs the package and prints the GPU.
- **Why:** the code that is tested must be the exact code that runs the experiments (Testing tab).

### P0.2 Write the naming conventions

- **Do:** write `CONVENTIONS.md`, covering:
  - **Unit IDs:** `CC-1673`, `RA9653-9`, `ROC70-2`, `GR-123456:ruling:3`.
  - **Seed and question IDs:** `S0001`, `S0001-EN`, `S0001-FIL`.
  - **Data versions:** `corpus_v1`, `questions_v1`, each with a SHA-256 hash recorded in its data card.
  - **Run IDs:** condition\_split\_date\_commit, e.g. `C7_test_20261215_a1b2c3d`. A second new run with the same ID gets `_2`, `_3`, …; resuming keeps the ID.
  - **Gate tags:** `gate-P0`, `gate-P1`, `gate-G2a`, `gate-P2`, and so on (`gate-M0` is no longer used).
  - **Random seed:** one fixed value, stored in the configs, used for sampling, cross-validation and bootstrapping.
- **Output:** `CONVENTIONS.md`.
- **Done when:** all three members have read it and agree.

### P0.3 Set up the run registry

- **Do:**
  1. Create `runs/registry.csv` with these columns: run\_id, condition, split, step, code\_tag, corpus\_version, questions\_version, index\_version, generator and version, judge, hardware (GPU name or API model), started, finished, status, notes.
  2. Log one dummy run from start to finish.
- **Output:** `runs/registry.csv`.
- **Done when:** the dummy run has a complete row.

### P0.4 Line up reviewers and draft the annotation guidelines

- **Do:**
  1. Ask the lawyer to adjudicate disagreements and sign off the test reference answers. Agree on hours and timing.
  2. Ask UC College of Law for two student annotators.
  3. Draft the guidelines:
     - when a statute is relevant (it governs the situation)
     - when a decision is relevant (it applies or interprets the provision on similar facts)
     - the answer rubric (right conclusion, key conditions and exceptions stated)
     - worked examples
- **Output:** `guidelines_v1.md`, a reviewer roster.
- **Done when:** the lawyer has agreed, and the students have been asked.
- **Why:** expert annotation with reported agreement (Cho et al., 2026).

### P0.5 Check source terms and ethics

- **Do:**
  1. Read each source site's robots.txt and terms, and set rate limits.
  2. Fix the not-legal-advice line.
  3. Confirm that questions will contain no personal data.
- **Output:** `ETHICS.md`.
- **Done when:** every source is listed with its limits.

**Gate G0**

- [ ] CI is green, and the Colab template prints the GPU.
- [ ] `CONVENTIONS.md` is agreed.
- [ ] The registry holds a complete test row.
- [ ] The lawyer is confirmed, the students are asked, and guidelines v1 is drafted.
- [ ] `ETHICS.md` is written.
- [ ] Tag `gate-P0`.

## P1 · Build the corpus

P1 turns raw statutes and decisions into versioned, searchable units with metadata, citation links and two indexes. The v0 corpus (v0c, 2026-11-05) proved the code on the Civil Code and one year of decisions. v1 adds RA 9653, Rule 70 and the full date window. If the Civil Code units come out with the same hash, promote them from v0 to v1 and finish the validity check. Every output is v1. Lead: Data lead. Design reference: *The data layer*.

### P1.1 Collect the statutes

- **Do:**
  1. Download the Civil Code and each special law in scope.
  2. Save the raw files unchanged.
  3. Log each file's URL and retrieval date.
- **Output:** `data/raw/statutes/`, `sources.csv`.
- **Done when:** every planned law is present and logged.

### P1.2 Parse the statutes into article units

- **Do:**
  1. Split by article headings and assign unit IDs.
  2. Attach book, title and chapter.
  3. Extract cross-references with a regex.
  4. Flag validity (in force, amended, repealed, and by which law). Use the source's own notes, plus a hand-made list of known repeals, such as the Book I family provisions replaced by the Family Code.
- **Output:** `statutes.jsonl`.
- **Done when:**
  - Article numbering runs without unexplained gaps.
  - The golden-file tests pass (e.g., Art. 1673 parses whole).
  - 20 random articles match their source word for word.

### P1.3 Scrape the decisions in the date window

- **Do:**
  1. List the G.R. numbers in the window.
  2. Fetch them through the page cache, with rate limits.
  3. Log every failure and retry it once.
- **Output:** `data/raw/decisions/`, `scrape_log.csv`.
- **Done when:** every listed G.R. number is either fetched or logged as failed, and coverage is reported.

### P1.4 Parse, deduplicate and segment the decisions

- **Do:**
  1. Deduplicate by G.R. number.
  2. Extract the date, the division or en banc, the ponente and the caption.
  3. Segment into facts, issues and ruling using heading cues. Where cues are missing, fall back to fixed-size passages.
- **Output:** `decisions.jsonl` (one line per passage).
- **Done when:** the fallback rate is reported, and 20 random decisions have been checked by eye for correct segment boundaries.

### P1.5 Tag the decisions and build citation links

- **Do:**
  1. Find statute citations with a regex and link each decision to the articles it cites.
  2. Compute the civil-relevance score.
  3. Write the citation graph.
- **Output:** tags inside `decisions.jsonl`, `citation_graph.json`.
- **Done when:** 30 random links have been checked by hand and the share that were correct is recorded.
- **Why:** relevant cases align on the articles they apply (Xu et al., 2025).

### P1.6 Build the indexes

- **Do:**
  1. Build BM25 over all units.
  2. Embed all units with bge-m3 on the Colab G4, store them in FAISS, and save to Drive.
  3. Run the automatic known-item check (Build specs: *Known-item index check*). It draws 8 units from each stratum (each Code book, each special law, each decision segment) with the project seed. BM25 searches each one with its first 12 words; the dense index searches with its whole text, and with its first 12 words as a diagnostic. Record the results.
- **Output:** `index/bm25_v1/`, `index/dense_v1/`, `docs/cards/sanity_queries_v1.md`.
- **Done when:** index sizes equal unit counts, BM25 ranks every sampled unit in its own top 5 from its first 12 words, and the dense index ranks every sampled unit first from its whole text (all by `cite_id`).
- **Why:** the question set is fully synthetic, with no hand-written questions (Design: *Question set and gold labels*). The check needs none.

### P1.7 Write the corpus data card

- **Do:** record counts by source, tag and year; the versions and hashes; the fallback rate; and known gaps.
- **Output:** `docs/cards/corpus_card_v1.md`.
- **Done when:** all three members have reviewed it.

**Gate G1**

- [ ] Statutes parsed, with the golden tests passing.
- [ ] Decisions scraped, segmented and tagged, with coverage and fallback rates reported.
- [ ] Indexes built, and the known-item check recorded.
- [ ] Corpus data card v1 reviewed.
- [ ] Tag `gate-P1`.

## P2 · Build the question set

P2 produces the bilingual question set, its splits and the test answer key. Every question is generated in two stages, checked automatically, then reviewed by people; none is hand-written. P2 runs in two batches: the first 50 seeds qualify the two question writers and test the prompts, checks and band cut-offs (P2.4a, gate G2a); the other 450 are generated only after that gate passes. Lead: Questions lead. Design reference: *Question set and gold labels*.

In practice, P2 runs in one shared sheet: notebook cells fill columns, and people fill review columns with dropdowns.

### P2.1 Plan the generation sample

- **Do:**
  1. Build three pools from the corpus:
     - L1: single in-force articles
     - L2: article pairs linked by a cross-reference or an exception
     - L3: article + decision pairs from the citation graph
  2. Draw about 500 seeds by quota (240 train, 60 dev, 200 test after P2.5): about a third per level; spread across Code books; a mix of personas and question types; a target code-switch band for each Filipino version, about a third per band.
  3. Mark a stratified 50 as the first batch, and assign each seed a writer (GLM 5.2 or MiniMax M3), alternating within level × band × Code book.
  4. Plan about 5% out-of-scope seeds, each with a topic outside the corpus (labour, tax, criminal penalties), split across the writers.
  5. Use the fixed random seed, and write each seed as a row in the question sheet.
- **Output:** `generation_plan_v1.csv`; the sheet's questions tab.
- **Done when:** every quota is met, or each shortfall is noted.

### P2.2 Stage A: provision to situation

- **Do:**
  1. For each seed, its assigned writer reads the source units and writes a lay situation, the legal issue, and draft answer points. The writers' families (Z.ai, MiniMax) play no other role in the study.
  2. Give it the article's banned-terms list (its most distinctive words, extracted automatically) and forbid them.
  3. For out-of-scope seeds, it gets the outside topic instead of a provision.
  4. Log every prompt and output.
- **Output:** the situation, issue and answer-point columns; `prompts/qgen_a_v1.txt`.
- **Done when:** every seed has all three.

### P2.3 Stage B: situation to questions

- **Do:** a separate call sees only the situation, persona, question type and target band, never the provision. It writes the English question, then, in another call, the Filipino one at the target band. Log both.
- **Output:** the English and Filipino columns; `prompts/qgen_b_v1.txt`.
- **Done when:** every seed has both questions.
- **Why:** Stage B cannot copy wording it never saw (Zheng et al., 2025).

### P2.4 Run the automatic checks

- **Do:**
  1. Run the six checks: banned terms, necessity (L2/L3), answerability, near-duplicate, language ID, band match. LLM-based checks are run by the other writer, so no writer passes its own seeds.
  2. Record ROUGE-L overlap for every question and flag the top 10%.
  3. For out-of-scope seeds, retrieve with R1 and flag the top results for a reviewer.
  4. Regenerate, relabel (an L2/L3 seed failing necessity becomes L1) or drop each failure. Rerun the checks on changed rows.
- **Output:** check columns and a status column; `check_report_v1.md` (pass rates per check).
- **Done when:** every remaining seed shows PASS.

### P2.4a First-batch check (gate G2a)

- **Do:**
  1. Generate, then check, the first batch only (50 seeds, `spec.batch = 1`, half per writer), with P2.2–P2.4. LLM checks run with `--checker all`, so each writer also checks its own seeds for the record.
  2. Rate every first-batch seed blind: two of the three members each, in their own `rate_<initials>` tab (writer hidden, rows shuffled), logging minutes per seed. The third member settles any disagreement on a reject.
  3. Run `lexroute questions report --by writer` and apply the writer rule (Design, *How the models are chosen*, MS2): a writer is used if it clears all five bars.
     - Both clear: they write the remaining seeds half each.
     - One clears: it writes the rest, and it rewrites the other writer's first-batch seeds.
     - Neither: revise the Stage A and B prompts once (new `_v2` files), rerun on 20 new seeds, and the team decides.
  4. Check the band cut-offs: if each writer hits every band within two tries and no band is nearly empty, keep 0.10 and 0.30. Otherwise adjust once and record why.
  5. Fix any bug the batch shows. If a fix changes data already written, regenerate into a new questions version (`v1b`); never edit a version in place.
- **Output:** `docs/cards/writer_check_v1.md`; the first-batch section of `check_report_v1.md`; a run report.
- **Done when:** the writer decision and the band decision are recorded, and gate G2a is ticked.
- **Why:** this replaces the separate M0 question run (dropped 2026-11-06). The writers, prompts, checks and cut-offs are confirmed on 50 seeds before the other 450 are made.

**Gate G2a (first batch)**

- [ ] 50 first-batch seeds generated, checked by both writers, and rated blind by two members each.
- [ ] Writer decision recorded by the MS2 rule.
- [ ] Band cut-offs confirmed or adjusted once, with the reason.
- [ ] Every bug found is fixed, with a new prompt or data version where needed.

### P2.5 Assign the splits

- **Do:**
  1. Group seeds by primary source article, so every seed built on one article lands in the same split.
  2. Keep both language versions of a seed together.
  3. Assign about 240 / 60 / 200 seeds to train / dev / test, stratified by level, code-switch band and writer. Spread out-of-scope seeds across all three. First-batch seeds are split like the rest.
- **Output:** a split column in the sheet.
- **Done when:** the counts are met and no primary article appears in two splits.

### P2.6 Human review

- **Do:**
  1. Review every test seed, plus a random 20% of train and dev seeds. If the sample's rejection rate is high, review them all. First-batch seeds keep their P2.4a ratings; log minutes per seed as there.
  2. For each pair, judge naturalness (pass, fix or reject) and pair equivalence (yes or no). Edit the Filipino directly when it is close.
  3. Look at every top-10% overlap item.
  4. Confirm out-of-scope seeds: nothing in the corpus governs them.
  5. Regenerate rejected test seeds from the same primary article, then rerun the checks on every edited or regenerated row.
- **Output:** the review columns.
- **Done when:** every test seed passes both judgments.
- **Why:** native speakers catch translationese that checks cannot (Montalan et al., 2025).

### P2.7 Seal the splits

- **Do:**
  1. Export `train_v1.jsonl`, `dev_v1.jsonl` and `test_v1.jsonl`, and hash the test file.
  2. Write `questions_card_v1.md`:
     - counts per split × level × band × Code book
     - check pass rates and review rejection rates, per writer
     - the overlap distribution
     - model and prompt versions
     - the share of test gold articles that also appear in train gold
- **Output:** the three split files and the data card.
- **Done when:** the integrity tests pass: no seed or primary article in two splits, both language versions present, every gold ID exists in the corpus.

### P2.8 Validate the test split's statute gold

- **Do:**
  1. **Calibration round:** both annotators and the lawyer label the same 10 test seeds and settle their differences. Update the guidelines to v2.
  2. Both annotators label a shared 20% of test seeds. Compute κ.
  3. Split the rest between them. The lawyer resolves every disagreement and spot-checks 10% of the single-annotated seeds.
- **Output:** `test_gold_statutes_v1.jsonl`, `agreement_report.md`, `guidelines_v2.md`.
- **Done when:** κ is reported and no disagreement is left open.

### P2.9 Write the test reference answers and rubric points

- **Do:** start from Stage A's draft answer points and update them to the validated gold. The group writes a short reference answer, the law students review both, and the lawyer signs them off.
- **Output:** `test_reference_answers_v1.jsonl` (answer + rubric points).
- **Done when:** every test seed has a signed-off answer and rubric.

**Gate G2**

- [ ] Every seed generated in two stages, with prompts and outputs logged.
- [ ] Every seed passes the six checks, and the check report is written.
- [ ] Splits assigned by primary article; every test seed and 20% of train/dev reviewed.
- [ ] Splits sealed, test hash recorded, integrity tests passing.
- [ ] Test gold validated with κ; reference answers and rubric points signed off.
- [ ] Tag `gate-P2`.

## P3 · Build the pipeline

P3 builds every online stage plus the scoring code, each with its tests, so that any condition runs from one command and one config. P3 is built against the fixture corpus with a stub LLM; P3.9 is its first real run, on v1. Lead: Pipeline lead. Design reference: *The online path*. Test cases and coverage targets are in the Testing tab.

### P3.1 Query features

- **Do:** write the code-switch counting rules (affixed English stems, names, numbers, legal terms) into CONVENTIONS.md, then implement language ID, the code-switch ratio, the complexity features and the probe features. Write Filipino tokenization fixtures: *i-evict*, *nag-file*, *nang/ng*, enclitics.
- **Output:** `features.py` and its tests.
- **Done when:** the tests pass, including the Filipino fixtures.

### P3.2 Route R1: single-step hybrid

- **Do:** BM25 + dense retrieval, fused with RRF. Add a reranker switch in the config, off by default.
- **Output:** `routes/r1.py` and its integration tests on the fixture corpus.
- **Done when:** the fixture questions retrieve their expected units.

### P3.3 Route R2: cross-lingual bridge

- **Do:** write the rewrite prompt (v1), add a HyDE switch, retrieve on all inputs, and fuse.
- **Output:** `routes/r2.py`, `prompts/rewrite_v1.txt`, tests.
- **Done when:** a test confirms that no generated text ever reaches the generator's context.

### P3.4 Route R3: multi-step with citation links

- **Do:** write the decomposition prompt (at most three sub-questions), retrieve per sub-question, follow one hop of links, and add an iteration cap in the config.
- **Output:** `routes/r3.py`, `prompts/decompose_v1.txt`, tests.
- **Done when:** tests confirm the sub-question limit, the one-hop limit and the iteration cap.

### P3.5 Context assembly and abstention

- **Do:** fuse, deduplicate, apply the budget, order strongest first, label each unit with its ID, type and validity, and abstain below the threshold.
- **Output:** `assemble.py` and its unit tests.
- **Done when:** the unit tests pass at the 95% coverage target.

### P3.6 Generator wrapper

- **Do:**
  1. Put one interface over two backends: vLLM for open models, provider SDKs for API models.
  2. Write the prompt contract (v1).
  3. Support the `thinking`, `decoding`, `max_output_tokens` and `aux_thinking` settings (Build specs, *Configs and defaults*), and refuse a model whose family breaks the role-family rule.
  4. Checkpoint and resume after every question.
  5. Log one line per call: route, unit IDs, tokens (thinking separately), latency, the GPU name or API model ID, and the provider.
- **Output:** `generate.py`, `prompts/answer_v1.txt`, tests with a stub LLM.
- **Done when:** a killed run resumes with no missing or duplicated questions.

### P3.7 Scoring code

- **Do:**
  - retrieval metrics (Recall@k, nDCG@k, MRR)
  - a citation checker: the unit exists, is in force, and was retrieved; support is checked later in P7
  - answer-language fidelity
  - a cost tally
- **Output:** `eval/` and its unit tests, using hand-computed cases.
- **Done when:** the tests pass at the 95% coverage target.
- **Why:** a silent bug here changes the conclusions.

### P3.8 Rule router and condition configs

- **Do:**
  1. Write the rule router (C5): language plus a length and connective rule.
  2. Write the configs `c0.yaml` to `c5.yaml`.
  3. Make one run command that takes a config and a split, adds a registry row, and writes the log.
- **Output:** `router.py` (rules), `configs/`, the run command.
- **Done when:** every config runs from the one command.

### P3.9 Smoke run

- **Do:**
  1. Run 10 dev questions through each config on the v1 corpus with Gemma 4 31B.
  2. Run the same 10 through C2 with SEA-LION v4.5 and Qwen 3.6 27B, each with thinking on and off.
  3. Record tokens (thinking separately), G4-seconds per question, and any answer that loops or hits the cap.
- **Output:** smoke logs, with their registry rows; a measurements section in `pilot_report.md` that sets the budget for P4–P6.
- **Done when:** every log passes the schema check, and every answering model loads and follows the answer contract.
- **Why:** this is the first real run of the pipeline code, replacing the dropped M0 run (2026-11-06).

**Gate G3**

- [ ] Unit and integration tests pass in CI.
- [ ] Coverage targets met for `eval/` and `assemble.py`.
- [ ] Configs C0–C5 run from one command.
- [ ] Smoke run complete, with logs passing the schema check.
- [ ] Tag `gate-P3`.

## P4 · Pilots and freeze

P4 picks every open component on the dev split, then freezes them all in one config. Order matters: retrieval choices first, then the generator and the judge, which share one round of answers (P4.3–P4.4). Every rule is fixed in Design (*How the models are chosen*) before the pilot runs. Lead: Pipeline lead.

### P4.1 Embedder pilot

- **Do:**
  1. Compare bge-m3 with one or two other multilingual embedders on dev, using Recall@k and nDCG@k against statute gold, by language.
  2. If another model wins, rebuild the dense index (repeat P1.6 as `dense_v2`).
- **Output:** an embedder table in `pilot_report.md`.
- **Done when:** one embedder is chosen and its index version is recorded.
- **Why:** no embedder wins every task (Muennighoff et al., 2023).

### P4.2 Retrieval settings

- **Do:** on dev, compare:
  - R2 with the rewrite alone vs rewrite + HyDE
  - the reranker on vs off
  - two or three context budgets
  - R3 hop and iteration caps

  Choose by retrieval metrics and cost. R2 and R3 use Gemma 4 31B, the default main model, for rewriting and decomposing. If P4.3 picks another main model, rerun the R2 and R3 rows with it (retrieval metrics only, no human work).
- **Output:** a settings table in the pilot report.
- **Done when:** each setting has one chosen value.

### P4.3 Generator pilot

P4.3 and P4.4 run as one round on the same answers. The answering models and the judge models come from different families, so one set of answers and one set of human grades can choose both. Order: generate (P4.3 step 1), choose the judge (P4.4), then rank the answering models with that judge (P4.3 steps 2–4).

- **Do:**
  1. Run every dev question under R1 (C2) with six arms: Gemma 4 31B, SEA-LION v4.5 27B and Qwen 3.6 27B, each with thinking on and off, at temperature 0. Also run Gemini 3.8 Flash as a reference (hosted; measured, never chosen). Every judge candidate scores every answer.
  2. Apply the gates to each arm: Filipino questions answered in Filipino ≥ 95%; answers citing an ID not in their context ≤ 2%; cut off or looping ≤ 2%.
  3. Apply the rule (Build specs, *Pilot decision rules*):
     - **Decoding:** keep temperature 0 if ≤ 2% of answers loop or hit the cap; otherwise rerun with the model card's sampling and a fixed seed per question, and apply the rule to those answers.
     - **Main pipeline:** Gemma 4 31B, unless another model's best arm beats Gemma's best arm by more than 5 points of in-scope correctness.
     - **Thinking:** off for every pipeline, unless on beats off by more than 5 points for the main model. If on, set the token cap from the measured thinking lengths.
     - **Reference:** if Gemini 3.8 Flash beats the chosen arm by more than 10 points, stop: the team reconsiders a closed-model replication. Otherwise record the gap for the limitations.
  4. Measure C1's English − Filipino gap on dev with the main model (one extra C1 run). If it is smaller than the change the 200-seed test can detect (about 9–12 points), H3 will be pre-registered as an estimate (P6.1).
  5. Pin each answering model's weights revision in `configs/models.yaml`.
- **Output:** a generator table in the pilot report: every arm's gates, correctness by language, tokens and G4-seconds per answer, and the decision each rule gives.
- **Done when:** the main pipeline, the thinking mode, the decoding and H3's status are recorded, each by its rule.
- **Why:** leaderboard rankings don't transfer to every task (Miranda et al., 2025), and pilots this small are noisy, so the leaderboard's default holds unless it is clearly beaten.

### P4.4 Judge pilot (correctness and relevance labels)

- **Do:**
  1. **Calibration set:** draw 120 P4.3 answers, 40 dev questions × 3 of the six arms, stratified by language, code-switch band, level and arm (no Gemini answers). The law students grade them with the rubric in the `grading` tab, blind to the arm. Both grade a shared 30; the rest are split. Before grading, both grade the same 10 and settle their differences.
  2. If the students agree at κ < 0.60, fix the grading guide and regrade before choosing any judge.
  3. Score the calibration set with seven setups: Muse Glimmer 30B, gpt-oss-120b and DeepSeek V4 Pro, each alone; each pair (correct only if both say so); all three by majority. Judges run with thinking on.
  4. A setup passes at κ ≥ 0.70 with the settled human grade overall, ≥ 0.60 on Filipino answers, and Filipino κ no more than 0.10 below English κ. Pick the cheapest passing setup (ties within ₱500 go to the higher κ). If none passes, revise the judge prompt once (`judge_v2`); if still none, the team decides and the thesis reports it.
  5. **Relevance labels:** draw 200 (question, decision passage) pairs from the P4.2 dev pools, stratified by language. Both students label all 200; the local judge models label them with `relevance_v1.txt`. A model labels the test pools at P7.2 if its κ with the settled label is at least the students' κ minus 0.05 and it finds ≥ 80% of the passages the students called relevant.
- **Output:** the calibration set, a judge table and a relevance-label table in the pilot report.
- **Done when:** one judge setup clears the bar and is pinned, and the relevance-label decision is recorded.
- **Why:** LLM judges lean high in lower-resource languages (Hada et al., 2024) and favor their own family (Panickssery et al., 2024). Panels of judges from different families can match a single strong judge (Verga et al., 2024). LLM relevance labels can match human ones (Thomas et al., 2024; Upadhyay et al., 2024), but only a check on our data shows whether they do here.

### P4.5 Abstention threshold

- **Do:** on dev, sweep the threshold over the in-scope and out-of-scope questions. Pick the value that catches most out-of-scope questions without refusing answerable ones.
- **Output:** a threshold table in the pilot report.
- **Done when:** one threshold is chosen.

### P4.6 Freeze config v1

- **Do:** write every chosen value into `configs/frozen_v1.yaml`, pin every model revision in `configs/models.yaml`, finish the pilot report, and tag the commit.
- **Output:** `frozen_v1.yaml`, `pilot_report.md`.
- **Done when:** all three members sign off.

**Gate G4**

- [ ] Embedder, retrieval settings, generator, judge and abstention threshold are all chosen on dev only.
- [ ] The role-family check passes, and every model is pinned.
- [ ] The judge setup clears the pre-set agreement bar, and the relevance-label decision is recorded.
- [ ] The main pipeline, thinking mode, decoding and H3's status are recorded by their rules.
- [ ] The pilot report is complete.
- [ ] Tag `gate-P4`.

## P5 · Train the router

P5 teaches the router which route each kind of question needs, using only the train split, then tunes its confidence threshold on dev and freezes it. Lead: Pipeline lead. Design reference: *The online path → Router*.

### P5.1 Run every route on the train split

- **Do:** with `frozen_v1.yaml` (the main pipeline), run R1, R2 and R3 on every train question, and log each one in the registry. The other two pipelines reuse the router trained here.
- **Output:** three train logs, one per route.
- **Done when:** every train question has an answer from all three routes.

### P5.2 Score the outcomes and assign silver labels

- **Do:**
  1. For each question and route, record whether retrieval hit a gold unit and whether the judge marks the answer correct.
  2. Label each question with the cheapest route that does both.
  3. Where no route does both, fall back to the question's complexity level: simple goes to R1 (English) or R2 (Filipino), and complex goes to R3.
  4. Record how many labels used the fallback.
- **Output:** `silver_labels_v1.csv`, with the label distribution.
- **Done when:** every train question has a label.
- **Why:** automatic labels from model outcomes, with a fallback, follow Jeong et al. (2024).

### P5.3 Train the C6 and C7 routers

- **Do:**
  1. Build two feature sets: complexity only (C6), and complexity + language (C7).
  2. Compare logistic regression with a random forest using 5-fold cross-validation, grouped by seed so both language versions stay in one fold.
  3. Keep the better model type for each router.
- **Output:** `router_c6_v1`, `router_c7_v1`, and a cross-validation table.
- **Done when:** both routers are trained and their CV accuracy is recorded.
- **Why:** light feature-based routers match costly LLM-based ones (Marina et al., 2025).

### P5.4 Tune the threshold τ on dev

- **Do:**
  1. Write the selection rule *before* the sweep, e.g. "highest dev correctness whose cost stays within the margin".
  2. Sweep τ on dev and apply the rule.
- **Output:** a τ table, with the chosen value.
- **Done when:** τ is set by the pre-written rule.

### P5.5 Freeze the routers

- **Do:** save the router files with their hashes, write `c6.yaml` and `c7.yaml`, and tag the commit.
- **Output:** frozen router files and configs.
- **Done when:** both routers run from the one command on a smoke sample.

**Gate G5**

- [ ] Silver labels done, with the fallback share reported.
- [ ] C6 and C7 trained with grouped cross-validation.
- [ ] τ chosen by the pre-written rule, on dev only.
- [ ] Routers and configs frozen.
- [ ] Tag `gate-P5`.

## P6 · Pre-register and run the test

P6 locks the analysis plan in writing, proves the pipeline is sound on dev, then runs the test split once. This is the first time anything reads the test split. Lead: Pipeline lead, with all three signing the pre-registration.

### P6.1 Write and lock the pre-registration

- **Do:** write `prereg.md`, then commit and tag it *before* any test run. It holds:
  - hypotheses H1–H5, and the comparison each one uses
  - conditions C0–C8 and the frozen config versions
  - every metric and how it is computed
  - the thresholds: cost margin, minimum correctness gain, judge-agreement bar, code-switch band cut-offs
  - the three pipelines and which one is main; the frozen judge setup; the human grading sample (10% of test seeds, every answer)
  - the smallest difference each hypothesis can detect at 200 test seeds, and whether H3 is a test or an estimate (P4.3)
  - the secondary analyses: H1–H4 on the other two pipelines, and the regional-tuning gap (SEA-LION v4.5 vs Qwen 3.6 27B)
  - the statistical tests and the Holm correction
  - exclusion rules: a run that fails a validity check is fixed and rerun, never silently dropped
- **Output:** `prereg.md`, tagged `prereg-v1`.
- **Done when:** all three members have signed it.
- **Why:** a written plan stops results from steering the analysis. Magesh et al. (2025) pre-registered their legal-AI evaluation for the same reason.

### P6.2 Run the validity checks on dev

- **Do:**
  1. **Oracle context:** feed the gold units directly. Citation precision should approach its ceiling.
  2. **Random context:** feed random units. Correctness should fall to roughly closed-book level.
  3. **Determinism:** rerun 20 questions. Outputs should match, or the variance gets recorded.
- **Output:** `validity_report.md`.
- **Done when:** all three checks behave as expected, or the cause is found and fixed.
- **Why:** these separate retrieval problems from prompt or judge problems (Testing tab).

### P6.3 Run the test

- **Do:**
  1. Run C0–C7 on `test_v1` for each of the three pipelines, on one serving setup, within one short window.
  2. Rerun a stratified 25% of test seeds through C0–C7 with the main pipeline (`--sample-seeds 0.25`), to measure run-to-run variation. The first run is the one analysed.
  3. Give every run a registry row before it starts, and keep checkpointing on.
  4. Save every raw response.
- **Output:** one raw log per condition per question set.
- **Done when:** every condition has answered every test question.

### P6.4 Check the runs

- **Do:** confirm completeness (every question × condition present, no duplicates), that every run logged the same GPU type or API version, and that the test-file hash matches the data card.
- **Output:** a run-check section in `validity_report.md`.
- **Done when:** every check passes, or the affected runs are rerun and noted.

**Gate G6**

- [ ] Pre-registration signed and tagged before any test run.
- [ ] Dev validity checks passed.
- [ ] C0–C7 complete on the test split.
- [ ] Run checks passed, and the test hash matches.
- [ ] Tag `gate-P6`.

## P7 · Annotate and score

P7 turns the raw test logs into every number the analysis needs. Retrieval is scored against human relevance judgments, and answers against a judge checked and corrected by human grades. All scoring reads the raw logs, so any step can be rerun. Lead: Questions lead (annotation) and Pipeline lead (scoring).

### P7.1 Build the decision pools

- **Do:** for each test question, collect the top 10 units from every condition, deduplicate them, and export them for the annotators.
- **Output:** `pools_v1.jsonl`.
- **Done when:** every test question has its pool.
- **Why:** judging pooled candidates is standard when exhaustive judging is infeasible (Voorhees and Harman, 2005).

### P7.2 Judge the relevance of pooled decisions

- **Do:**
  1. If the P4.4 relevance check passed, the chosen model labels every pooled unit with `relevance_v1.txt`. The annotators then judge a stratified 20% sample, with a shared part for κ, and the model–human agreement is reported. Otherwise:
  2. Both annotators judge a shared 20% of the pools, giving κ, and split the rest between them.
  3. Either way, the lawyer resolves the human disagreements.

  Unjudged units count as not relevant.
- **Output:** `qrels_v1.jsonl` (statute gold plus decision judgments), and an updated `agreement_report.md`.
- **Done when:** κ is reported and every pool is judged.

### P7.3 Retrieval metrics

- **Do:** compute Recall@k, nDCG@k and MRR per condition, per language and per code-switch band.
- **Output:** `scores/retrieval_v1.csv`.
- **Done when:** the metric code's unit tests pass on this version.

### P7.4 Citation checks

- **Do:**
  1. Run the automatic checks: each cited unit exists, is in force, and was in the retrieved context.
  2. Have the judge check whether each cited unit supports its claim (ALCE-style; Gao et al., 2023).
  3. Hand-check a sample of those support calls.
- **Output:** `scores/citations_v1.csv`.
- **Done when:** every answer has citation precision, recall and validity.

### P7.5 Human grading sample

- **Do:**
  1. Draw a stratified 10% of test seeds, by level, code-switch band and writer.
  2. Annotators grade every answer for those seeds (all conditions, both languages, all three pipelines) with the rubric, in a shuffled order, **blind to condition and pipeline**.
- **Output:** `human_grades_v1.csv`.
- **Done when:** the whole sample is graded.

### P7.6 Judge scoring and correction

- **Do:**
  1. The frozen judge setup scores every answer for correctness; its best single local judge scores faithfulness and relevance (RAGAs metrics).
  2. Report judge–human agreement on the P7.5 sample.
  3. Apply prediction-powered inference with that sample to correct the estimates.
- **Output:** `scores/answers_v1.csv`, `judge_agreement_v1.md`.
- **Done when:** corrected estimates exist for every condition.
- **Why:** Saad-Falcon et al. (2024); Hada et al. (2024).

### P7.7 Language, abstention and cost tables

- **Do:** compute answer-language fidelity, abstention accuracy on out-of-scope questions, and cost per question (pesos, GPU-seconds, tokens, LLM calls, retrieval operations, latency within one setup).
- **Output:** `scores/language_v1.csv`, `scores/abstention_v1.csv`, `scores/cost_v1.csv`.
- **Done when:** every condition has every table.

### P7.8 Derive the oracle (C8)

- **Do:** for each question, take the best of C2, C3 and C4: correct first, then cheapest. No new runs are needed.
- **Output:** the C8 rows in every score file.
- **Done when:** C8 appears in every table.

**Gate G7**

- [ ] Pools judged, with κ reported.
- [ ] Retrieval, citation, answer, language, abstention and cost scores all computed from the raw logs.
- [ ] Human sample graded blind, and judge agreement reported.
- [ ] C8 derived.
- [ ] Tag `gate-P7`.

## P8 · Analyze and write

P8 runs exactly the analyses the pre-registration promised, in the same order, and writes them up so that every number names the run that produced it. Lead: all three. Design reference: *What we test and how*.

### P8.1 Main comparisons (SO2, SO3: H1, H2)

- **Do:**
  1. Compare C7 with C1, C2, C3 and C4 on correctness, citation validity and Recall@k. Use McNemar's test or Wilcoxon signed-rank, paired bootstrap 95% CIs, and Holm correction.
  2. Compare cost per question against the pre-registered margin.
- **Output:** results tables 1–2, with the run IDs in each table note.
- **Done when:** every comparison in `prereg.md` has a result.

### P8.2 Router analysis (SO1, SO3: H4)

- **Do:**
  - C7 vs C6 on the Filipino questions
  - C7 vs C5
  - the router's confusion matrix against oracle labels
  - the headroom: C8 minus C7
- **Output:** results table 3, and a confusion-matrix figure.
- **Done when:** H4 has a result, and the headroom is reported.

### P8.3 Language gap (SO4: H3)

- **Do:** compute the English − Filipino gap for each condition. Test whether C7's gap is smaller than C1's and C3's, by difference-in-differences bootstrapped over seeds.
- **Output:** results table 4, and a gap figure.
- **Done when:** H3 has a result with its CI. If P6.1 pre-registered H3 as an estimate, it is reported as an estimate, with no pass/fail.

### P8.4 Code-switching (SO4: H5, exploratory)

- **Do:**
  1. Fit the mixed-effects logistic model: correct \~ condition × language + condition × code-switch band + (1 | seed).
  2. Tabulate C7's route choices by code-switch band.
- **Output:** results table 5.
- **Done when:** the model and the route table are reported, and the analysis is labelled exploratory.

### P8.4a Secondary analyses: replication and regional tuning

- **Do:**
  1. Repeat the H1–H4 comparisons on the two other pipelines (they reuse the main pipeline's frozen router).
  2. Estimate the English − Filipino gap under SEA-LION v4.5 and under Qwen 3.6 27B in each condition, and their difference, with bootstrap CIs.
- **Output:** results table 5a.
- **Done when:** both are reported and labelled secondary; the regional gap is an estimate, not a test.

### P8.5 Robustness checks

- **Do:** repeat the P8.1 and P8.3 tables on two subsets of the test split:
  - the half of test seeds with the lowest word overlap with their source
  - the seeds that passed human review without edits
  - each question writer's half
- **Output:** results table 6.
- **Done when:** the paper states whether the main conclusions hold on both subsets.
- **Why:** with synthetic questions only, this shows that lexical echo and awkward phrasing did not produce the results.

### P8.6 Error analysis

- **Do:** sample about 50 of C7's failures and label each one's cause:
  - retrieval miss
  - wrong route
  - unfaithful answer
  - wrong language
  - invalid citation
  - should have abstained

  The diagnosis follows RAGChecker's component view (Ru et al., 2024).
- **Output:** an error table, with two or three worked examples.
- **Done when:** every sampled failure has a label.

### P8.7 Write up

- **Do:**
  1. Map every results table to its row in the objective → test matrix.
  2. State the limitations: synthetic questions, untracked doctrine changes, and a single date window.
  3. Report any departure from `prereg.md` openly.
- **Output:** the results and discussion chapters.
- **Done when:** the reproduction check in the Testing tab passes on every table.

**Gate G8 (final)**

- [ ] Every pre-registered analysis is reported, including null results.
- [ ] The robustness checks are reported.
- [ ] Every table names its run IDs and can be regenerated from the registry.
- [ ] Tag `gate-P8`.
