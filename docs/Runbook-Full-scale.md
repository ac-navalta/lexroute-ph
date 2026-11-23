# Runbook · Full scale

The complete study, P0 to P8, in **two passes through the same steps** (decided 2026-11-06):

- **M0 scale:** a small pass on the v0 corpus (v0c). About 50 seeds, a C0–C5 run with the three generators, and dry runs of scoring and the judge check. It qualifies the writers, proves the code on real data, and measures the numbers that size full scale. Its results are design evidence, never thesis results. Steps that differ at this scale say so in an **At M0 scale** line.
- **Full scale:** the study itself, on v1.

This is the only live runbook. The old M0 view (`Runbook-M0.md`) is kept as the record of how the v0 corpus was built.

**Order of work**

| # | Step | Scale | Notes |
| --- | --- | --- | --- |
| 1 | P0 | both | Mostly done; P0.4 (reviewers) and P0.5 (v1 sources) open |
| 2 | P1 | M0 | Done: v0c (2026-11-05) |
| 3 | P2.1–P2.4a | M0 | About 50 seeds on v0c; ends at gate G2a (writers, band cut-offs) |
| 4 | P3, then P3.9 | M0 | The smoke run on v0c |
| 5 | M0.1–M0.3 | M0 | The M0 run, scoring and dry runs, the report; ends at the M0 gate (budget, test size, decoding) |
| 6 | P1 | full | v1. Can run alongside 3–5 once the date window and the source terms are settled |
| 7 | P2 | full | M0 seeds carry over to train where their gold is unchanged (P2.5) |
| 8 | P3.9 | full | The smoke run again, on v1 |
| 9 | P4–P8 | full | |

Outputs are v0 at M0 scale and v1 onward at full scale, so the two never mix.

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
  - **Gate tags:** `gate-P0`, `gate-P1`, `gate-G2a`, `gate-M0`, `gate-P2`, and so on.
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

P1 turns raw statutes and decisions into versioned, searchable units with metadata, citation links and two indexes. **At M0 scale:** done. The v0 corpus (v0c, 2026-11-05) holds the Civil Code and one year of decisions, and is the corpus for the M0-scale pass. **At full scale,** v1 adds RA 9653, Rule 70 and the full date window. If the Civil Code units come out with the same hash, promote them from v0 to v1 and finish the validity check. Every output is v1. Lead: Data lead. Design reference: *The data layer*.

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
  5. **The lawyer's validity pass (added 2026-11-15; before full-scale P2.1).** The first pass leaves 2,000 of 2,270 articles `unverified`. The lawyer goes through the Code by Title and marks the Titles and articles that later laws repealed or replaced, each with the law that did it (the hand-made list of step 4, now with a named checker and date). Those articles leave the question pools. About 2–3 hours at Title level; the list is kept in `docs/cards/` with the corpus card.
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
- **Done when:** 30 random links have been checked by hand and the share that were correct is recorded, and 10 decisions have been read for the links the regex missed (review guide [RG-05](review-guides/RG-05-citation-links.md), added 2026-11-15; no such check was recorded for v0c).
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

P2 produces the bilingual question set, its splits and the test answer key. Every question is generated in two stages, checked automatically, then reviewed by people; none is hand-written. At M0 scale, about 50 seeds on v0c qualify the two question writers and test the prompts, checks and band cut-offs (P2.4a, gate G2a). Full-scale generation starts only after the M0 gate. Lead: Questions lead. Design reference: *Question set and gold labels*.

In practice, P2 runs in one shared sheet: notebook cells fill columns, and people fill review columns with dropdowns.

### P2.1 Plan the generation sample

- **Do:**
  1. Build three pools from the corpus:
     - L1: single in-force articles (after the lawyer's validity pass, P1.2 step 5: an article a later law superseded is not drawn)
     - L2: article pairs linked by a cross-reference or an exception
     - L3: article + decision pairs from the citation graph
  2. Draw seeds by quota: about a third per level; spread across Code books; a mix of personas and question types; a target code-switch band for each Filipino version, about a third per band. Full scale: enough for 240 train, 60 dev and the test size set at the M0 gate (150–200), counting the M0 seeds that carry over to train.
  3. Assign each seed a writer (GLM 5.2 or MiniMax M3, or only the one that passed G2a), alternating within level × band × Code book. **Before this step (decided 2026-11-13):** MiniMax M3 either has qualified on its own 20 seeds (prompt set v2, the five bars, checked by GLM), or the team records that it did not and GLM 5.2 writes every seed. Prompt set v3 for every full-scale seed (set v2 with the check prompt that shows no source IDs; Build specs, *Prompt sets*; changed 2026-11-15).
  4. Plan about 5% out-of-scope seeds, each with a topic outside the corpus, split across the writers; dev gets at least 10 of them (changed 2026-11-15: 5% of 60 is 3 seeds, too few to choose the abstention threshold on). **At M0 scale:** the five topics in Build specs (*Out-of-scope topics*), which nothing in v0c governs; v0c holds labour, tax and criminal decisions, so those topics are not used.
  5. Use the fixed random seed, and write each seed as a row in the question sheet.
- **At M0 scale:** 50 in-scope seeds plus 5 out-of-scope, from Books IV, III and II of v0c (`--version v0 --corpus v0c`), on the grid in Build specs (*M0 seed grid*: 17 / 17 / 16 by level, each level split across the three bands, writers alternating within each cell). If L3 pairs are scarce, take what exists and note the shortfall. Run sheet: [RS-04](runsheets/RS-04-questions-plan.md). **From 2026-11-10 the M0 questions are version `v0b`, with GLM 5.2 as the only writer** (MiniMax M3 could not be paid for; Design, *At M0 scale, one writer*): `lexroute questions reassign --from v0 --to v0b --writer glm-5.2` keeps GLM's 28 seeds and marks the other 27 to be written again; `v0` stays as it is. Run sheet: [RS-05b](runsheets/RS-05b-questions-v0b-one-writer.md).
- **Level mix:** a third per level in every split, at both scales. It is fixed now and is never changed because of which routes win (decided 2026-11-06).
- **Output:** `generation_plan_v1.csv` (`_v0` at M0 scale); the sheet's questions tab.
- **Done when:** every quota is met, or each shortfall is noted.

### P2.2 Stage A: provision to situation

- **Do:**
  1. For each seed, its assigned writer reads the source units and writes a lay situation, the legal issue, and draft answer points. The writers' families (Z.ai, MiniMax) play no other role in the study.
  2. Give it the article's banned-terms list (its most distinctive words, extracted automatically) and forbid them.
  3. For out-of-scope seeds, it gets the outside topic instead of a provision.
  4. Log every prompt and output.
- **Output:** the situation, issue and answer-point columns (from prompt set `v2`, also `ask` and `key_facts`); `prompts/qgen_a_v1.txt`, `qgen_a_v2.txt`.
- **At M0 scale:** run sheet [RS-05](runsheets/RS-05-questions-stage-ab.md) (Stage A and B, on a laptop) for `v0`; from 2026-11-10, [RS-05b](runsheets/RS-05b-questions-v0b-one-writer.md) for `v0b`.
- **Done when:** every seed has all three.

### P2.3 Stage B: situation to questions

- **Do:** a separate call sees only the situation, persona, question type and target band, never the provision. It writes the English question, then, in another call, the Filipino one at the target band. Log both. From prompt set `v2`, both calls also receive Stage A's brief (`ask`, `key_facts`), so the two versions ask the same thing.
- **Output:** the English and Filipino columns; `prompts/qgen_b_en_v1.txt`, `qgen_b_fil_v1.txt` (set `v2`: the `_v2` files).
- **Done when:** every seed has both questions.
- **Why:** Stage B cannot copy wording it never saw (Zheng et al., 2025).

### P2.4 Run the automatic checks

- **Do:**
  1. Run the six checks: banned terms, necessity (L2/L3), answerability, near-duplicate, language ID, band match. LLM-based checks are run by the other writer, so no writer passes its own seeds.
  2. Record ROUGE-L overlap for every question and flag the top 10%.
  3. For out-of-scope seeds, retrieve with R1 and flag the top results for a reviewer.
  4. Regenerate, relabel (an L2/L3 seed failing necessity becomes L1) or drop each failure. Rerun the checks on changed rows.
  5. **Replace what was lost (full scale; added 2026-11-15).** The check report lists what became of each planned level and band. For every dropped or relabelled seed, plan a new seed in the same level × band × book cell and take it through P2.2–P2.4, so each level keeps its third. The losses are still reported.
- **Output:** check columns and a status column; `check_report_v1.md` (pass rates per check).
- **At M0 scale:** run sheet [RS-06](runsheets/RS-06-questions-check.md) (on Colab). `v0b` has one writer, so the check runs with `--checker own`: GLM 5.2 gives the verdict on its own seeds (a stated limitation; decided 2026-11-10).
- **Done when:** every remaining seed shows PASS.

### P2.4a Writer and band check (gate G2a)

- **At M0 scale only.** This step runs on the M0-scale seeds; full scale skips it.
- **Do:**
  1. Generate and check the M0-scale seeds (about 50 plus about 5 out-of-scope, on v0c, half per writer) with P2.1–P2.4. LLM checks run with `--checker all`, so each writer also checks its own seeds for the record. **From 2026-11-10 (`v0b`):** GLM 5.2 writes every seed and the checks run with `--checker own`.
  2. Rate every seed blind: two of the three members each, in their own `rate_<initials>` tab (writer hidden, rows shuffled), logging minutes per seed. The third member settles any disagreement on a reject or on equivalence, in their own tab, so they stay blind too (review guide [RG-03](review-guides/RG-03-blind-rating.md)).
  3. Run `lexroute questions report --version v0b --by writer` and apply the writer rule (Design, *How the models are chosen*, MS2): a writer is used if it clears all five bars. With one writer, only the first and third outcomes below apply; MiniMax M3 is not decided here and must clear the same bars on its own seeds before it writes any full-scale seed.
     - Both clear: they write the full-scale seeds half each.
     - One clears: it writes all full-scale seeds, and it rewrites the other writer's M0 seeds.
     - Neither: revise the Stage A and B prompts once (new `_v2` files), rerun on 20 new seeds, and the team decides.
     - **`v0b` (2026-11-11, RS-08): GLM 5.2 missed two bars**, first-try pass (53%) and equivalence (64%). Revision: prompt set `v2` (Build specs, *Prompt set v2*). Stage A also writes a brief, `ask` and `key_facts`, that both Stage B calls receive. The banned terms keep only legal words and multi-word terms. L3 passages that quote their article are left out, and Stage A must give an L3 point on how the court applied the rule. The rerun is questions `v0d`: 20 new seeds (`questions plan --after v0b --prompts v2`), through P2.2–P2.4 and steps 2–3 again, rated with RG-03, on the same five bars. The team then decides; there is no second revision.
     - **`v0d` (2026-11-13, RS-08): GLM 5.2 with prompt set v2 clears all five bars:** first-try pass 75%, tries 1.21, band 100%, rejected EN 5% / FIL 5%, equivalent 95% (strict 95%). **Team decision (2026-11-13): GLM 5.2 is qualified, and MiniMax M3 has until full-scale P2.1 starts to qualify** on its own 20 seeds with prompt set v2 and the same five bars, checked by GLM. If it qualifies, the two write the full-scale seeds half each and cross-check each other, as first planned. If not, GLM 5.2 writes them all (Design, *At M0 scale, one writer*).
  4. Check the band cut-offs: if each writer hits every band within two tries and no band is nearly empty, keep 0.10 and 0.30. Otherwise adjust once and record why. **`v0b` (2026-11-11): kept.** Every band was hit (95 / 79 / 88%) and none is nearly empty; the four mid misses split two above, two below. The rerun reports its band hits too, but the cut-offs are not adjusted again.
  5. Fix any bug the batch shows. If a fix changes data already written, regenerate into a new version (`v0b` of the questions); never edit a version in place.
- **Output:** `docs/cards/writer_check_v0b.md`; `check_report_v0b.md`; `questions_v0b.jsonl`; a run report. For the rerun, the same files for `v0d`.
- **Run sheets:** [RS-07](runsheets/RS-07-question-sheet.md) (the sheet and the rating tabs), review guide [RG-03](review-guides/RG-03-blind-rating.md) (the blind rating), [RS-08](runsheets/RS-08-ratings-and-writer-report.md) (the ratings and the writer report).
- **Done when:** the writer decision and the band decision are recorded, and gate G2a is ticked. With a rerun, the writer decision is the team's decision after it.
- **After the gate, before full-scale P2.1 (added 2026-11-15): the code-switch hand check.** `lexroute questions words --version v0d --n 50` writes 50 Filipino questions one word per row with the counter's tag. Two members each tag their own copy by hand (review guide [RG-04](review-guides/RG-04-code-switch-words.md)), and `--score` gives the counter's agreement with each. The numbers go into the M0 report and the thesis. The counter decides the bands, the router's `cs_ratio` and H5's variable, and nothing but fixture words had tested it.

**Gate G2a (M0-scale questions)**

- [x] About 50 M0-scale seeds generated, checked (by GLM 5.2 alone from 2026-11-10; planned: by both writers), and rated blind by two members each: `v0b` 55 seeds (39 PASS), `v0d` 20 seeds (19 PASS).
- [x] Writer decision recorded by the MS2 rule (`v0b`: two bars missed, 2026-11-11), and after the `v0d` rerun, the team's decision (2026-11-13: GLM 5.2 qualified; MiniMax M3 until full-scale P2.1).
- [x] Band cut-offs confirmed or adjusted once, with the reason (kept, 2026-11-11).
- [x] Every bug found is fixed, with a new prompt or data version where needed (prompt set v2 and questions `v0d`; the sheet guards; the check report's dropped-seed line).

### P2.5 Assign the splits

- **Do:**
  1. Group seeds by primary source article, so every seed built on one article lands in the same split.
  2. Keep both language versions of a seed together.
  3. Carry the M0 seeds over: an M0 seed joins train only if every one of its gold units exists in v1 with the same text (same hash); otherwise it is dropped (`lexroute questions carry --from v0 --to v1`). Any full-scale seed sharing a primary article with a carried seed also goes to train.
  4. Assign about 240 / 60 seeds to train / dev and the M0-gate test size (150–200) to test, stratified by level, code-switch band and writer. Spread out-of-scope seeds across all three, with at least 10 in dev.
- **Output:** a split column in the sheet.
- **Done when:** the counts are met and no primary article appears in two splits.

### P2.6 Human review

- **Do:**
  1. Review every test seed, plus a random 20% of train and dev seeds. If the sample's rejection rate is high, review them all. Carried M0 seeds keep their P2.4a ratings; log minutes per seed as there. **At M0 scale:** every seed is reviewed, by two raters (P2.4a).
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
  4. **For each L3 test seed (added 2026-11-15),** the lawyer marks whether a competent answer to the question needs the decision, or the article alone would do. The share is reported, and H1 is also given on the seeds marked "needs it" (Design, *Limits a reader should know*).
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
  1. Run 10 questions through each config with Gemma 4 31B.
  2. Run the same 10 through every config with SEA-LION v4.5 and Qwen 3.6 27B (thinking off, like Gemma).
  3. Record tokens (thinking separately), G4-seconds per question, and any answer that loops or hits the cap.
- **At M0 scale:** 10 M0 questions on v0c. **At full scale:** 10 dev questions on v1.
- **Output:** smoke logs, with their registry rows.
- **Done when:** every log passes the schema check, and every generator loads and follows the answer contract.

**Gate G3**

- [ ] Unit and integration tests pass in CI.
- [ ] Coverage targets met for `eval/` and `assemble.py`.
- [ ] Configs C0–C5 run from one command.
- [ ] Smoke run complete, with logs passing the schema check.
- [ ] Tag `gate-P3` (at M0 scale; the full-scale smoke run is recorded in the pilot report).

## M0 run, dry runs and gate (M0 scale only)

These steps exist only in the M0-scale pass. They run the pipeline once on the M0 questions, try the scoring and judging machinery on real answers, and measure what full scale needs. Nothing here chooses a model, and no number here is a thesis result.

### M0.1 Run C0–C5 on the M0 questions

- **Do:**
  1. Run C0–C5 on every M0 question (English, Filipino and out-of-scope) with each of the three generators, split `m0`, each run registered first. C0 was added on 2026-11-15: it searches nothing, so it costs about 25 minutes per model, and it is the only early reading of how much the models already know. If C0 is already close to the retrieval conditions, no router has room to help.
  2. Rerun C2 with each generator, to measure run-to-run flips.
  3. **Decoding rule (MS4):** keep temperature 0 if no generator has more than 2% of answers looping or hitting the cap. Otherwise switch to each model card's sampling settings with a fixed seed per question, and rerun.
- **Output:** one raw log per condition per generator, plus the reruns.
- **Done when:** every condition has answered every M0 question with every generator, with no manual patching, and the decoding setting is recorded.

### M0.2 Score and dry-run the checks

- **Do:**
  1. Compute retrieval metrics against each question's generation source (no pooling at M0 scale), and run the automatic citation checks.
  2. **Judge dry run:** two members grade the same 40 answers (20 questions × C1 and C5, both languages) with the rubric, logging minutes per answer. Muse Glimmer 30B scores the same 40. Report the members' κ and Muse's κ with their settled grade. This tests the P4.4 machinery; the real check uses the law students on dev.
  3. With Muse's grades on every M0 answer, measure: how often two conditions disagree on a question (C1 vs C2, C1 vs C5), how often a seed's English and Filipino versions flip together, the run-to-run flip rate, and C1's English − Filipino gap.
  4. Measure tokens, G4-seconds and LLM calls per question for each condition and generator.
  5. **Four readings for the M0 gate (added 2026-11-15; each from the logs, no new run):**
     - *Retrieval:* Recall@5 and Recall@10 of gold statutes under C1 and C2, by language and level, and the share of answers that say the sources do not cover the question. RS-11 had 26–47% such answers on 10 questions; if retrieval misses that often, routing cannot matter.
     - *Headroom:* the share of questions some fixed route (C2, C3 or C4) gets right, minus the best single fixed route's share (the oracle's lead), with the dry-run judge, and C0's share beside it.
     - *Cost:* mean seconds per question, tokens and calls under C2, C3 and C4, as ratios to C2, per generator.
     - *The rule router:* the routes C5 chose, by language and band. If nearly every question goes to one route, C5 says little as a baseline; its thresholds may then be revisited once, on dev, at P4 (Build specs, *Rule router*), never on M0 or test results.
  6. **Route mix (report only):** for each in-scope question and generator, the cheapest route that was correct (C2 = R1, C3 = R2, C4 = R3), with the dry-run judge, by language and level. It is reported in `m0_report.md` and changes no quota: the level mix stays a third each, and the router's balanced class weights handle a rare route.
- **Output:** the score files `scores/*_m0.csv`, and `scores/m0_readings_m0.md` (`lexroute report m0`), which feed the measurements section of `m0_report.md`.
- **Done when:** every measurement above is recorded.

### M0.3 Report and size full scale

- **Do:**
  1. Redo the power table with the measured disagreement and flip-together rates (`docs/notes/model-selection/method_numbers.py` shows how).
  2. **Test size (MS11):** the smallest number of seeds, in steps of 25, at which H1 can detect an 8-point gain (Holm α 0.025, 80% power); at least 150, at most 200. If more than 200 would be needed, use 200 and pre-register the smallest detectable gain as a limitation.
  3. Note C1's language gap as an early warning for H3. The decision itself is made on dev at P4.3, with more data.
  4. Write the budget for full scale (G4 hours, pesos, human hours from the logged minutes) and list what broke and what changed. The G4 hours cover answering and judging: judge calls are not timed, so they are batched.
  5. **Read the four M0.2 readings and decide (added 2026-11-15):** whether retrieval is good enough to go on, or P4.2 comes first; whether the oracle's lead leaves room for H1 at the test size (under about 8 points, the thesis leads with cost and the language gap, and says so before the test); whether H2's cost claim is a test or a description; and confirm or change the proposed margins (Design, H2).
- **Output:** `m0_report.md`.
- **Done when:** the report is written, every fix it lists is done or logged as an issue, and the M0 gate is ticked.

**M0 gate**

- [ ] Gate G2a passed (writers and band cut-offs).
- [ ] C0–C5 ran with all three generators on every M0 question, with no manual patching; every log passes the schema check.
- [ ] Retrieval metrics, citation checks and the judge dry run computed from the raw logs.
- [ ] Decoding setting, test size and the full-scale budget recorded in `m0_report.md`.
- [ ] The four readings (retrieval, headroom, cost, the rule router's route mix) and the decisions taken on them recorded in `m0_report.md`; the code-switch hand check done (RG-04).
- [ ] Tag `gate-M0`.

## P4 · Pilots and freeze

P4 picks every open component on the dev split, then freezes them all in one config. Dev is 120 questions, and it settles many choices, so two rules keep it from being over-read (added 2026-11-15): each pilot's candidates are written into the pilot report before its numbers are read, and a default is kept unless a candidate beats it by more than the 95% half-width of their paired difference. Order matters: retrieval choices first, then the dev answer round (P4.3) and the judge check that grades it (P4.4). The generators are not chosen here; they are fixed from the literature. Every rule is fixed in Design (*How the models are chosen*) before any of this runs. Lead: Pipeline lead.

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
  - one fused list for all units (today) vs separate statute and passage lists, each cut to `per_list_k` (in v0c passages are 78% of units, so articles can be crowded out of a shared top 20)
  - a passage budget of exactly 3 (today) vs up to 3, leaving a slot empty when no passage scores near the articles

  Choose by retrieval metrics and cost. R2 and R3 rewrite and decompose with each generator's own model, so compare the settings with all three generators and choose by their pooled retrieval metrics (no human work).
- **Output:** a settings table in the pilot report.
- **Done when:** each setting has one chosen value.

### P4.3 Dev answer round and answer gates

The generators are chosen from the literature (Design, *How the models are chosen*), not by this step. P4.3 makes the dev answers that P4.4 needs, and checks each generator before its answers count.

- **Do:**
  1. Run every dev question under C1 and C2 with each of the three generators (Gemma 4 31B, SEA-LION v4.5 27B, Qwen 3.6 27B), thinking off, with the P3.9 decoding setting. Every judge candidate scores every answer.
  2. Apply the answer gates to each generator: Filipino questions answered in Filipino ≥ 95%; answers citing an ID not in their context ≤ 2%; cut off or looping ≤ 2%. A failed gate never swaps a generator out: find the cause (prompt, settings, a bug), fix it, rerun, and record it. If it can't be fixed, the team decides, and the thesis reports it.
  3. Measure C1's English − Filipino gap across the three generators (P4.4's chosen judge). If it is smaller than the change the test can detect at the M0-gate test size (about 9–12 points at 200 seeds, 10–14 at 150), H3 will be pre-registered as an estimate (P6.1). M0.3 gave an early warning; this is the decision.
  4. Pin each generator's weights revision in `configs/models.yaml`.
- **Output:** a generator table in the pilot report: each generator's gates, correctness by language, tokens and G4-seconds per answer; the H3 decision.
- **Done when:** every generator passes its gates (or the team's decision is recorded), and H3's status is recorded.

### P4.4 Judge pilot (correctness and relevance labels)

- **Do:**
  1. **Calibration set:** draw 120 P4.3 answers, 40 dev questions × the 3 generators, stratified by language, code-switch band, level and condition. The law students grade them with the rubric in the `grading` tab, blind to the generator. Both grade a shared 30; the rest are split. Before grading, both grade the same 10 and settle their differences.
  2. If the students agree at κ < 0.60, fix the grading guide and regrade before checking any judge.
  3. Check the candidates in order, and stop at the first that passes: Muse Glimmer 30B; gpt-oss-120b; the pair (correct only if both say so); DeepSeek V4 Pro (hosted). A candidate passes at κ ≥ 0.70 with the settled human grade overall, ≥ 0.60 on Filipino answers, and Filipino κ no more than 0.10 below English κ. Judges run with thinking on. If none passes, revise the judge prompt once (`judge_v2`); if still none, the team decides and the thesis reports it.
  4. **Relevance labels:** draw 200 (question, decision passage) pairs from the P4.2 dev pools, stratified by language. Both students label all 200; the chosen judge model labels them with `relevance_v1.txt`. It labels the test pools at P7.2 if its κ with the settled label is at least the students' κ minus 0.05 and it finds ≥ 80% of the passages the students called relevant.
- **Output:** the calibration set, a judge table and a relevance-label table in the pilot report.
- **Done when:** a judge clears the bar and is pinned, and the relevance-label decision is recorded.
- **Why:** LLM judges lean high in lower-resource languages (Hada et al., 2024) and favor related models' outputs (Panickssery et al., 2024; Li et al., 2025). Panels of judges from different families can outperform a single large judge (Verga et al., 2024). LLM relevance labels have matched human labellers elsewhere (Thomas et al., 2023; Upadhyay et al., 2024), but only a check on our data shows whether they do here.

### P4.5 Abstention threshold

- **Do:** first choose the evidence score. Today's score divides by the number of lists a route fuses, so its ceiling is 1.00 for R1, 0.67 for R2 and 0.29 for R3, and it is always 1 for C1 (Build specs, *Context assembly and abstention*, items 6–7); `abstain.threshold` is refused until this step replaces it. Write the candidates down before reading any dev number (for example: the dense similarity of the question as written to its best unit, which is one scale in every route; or a threshold per route), compute each from the logged lists, and keep the one that separates in-scope from out-of-scope questions best across routes. Then, on dev, sweep the threshold over the in-scope and out-of-scope questions (at least 10 out-of-scope seeds). Pick the value that catches most out-of-scope questions without refusing answerable ones.
- **Output:** a threshold table in the pilot report.
- **Done when:** one threshold is chosen.

### P4.6 Freeze config v1

- **Do:** write every chosen value into `configs/frozen_v1.yaml`, pin every model revision in `configs/models.yaml`, finish the pilot report, and tag the commit.
- **Output:** `frozen_v1.yaml`, `pilot_report.md`.
- **Done when:** all three members sign off.

**Gate G4**

- [ ] Embedder, retrieval settings, generator, judge and abstention threshold are all chosen on dev only.
- [ ] The role-family check passes, and every model is pinned.
- [ ] The judge clears the pre-set agreement bar, and the relevance-label decision is recorded.
- [ ] Every generator passes its answer gates (or the team's decision is recorded); decoding and H3's status are recorded by their rules.
- [ ] The pilot report is complete.
- [ ] Tag `gate-P4`.

## P5 · Train the router

P5 teaches the router which route each kind of question needs, using only the train split, then tunes its confidence threshold on dev and freezes it. Lead: Pipeline lead. Design reference: *The online path → Router*.

### P5.1 Run every route on the train split

- **Do:** with `frozen_v1.yaml`, run R1, R2 and R3 on every train question with each of the three generators, and log each run in the registry. Each generator gets its own router.
- **Output:** nine train logs: three routes × three generators.
- **Done when:** every train question has an answer from all three routes.

### P5.2 Score the outcomes and assign silver labels

- **Do:**
  1. For each question and route, record whether retrieval hit a gold unit and whether the judge marks the answer correct.
  2. Label each question with the cheapest route that does both.
  3. Where no route does both, fall back to the question's complexity level: simple goes to R1 (English) or R2 (Filipino), and complex goes to R3.
  4. Record how many labels used the fallback.
- **Output:** `silver_labels_<model>_v1.csv` for each generator, with its label distribution.
- **Done when:** every train question has a label.
- **Why:** automatic labels from model outcomes, with a fallback, follow Jeong et al. (2024).

### P5.3 Train the C6 and C7 routers

- **Do:**
  1. Build two feature sets: complexity only (C6), and complexity + language (C7).
  2. Compare logistic regression with a random forest using 5-fold cross-validation, grouped by primary article, so a seed's two language versions and every seed built on one article stay in one fold (corrected 2026-11-15: this read "grouped by seed", against Build specs).
  3. **Two leak checks (added 2026-11-15), on train, reported with the CV table:** how well the planned level can be predicted from the question's text features alone (if well, the router may be reading the writer's habits); and how well the language can be predicted from C6's features (if well, C6 is not a language-blind baseline, which is why H4 is an estimate).
  3. Keep the better model type for each router.
- **Output:** `router_c6_<model>_v1` and `router_c7_<model>_v1` for each generator, and a cross-validation table.
- **Done when:** all six routers are trained and their CV accuracy is recorded.
- **Why:** light feature-based routers match costly LLM-based ones (Marina et al., 2025).

### P5.4 Tune the threshold τ on dev

- **Do:**
  1. Write the selection rule *before* the sweep, e.g. "highest dev correctness whose cost stays within the margin".
  2. Sweep τ on dev for each generator's routers and apply the rule.
- **Output:** a τ table, with the chosen value per generator.
- **Done when:** τ is set by the pre-written rule.

### P5.5 Freeze the routers

- **Do:** save the router files with their hashes, write `c6.yaml` and `c7.yaml`, and tag the commit.
- **Output:** frozen router files and configs.
- **Done when:** all six routers run from the one command on a smoke sample.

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
  - hypotheses H1–H5, and the comparison each one uses; which are confirmatory (H1, Holm over its two comparisons), which secondary (H2, H3) and which estimates (H4, H5)
  - H1's metric (correctness; citation validity secondary); H2's non-inferiority margin and its cost unit (mean seconds per question)
  - the primary analysis (the judge's labels on every answer, paired bootstrap over seeds) and the role of the human-sample correction (a bias check reported beside it)
  - the family-balanced estimate beside each pooled one; H1 with and without L3 seeds
  - conditions C0–C8 and the frozen config versions
  - every metric and how it is computed
  - the thresholds: cost margin, minimum correctness gain, judge-agreement bar, code-switch band cut-offs
  - the three generators; how each hypothesis is tested across them (one pooled test, per-generator estimates as a consistency check); the frozen judge; the human grading sample (10% of test seeds, every answer)
  - the test size (M0 gate), the smallest difference each hypothesis can detect at it, and whether H3 is a test or an estimate (P4.3)
  - the secondary analysis: the regional-tuning gap (SEA-LION v4.5 vs Qwen 3.6 27B)
  - the statistical tests and the Holm correction
  - exclusion rules: a run that fails a validity check is fixed and rerun, never silently dropped; a question whose helper call still gives no usable reply after two resumes is scored incorrect in that condition and listed (nothing is removed from the comparison)
- **Output:** `prereg.md`, tagged `prereg-v1`, and a copy deposited where the date cannot be changed (OSF or Zenodo), with its link in the thesis (added 2026-11-15: a tag in our own repository is a weak timestamp).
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
  1. Run C0–C7 on `test_v1` with each of the three generators, on one serving setup, within one short window.
  2. Rerun a stratified 25% of test seeds through C0–C7 with each generator (`--sample-seeds 0.25`), to measure run-to-run variation. The first run is the one analysed.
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

- **Do:** compute Recall@k, nDCG@k and MRR per condition, per language and per code-switch band. Also score the `bm25` list and the `dense` list of the C2 logs on their own: BM25-only and dense-only retrieval, the two baselines a reader expects, at no extra run (added 2026-11-15).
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
  2. Annotators grade every answer for those seeds (all conditions, both languages, all three generators) with the rubric, in a shuffled order, **blind to condition and generator**.
- **Output:** `human_grades_v1.csv`.
- **Done when:** the whole sample is graded.

### P7.6 Judge scoring and correction

- **Do:**
  1. The frozen judge scores every answer for correctness, faithfulness and relevance (RAGAs metrics for the last two).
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
  1. Compare C7 with C1, C2, C3 and C4 on correctness, citation validity and Recall@k. The primary test pools the three generators (paired bootstrap over seeds, Holm correction across comparisons); each generator's McNemar or Wilcoxon result is reported beside it as a consistency check.
  2. Compare cost per question against the pre-registered margin.
- **Output:** results tables 1–2, with the run IDs in each table note.
- **Done when:** every comparison in `prereg.md` has a result.

### P8.2 Router analysis (SO1, SO3: H4)

- **Do:**
  - C7 vs C6 on the Filipino questions and on the simple low- and mid-band slice, as estimates with CIs (H4); how often the two choose different routes, by language and band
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

### P8.4a Secondary analysis: regional tuning

- **Do:** estimate the English − Filipino gap under SEA-LION v4.5 and under Qwen 3.6 27B in each condition, and their difference, with bootstrap CIs. Note whether routing (C7 vs C1) still narrows the gap for the Filipino-tuned model.
- **Output:** results table 5a.
- **Done when:** it is reported and labelled secondary and exploratory: an estimate, not a test.

### P8.5 Robustness checks

- **Do:** repeat the P8.1 and P8.3 tables on three subsets of the test split:
  - the half of test seeds with the lowest word overlap with their source
  - the seeds that passed human review without edits
  - each question writer's half
- **Output:** results table 6.
- **Done when:** the paper states whether the main conclusions hold on each subset, and H1 is also given without the L3 seeds and on the L3 seeds the lawyer marked as needing their decision.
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
  2. State the limitations: synthetic questions, untracked doctrine changes, a single date window, and the five in Design (*Limits a reader should know*): what L3 measures, which seeds survive, who judged naturalness, the level in the wording, and whether the law is current. Also: no LLM-chosen route was compared, and two of the three generators are one family.
  3. Report any departure from `prereg.md` openly.
- **Output:** the results and discussion chapters.
- **Done when:** the reproduction check in the Testing tab passes on every table.

**Gate G8 (final)**

- [ ] Every pre-registered analysis is reported, including null results.
- [ ] The robustness checks are reported.
- [ ] Every table names its run IDs and can be regenerated from the registry.
- [ ] Tag `gate-P8`.
