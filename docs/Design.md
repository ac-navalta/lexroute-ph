# LexRoute-PH: Design and Methodology

Oct 30, 2026 · @Anthony Cedric

## LexRoute-PH in one page

LexRoute-PH tests one idea. A router reads each question's complexity and language *before* retrieval. The claim is that this lets the system answer Filipino civil-law questions from English sources almost as well as English ones, with valid citations, at lower cost than always running the heaviest retrieval.

|  |  |
| --- | --- |
| **Problem** | People ask civil-law questions in Filipino or Taglish, but the sources that answer them (the Civil Code, special laws, SC decisions) are in English. Standard RAG runs the same retrieval for every question. That wastes effort on easy questions and under-retrieves for hard ones (Jeong et al., 2024). It also does worse when the question and the evidence are in different languages (Liu et al., 2025). |
| **Idea** | Read each question first: how complex it is, which language it is in, and how much it code-switches. Then send it down one of three retrieval routes. |
| **Claim to test** | Language-aware routing narrows the English–Filipino gap, keeps citations valid, and costs less than always using the heaviest route. |
| **What we build** | A legal corpus, three retrieval routes, a router, a generator that must cite its sources, and an evaluation harness. |
| **How we test** | Nine conditions answer the same bilingual question set (about 500 seeds; 200 in the test split). Retrieval, answers, citations and cost are scored separately. |
| **What counts as success** | Hypotheses H1–H5 (see *What we test and how*), with thresholds fixed before the test run. |
| **How we build it** | The Runbook tab: nine phases, P0–P8, run in two passes: a small M0-scale pass on the v0 corpus, then full scale on v1 (changed 2026-11-06). Every step lists its inputs, its outputs and a done-when check. |

**How this doc is organized**

- **Design** (this tab): what the system is and why each part is built that way.
- Runbook: how to build and run it, step by step, in two passes (M0 scale, then full scale) through the same steps. The old M0 prototype view is kept as the record of the v0 corpus.
- Build specs: exactly what to build: file shapes, settings, prompts, algorithms and commands.
- Testing: software tests, validity checks, and how to reproduce any number.
- Evidence: the decision log and the references behind it.

## Key terms

These terms are used with one meaning throughout every tab. They are listed roughly in the order they appear.

| Term | What it means in this project |
| --- | --- |
| **RAG** (retrieval-augmented generation) | First find relevant sources, then have a language model answer using only those sources. |
| **Corpus** | Everything the system can search: Civil Code articles, the special laws in scope, and SC decision passages. |
| **Unit** | One searchable piece of the corpus: an article (`CC-1673`) or a decision passage (`GR-123456:ruling:3`). |
| **Index** | A search structure over the units. BM25 matches exact words; the dense index (bge-m3) matches meaning, across languages. |
| **Code-switch ratio** | The share of English words in a Filipino question: 0 is pure Tagalog, a high value is heavy Taglish. |
| **Code-switch band** | The ratio grouped into low, mid and high, for analysis. |
| **Complexity level** | L1 needs one provision. L2 needs a rule plus its exception, or several articles. L3 needs several sources, such as an article and a decision. |
| **Route** | One retrieval strategy: R1 single-step; R2 cross-lingual bridge (rewrite into English first); R3 multi-step (sub-questions plus citation links). |
| **Router** | The small classifier that picks a route for each question. |
| **Silver label** | The route the router *should* pick for a training question, worked out automatically: the cheapest route that got it right. |
| **Context budget** | The fixed number of articles and passages the generator receives. It is the same in every condition. |
| **Abstention** | The system saying the corpus does not answer the question, instead of guessing. |
| **Condition** (C0–C8) | One complete system setup being compared, such as C1 (conventional RAG) or C7 (the proposed router). |
| **Closed-book** (C0) | The generator answering with no retrieval; it shows what the model already knows. |
| **Oracle router** (C8) | A hindsight router that picks each question's best route; it shows the most that routing could gain. |
| **Seed** | One question idea, generated in both English and Filipino from the same situation. |
| **Split** | Train (the router learns from it), dev (pilots and tuning), test (final scoring, run once). |
| **Gold label** | The answer key: the relevant units and a reference answer. |
| **Pooling** | Judging only the units that some condition actually retrieved, instead of the whole corpus. |
| **Judge** | A language model, or a panel of two or three, that scores answers, checked against human grades before it is trusted. |
| **Role-family rule** | The models that write the questions, answer them and judge them come from separate model families; no family plays two roles (defined in *How the models are chosen*). |
| **Pilot** | A small experiment on the dev split that picks a component (embedder, generator, judge) by a rule written before it runs. |
| **Generator** | The answering model. The architecture is tested with three: Gemma 4 31B, SEA-LION v4.5 27B and Qwen 3.6 27B. Every condition runs with each. |
| **M0 scale** | A small pass through the same steps on the v0 corpus: about 50 seeds, a C0–C5 run with the three generators, and dry runs of scoring and the judge check. It qualifies the writers, proves the code on real data and measures what sizes full scale. Its numbers are design evidence, never thesis results. |
| **Freeze** | Lock a choice so later steps cannot change it, recorded with a git tag. |
| **Gate** | The checklist that closes a phase. The next phase starts only after it passes. |
| **Data card** | A one-page description of a dataset version: contents, counts, known gaps. |
| **Run registry** | A table with one row per experiment run, recording the code, data, model and hardware that produced it. |
| **κ** (Cohen's kappa) | Agreement between two annotators, corrected for chance. |
| **PPI** (prediction-powered inference) | A method that corrects the judge's scores using a smaller human-graded sample. |
| **Two-stage generation** | Stage A turns a provision into a lay situation and answer points. Stage B writes the questions from the situation alone, never seeing the provision. |
| **Situation** | Stage A's plain-language story of a legal problem, and Stage B's only input. |
| **Banned terms** | An article's most distinctive legal words. A generated question that contains any of them fails. |
| **Rubric points** | The key points a correct answer must cover, drafted in Stage A and validated by the lawyer on test. |
| **Primary article** | A seed's main source article. All seeds sharing one go into the same split. |

## How the system works

A question passes five stages: analysis, routing, retrieval, context assembly, generation. Only the router's choice differs between questions. Only the router itself differs between the main conditions.

![System architecture · offline indexes, five online stages, three routes](img/system-architecture.png)

Read it top to bottom. The highlighted router is the contribution. The indexes on the right and every stage below the routes stay constant across conditions.

**One question, end to end**

*"Pwede ba akong paalisin ng landlord ko nang walang abiso?"* (Can my landlord evict me without notice?)

1. **Analysis.** Language ID says Filipino, with a moderate code-switch ratio ("landlord" is English). The features find a permission question (*pwede ba*), three legal terms and one clause.
2. **Routing.** The wording is simple, but the legal answer needs two things: the grounds for ejecting a lessee, and the notice or demand required first. Scattered probe hits should push the router to R3. A language-only rule would pick R2, which searches for a single need.
3. **Retrieval (R3).** Two English sub-queries: "grounds for judicial ejectment of a lessee" and "notice or demand required before ejecting a lessee". Each runs through hybrid retrieval. Link-following adds the decisions that cite the retrieved articles.
4. **Context.** Units are fused and capped at the shared budget. Repealed articles are excluded or labelled. If nothing in force covers notice, the answer must say so.
5. **Generation.** The answer comes back in Filipino, citing \[CC-1673\] for the grounds and a \[GR-…\] decision where one applies. It quotes the English provision where the wording matters.
6. **Logging.** The run records the route, the unit IDs, tokens, LLM calls, latency and the GPU.

The article IDs here are illustrative. The legal reviewer fixes the real gold units for each question.

## The data layer

Two kinds of source are indexed once and shared by every route and every condition: statute articles and SC decision passages. Each part below follows the same pattern: what it is, how it works, why it is built that way, and what it produces.

### Statutes

- **What:** the Civil Code (RA 386), plus the special laws the questions need, such as RA 9653 and Rule 70 of the Rules of Court.
- **How:**
  - Each article becomes one unit with an ID, such as `CC-1673` or `RA9653-9`.
  - An article is one unit, whole. Splitting a long article by paragraph (`#pN`) is reserved and not used: bge-m3 reads 8,192 tokens, and no Civil Code article needs it (v0c has 0 split parts; corrected 2026-11-15, the text said articles were split).
  - Each unit carries its book, title and chapter; its cross-references (found by regex); and its validity: in force, amended or repealed, and by which law.
- **Why:** legal meaning, including exceptions, lives inside the provision, and token-sized chunks can split a rule from its exception (Qin et al., 2024; Ma et al., 2024; Zhao et al., 2024). A relevant but repealed article is a wrong answer (Nghiem et al., 2026).
- **Produces:** `statutes.jsonl`, with each source URL and its retrieval date.

### SC decisions

- **What:** every decision in a fixed date window, civil or not.
- **How:**
  1. Scrape politely: respect robots.txt, rate-limit requests, cache every page.
  2. Deduplicate by G.R. number.
  3. Segment into facts, issues and ruling using heading cues, with fixed-size passages as the fallback.
  4. Tag after scraping. Statute citations, found by regex, create article ↔ decision links. A civil-relevance score comes from the number of Civil Code citations plus caption cues.
- **Why:**
  - Whole decisions exceed encoder limits, and relevance sits in specific parts (Ma et al., 2024; Tran et al., 2026).
  - Relevant cases align on the articles they apply, so citation links point at legal relevance (Xu et al., 2025).
  - Metadata cannot reliably sort civil cases, since Cho et al. (2026) needed experts for that. So tags never filter the index, and non-civil decisions stay as realistic distractors.
- **Produces:** `decisions.jsonl` (passages), `citation_graph.json`, and a scrape log of fetched and failed G.R. numbers.
- **Limitation:** whether the Court later abandoned a decision's doctrine is not tracked (Kim et al., 2025).

### Indexes

- **What:** a BM25 index over all units, a bge-m3 dense index in FAISS, and the citation graph.
- **How:** built once per corpus version. The dense index is built on the Colab G4 and saved to Google Drive under a name that includes the corpus version.
- **Why:**
  - Dense retrieval alone is inconsistent against BM25 across languages, and hybrids are strong (Zhang et al., 2021, 2023).
  - BM25 alone fails when wording differs (Zheng et al., 2025).
  - bge-m3 covers 100+ languages and long inputs (Chen et al., 2024a).
  - No embedder wins every task, so bge-m3 is piloted against one or two others (Muennighoff et al., 2023).
- **Checked by:** an automatic known-item check, with no hand-written queries.
  - BM25 must rank each sampled unit in its own top 5 when searched with the unit's opening words.
  - The dense index must rank it first when searched with its whole text.
  - Opening words test exact wording, which is BM25's strength. Some openings say little about their unit, so dense retrieval misses them; that is one reason the routes fuse both lists.
- **Produces:** `index/bm25_v1/`, `index/dense_v1/`, `graph_v1.json`.

## The online path

Every question passes the same five stages in order. Only the route choice changes between questions, and only the router changes between the main conditions.

### 1. Query analysis

- **What:** turns the question into a small set of numbers (features) without calling an LLM.
- **How:**
  - **Language features:** language ID (fastText or lingua-py, both of which support Tagalog), and the code-switch ratio from per-token language tags. Affixed English stems like *i-evict* count as English.
  - **Complexity features:** length, number of clauses, connectives (*at, pero, kung, if, unless*), hits on a Civil Code term glossary, and question type (*ano ang*, *pwede ba*, *paano*, *ano ang mangyayari*).
  - **Probe features:** one cheap search, then the top score, the gap between ranks 1 and 2, sparse–dense overlap, and whether statutes and decisions mix in the top hits.
- **Why:** complexity predicts which strategy pays off (Jeong et al., 2024). Cheap external features match costly LLM-based signals (Marina et al., 2025). Legal intent changes retrieval difficulty (Shao et al., 2023). Language form changes how much evidence a question needs (Tiopes et al., 2026; Montalan et al., 2025).
- **Produces:** one feature vector per question.

### 2. Router

- **What:** a classifier (logistic regression or random forest) that picks R1, R2 or R3.
- **How:**
  - It learns from silver labels: the cheapest route that answered each training question correctly. Each generator gets its own router, trained on its own train runs.
  - If no route succeeded, it falls back to the question's complexity level, as Jeong et al. (2024) fall back on dataset type.
  - Below a confidence threshold τ, it escalates to the more thorough route.
  - Until silver labels exist, a hand-written rule router stands in. It stays on afterwards as baseline C5.
- **Expected policy** (a hypothesis to test, not a rule to code):

| Question | Simple (one provision) | Complex |
| --- | --- | --- |
| English | R1 | R3 |
| Filipino, heavy code-switching | R1 may be enough: its English legal terms already match | R3 |
| Filipino, near-pure Tagalog | R2 | R3 (its sub-queries are in English) |

- **Why:** the middle row is invisible to a complexity-only router. If heavy Taglish can skip the bridge without losing accuracy, that saving is the language-aware contribution. The light classifier and the no-LLM decision follow Marina et al. (2025) and Tiopes et al. (2026).
- **Produces:** one route per question, plus its confidence.

### 3. Retrieval routes

- **R1, single-step hybrid:** BM25 + dense on the question as written, fused with reciprocal rank fusion (RRF). Optionally rerank with a multilingual cross-encoder (decided in a pilot). Basis: Lewis et al. (2020); Ram et al. (2023); Cormack et al. (2009); Nogueira and Cho (2019).
- **R2, cross-lingual bridge:**
  1. One LLM call rewrites the question in English legal terms (*paalisin* becomes "eject").
  2. Optionally, a hypothetical English provision is generated (HyDE).
  3. Retrieval runs on the rewrite, the hypothetical text and the original, and the lists are fused.

  Generated text is a search aid only and never reaches the generator. Basis: Artetxe et al. (2023); Asai et al. (2021); Ma et al. (2023); Gao et al. (2023).
- **R3, multi-step with citation links:**
  1. Split the question into at most three English sub-questions.
  2. Retrieve for each sub-question.
  3. Follow one hop of links: an article to the decisions citing it, a decision to the articles it cites.
  4. Optionally iterate for two or three rounds.

  Basis: Press et al. (2023); Trivedi et al. (2023); Xu et al. (2025); Kondo et al. (2025).
- **No no-retrieval route.** Legal answers must cite, model memory fails on less common facts (Mallen et al., 2023), and legal RAG tools still hallucinated 17–33% of the time (Magesh et al., 2025). No-retrieval survives only as baseline C0.

### 4. Context assembly

- **What:** merges what the route found into the generator's input.
- **How:**
  - Fuse and deduplicate the units.
  - Cap at one fixed budget in every condition, starting near 5 articles and 3 passages (tuned on dev).
  - Order the strongest evidence first.
  - Label each unit with its ID, type and validity.
  - If the top score falls below a tuned threshold, abstain.
- **Why:** a shared budget keeps conditions comparable. Models use mid-context evidence less reliably (Liu et al., 2024).
- **Produces:** the context block, or an abstention.

### 5. Generator

- **What:** three open models on the Colab G4, a designed set: Gemma 4 31B, SEA-LION v4.5 27B and its base, Qwen 3.6 27B (see *How the models are chosen*). All run with thinking off and are frozen at P4.6.
- **How:**
  - **Prompt contract:**
    - answer only from the given units
    - cite articles as \[CC-1673\] and decisions as \[GR-123456\]
    - say so when the corpus has no answer
    - reply in the question's language, quoting the English provision where wording matters
    - end with a not-legal-advice line
  - **Decoding:** one setting for every generator, checked in the P3.9 smoke run: temperature 0 unless it loops, otherwise the model card's sampling with a fixed seed per question; one token cap covering thinking and answer; a pinned model version; a checkpoint after every question. Rewrite, decompose and HyDE calls always run with thinking off, so route costs reflect retrieval, not reasoning.
- **Why:** cited answers can be checked for support (Gao et al., 2023). Models often reply in the wrong language without an explicit instruction (Chirkova et al., 2024; Liu et al., 2025). Filipino ability varies widely by model, so the choice is tested rather than assumed (Miranda et al., 2025).
- **Produces:** the answer, its citations, and a log line recording the route, unit IDs, tokens, latency, and the GPU or API model.

## What we test and how

The four specific objectives become five hypotheses, tested on nine conditions with paired statistics. Every reported result traces back to one row of the matrix below.

**Hypotheses**

- **H1, quality (the primary hypothesis):** C7 answers more test questions correctly than C1 (conventional RAG) and C2 (always R1). The metric is correctness; citation validity is reported beside it as a secondary metric (clarified 2026-11-15: "correctly, with valid citations" could be read as one metric or two).
- **H2, efficiency:** C7 is not worse than C3 (always-translate) or C4 (always multi-step) on correctness by more than a margin fixed in advance, while costing less per question, and stays within the preset cost margin of C1. *Made testable 2026-11-15:* "matches" is a non-inferiority claim (not finding a difference would not show a match), so it has a margin: **8 points** (*proposed*; confirmed or changed at the M0 gate, frozen at P6.1). Eight points is the gain H1 is sized to detect, and it is also what the test size can support here: at 20% disagreement, showing non-inferiority within 8 points takes about 193 seeds, within 5 points about 494. The cost unit is **mean seconds per question** on one GPU type within one model load; tokens, LLM calls and searches are reported beside it.
- **H3, language gap:** the English − Filipino correctness gap is smaller under C7 than under C1.
- **H4, language features matter:** C7 beats C6 (the complexity-only router) on Filipino questions. *Reported as an estimate with its CI, not a pass/fail test (changed 2026-11-15).* Two reasons. First, by the expected policy below, language changes the best route only for simple Filipino questions in the low and mid bands, about 22% of Filipino questions (a third of the levels × two thirds of the bands); at 200 seeds a test on Filipino questions detects about 8–10 points, so that slice alone would have to gain about 40. Second, C6 is not blind to language: it keeps the probe features, and `probe_agree` falls when BM25 searches English text with Tagalog words. So H4 is reported three ways: the C7 − C6 difference on Filipino questions and on the simple low- and mid-band slice, each with its CI; how often C6 and C7 choose different routes, by language and band; and how well language can be predicted from C6's own features (the leak, measured on train).
- **H5, code-switching (exploratory):** for heavily code-switched Filipino questions, C7 picks R1 more often than for near-pure Tagalog ones, with no drop in correctness.

**Which results are confirmatory (fixed 2026-11-15).** H1 is the primary hypothesis: its two comparisons (C7 vs C1, C7 vs C2) are Holm-corrected at α 0.05, which is the α 0.025 the test-size rule assumes. H2 (two non-inferiority comparisons, Holm-corrected between them) and H3 (one test, or an estimate) are secondary and are labelled so; H4 and H5 are estimates. The text used to say "Holm correction across hypotheses" without listing the tests: with six tests in one family the first step needs α 0.0083, and detecting 8 points at 20% disagreement would take about 244 seeds, over the 200 cap, so the test size would no longer match the claim.

**H3 is tested only if the test can see it.** At 150–200 test seeds, H3 can detect a change in the gap of about 9–14 points. If C1's own gap on dev (measured in the P4.3 dev answer round) is smaller than that, H3 is pre-registered as an estimate with its CI, with no pass/fail.

**Three generators, one test per hypothesis.** Every condition runs with all three generators, and each generator has its own trained router. Each hypothesis is tested once, on the answers of all three together: a paired comparison bootstrapped over seeds, so all of a seed's answers move together, with Holm correction across hypotheses. Each generator's own estimate is reported beside it with its CI, as a consistency check, not a separate test. The headline claim is then about the architecture: "across three generators, language-aware routing…". Two of the three are one family (SEA-LION v4.5 is fine-tuned from Qwen 3.6), so the pooled average counts that family twice; a **family-balanced** estimate (Gemma, and the mean of SEA-LION and Qwen, weighted equally) is reported beside every pooled one (added 2026-11-15).

**Secondary analysis** (pre-registered at P6.1; exploratory): **regional tuning.** The English − Filipino gap under SEA-LION v4.5 vs its base, Qwen 3.6 27B, in the same conditions, as an estimate with its CI. Does a Filipino-tuned model shrink the gap on its own, and does routing still help it?

**Objective → test matrix**

| Objective | Hypotheses | Comparison | Main metrics | Statistical test | Runbook steps |
| --- | --- | --- | --- | --- | --- |
| SO1: build the adaptive pipeline | (acceptance) | Router vs silver labels; C7 vs C5; gap to C8 | Routing accuracy, confusion matrix, oracle headroom | McNemar's test, C7 vs C5 | P3, P5, P8.2 |
| SO2: evaluate the system | (descriptive) | C7 on every metric | All metrics below | Estimates with 95% bootstrap CIs | P7, P8.1 |
| SO3: compare with conventional and fixed RAG | H1, H2, H4 | C7 vs C1, C2, C3, C4, C6 | Correctness, citation validity, Recall@k, cost per question | McNemar's test / Wilcoxon signed-rank, paired bootstrap, Holm correction | P8.1, P8.2 |
| SO4: compare English and Filipino | H3, H5 | Gap per condition; code-switch bands | Correctness, Recall@k, answer-language fidelity | Bootstrapped difference-in-differences; mixed-effects logistic model | P8.3, P8.4 |

**Conditions**

| ID | Condition | What it tells us |
| --- | --- | --- |
| C0 | Closed-book, no retrieval | How much the generator already knows |
| C1 | Conventional RAG: dense top-k on the raw question | The standard baseline |
| C2 | Always R1 | A fixed single-step strategy |
| C3 | Always R2 (always-translate) | The strongest simple cross-lingual baseline, and the one to beat |
| C4 | Always R3 | A fixed multi-step strategy, and the cost ceiling |
| C5 | Rule-based router | Whether learning beats hand-written rules |
| C6 | Router, complexity features only | Ablation: what the language features add |
| C7 | Router, complexity + language features | **The proposed system** |
| C8 | Oracle router | The ceiling on routing gains (derived from C2–C4, no extra runs) |

**Metrics**

| Layer | Metric | How it is scored | Basis |
| --- | --- | --- | --- |
| Retrieval | Recall@k, nDCG@k, MRR | Against statute gold and pooled decision judgments | Zhang et al. (2023); Zheng et al. (2025) |
| Router | Accuracy, confusion matrix | Against silver labels | Jeong et al. (2024) |
| Answer | Correctness | Rubric points from generation, lawyer-validated on test. Correct = every point covered and nothing legally wrong | Guha et al. (2023) |
| Answer | Faithfulness, relevance | RAGAs, run with the selected judge | Es et al. (2024) |
| Citations | Precision, recall, validity | Each cited unit exists, supports the claim, and (for statutes) is in force | Gao et al. (2023); Magesh et al. (2025) |
| Language | Answer-language fidelity | Language ID on the answer | Liu et al. (2025); Chirkova et al. (2024) |
| Safety | Abstention accuracy | On out-of-scope questions | Chen et al. (2024b); Tiopes et al. (2026) |
| Cost | Pesos and GPU-seconds per question, tokens, LLM calls, retrieval operations, router time, latency p50/p95 | Logged per call; latency compared within one setup only | Jeong et al. (2024); Marina et al. (2025) |

**Who scores the answers**

- **The judge** is Muse Glimmer 30B on the G4, used only after it clears a pre-set agreement bar against human grades (Hada et al., 2024). The fallbacks, in a fixed order, are gpt-oss-120b, the two as a pair, and DeepSeek V4 Pro (hosted) (on pairs and panels: Verga et al., 2024).
- **Humans** grade every answer for a stratified 10% of test seeds: all conditions, both languages, all three generators, shuffled and blind to condition. A paired sample lets the correction work on the differences the hypotheses test, and graders read each question and rubric once.
- **Bias correction:** prediction-powered inference uses that human sample to correct the judge's scores (Angelopoulos et al., 2023; Saad-Falcon et al., 2024). *Its role (fixed 2026-11-15):* the hypothesis tests use the judge's labels on every answer, the data the test size was computed for. The correction is reported beside each estimate as a bias check: the mean human − judge gap and the corrected estimate with its CI. It cannot be the primary test: 10% of 150–200 seeds is 15–20 seeds, and with a judge that disagrees with people on 10% of answers the correction alone carries about ±8–9 points on a difference between two conditions, as much as the effect H1 looks for.
- **Role-family rule:** the judges, the answering models and the question writers come from separate families, since judges favor their own outputs (Panickssery et al., 2024).
- **Relevance labels for pooling:** a judge model labels the test pools only if it matches the law students on a 200-pair dev check (P4.4); the students then label a 20% sample (Thomas et al., 2023; Upadhyay et al., 2024).

**Statistics**

- **Paired comparisons:** every condition answers the same questions with the same three generators. The primary test for each hypothesis pools the three generators: the paired difference in correctness, averaged over generators, with a 95% CI and p-value from a paired bootstrap that resamples seeds. McNemar's test (correct/incorrect) and Wilcoxon signed-rank (scores) give each generator's own result as a consistency check. Holm correction runs within each hypothesis's own comparisons, H1's being the confirmatory family (*Which results are confirmatory*, above; Dror et al., 2018; Koehn, 2004; Holm, 1979).
- **Language gap (H3):** a difference-in-differences of the English − Filipino gap, bootstrapped over seeds.
- **Code-switching (H5):** a mixed-effects logistic model, correct \~ condition × language + condition × code-switch band + generator + (1 | seed) (Barr et al., 2013).
- **Thresholds are pre-registered before the test run** (P6.1): the cost margin, the minimum correctness gain, the judge-agreement bar, and the code-switch band cut-offs.

**Robustness checks** (these replace a human-written replication set). Rerun the H1 and H3 comparisons on two subsets of the test split: the half with the lowest word overlap with its source, and the questions reviewers rated most natural. If the conclusions hold on both, lexical echo and odd phrasing did not produce them (P8.5).

## Question set and gold labels

Every question is generated, then checked by machines and by people. None is hand-written: that saves time, and Rahmani et al. (2024) found fully synthetic test collections reliable for retrieval evaluation. The risk is that generated questions echo the provision they came from. That makes retrieval look easier than real use (Zheng et al., 2025), and it could favor one route over another. The design below removes that footprint.

**How a question is made, in two stages**

1. **Plan the seed.** A spec picks the source unit(s), and fixes the level, persona, question type, and the Filipino version's target code-switch band. The levels:
   - L1: one article
   - L2: an article plus its exception or a cross-referenced article
   - L3: an article plus a decision that cites it
2. **Stage A: provision to situation.** The question writer reads the source units and writes three things: a lay situation, the legal issue, and draft answer points (the future rubric). It may not use the article's banned terms, its most distinctive legal words.
3. **Stage B: situation to questions.** A separate call sees only the situation, persona, question type and target band, never the provision. It writes the English question, then, separately, the Filipino one. The Filipino is never a translation of the English.

**The brief (prompt set v2, 2026-11-12).** Writing the two versions separately kept the Filipino natural: raters rejected 5% of `v0b`'s Filipino questions as unnatural (3% English). But each call chose its own facts from the situation, and 14 of 39 pairs asked different things. In S0004, for example, the Filipino left out the trademark ruling the whole question was about. So Stage A now also writes a brief: what the person wants to know (`ask`) and the 2–3 facts the answer depends on (`key_facts`). Both Stage B calls get it and still write on their own. The brief is checked like the situation: no banned terms, no article numbers, and no run of 8 words from the sources, so Stage B still never sees provision wording. The alternative, showing the Filipino call the English question, would align them more surely but invites the translated Filipino the separate calls exist to avoid. The 20-seed rerun measures both bars again.

Two question writers, GLM 5.2 and MiniMax M3, each write half the seeds, assigned within level × band × Code book. Their families are used nowhere else in the study. Each seed's LLM checks are run by the other writer, so no writer passes its own work.

**At M0 scale, one writer (decided 2026-11-10).** OpenRouter, the only route to MiniMax M3 the team can pay for, declined every card from 2026-11-07, and support had not answered by 2026-11-10. So GLM 5.2 writes all 55 M0 seeds (questions `v0b`) and runs the LLM checks on its own seeds. It missed two of the five bars (first-try pass and equivalence; 2026-11-11), so the prompts were revised once (set `v2`) and rerun on 20 new seeds (questions `v0d`). Two things are lost, and both are stated: no other model checks GLM's seeds at M0 scale, so the automatic answerability and necessity results may be lenient (self-preference); and MiniMax M3 is not qualified by this pass. Two blind raters still rate every M0 seed, and M0 results are design evidence, never thesis results. The first M0 files (`v0`: GLM's 28 seeds, and MiniMax's 27 with Stage A only) are kept unchanged. If MiniMax M3 becomes reachable, it must clear the same writer bars on its own seeds before it writes any full-scale seed, and its check of GLM's M0 seeds would measure how lenient GLM was. If it never does, GLM 5.2 writes every full-scale seed, the whole set carries one model's style, the per-writer check of the results (P8.5) cannot be run, and that is a limitation of the thesis. **Outcome (2026-11-13):** GLM 5.2 missed two bars on `v0b` and cleared all five on the `v0d` rerun with prompt set v2, so it is qualified. MiniMax M3 has until full-scale P2.1 starts to qualify the same way, checked by GLM; the team decided to keep the two-writer design if it can, rather than settle for one writer now.

**Six automatic checks** (a failure means regenerate, relabel or drop)

| Check | Passes when |
| --- | --- |
| Banned terms | The question contains none of its source article's banned terms |
| Necessity (L2, L3) | No single gold unit on its own covers all the answer points |
| Answerability | All the gold units together cover all the answer points |
| Near-duplicate | Similarity to every accepted question stays below about 0.90 |
| Language ID | The English reads as English; the Filipino reads as Tagalog |
| Band match | The measured code-switch ratio falls in the target band |

From prompt set v3 (2026-11-15) the necessity and answerability checks show the answer points without their source IDs. With the IDs on, a checker shown one source could see that a point was tagged with the other, which pushed L2 and L3 seeds toward passing necessity whatever the sources said (Build specs, *Necessity and answerability check*).

Word overlap with the source (ROUGE-L) is also recorded for every question. The 10% with the highest overlap get a human look, even if they passed.

**Human review**

- **Naturalness:** would a real person ask this, this way? Pass, fix or reject.
- **Pair equivalence:** do the English and Filipino versions ask the same thing?
- **Coverage:** every test question is reviewed; train and dev get a 20% sample. The M0-scale seeds are reviewed in full, each by two raters blind to the writer.

**Out-of-scope items.** About 5% of seeds per split are generated from topics outside the corpus. The correct behaviour is to abstain. A reviewer confirms that nothing in the corpus governs them. At M0 scale the topics are ones nothing in v0c governs (passport renewal, driver's licence renewal, voter registration, barangay clearance, national ID registration), because v0c holds labour, tax and criminal decisions, so those topics would make "should abstain" arguable (decided 2026-11-06). The cost: these topics are far from the corpus in wording, so abstention looks easier than it is. Full-scale topics are an open question. Abstention accuracy is descriptive at any scale here: about 10 out-of-scope seeds in test give an interval of roughly ±20 points. Dev holds at least 10 out-of-scope seeds (changed 2026-11-15; 5% of 60 would be 3 seeds, too few to choose an abstention threshold on).

**Code-switch bands.** Low is below 0.10, mid is 0.10–0.30, high is above 0.30: the share of English words, counting affixed English stems like *i-evict* as English. A word counts as Tagalog only when it is clearly more common in Filipino text than in English text, or is on a short list of Tagalog words that are also English words (*may*, *at*); a close call counts as English, because the Filipino word-frequency list is built from Taglish and so rates common English words nearly as high as English does (Build specs, *Code-switch ratio*). The M0-scale pass tests these cut-offs; they are frozen before the rest of generation and pre-registered.

**Level mix.** Every split holds about a third of each level (L1, L2, L3), fixed before any data. The M0 run reports which route each question actually needed, but the mix is never changed because of it: adding easy questions after seeing which routes win could tilt H1 and H2 toward the router. A third each means equal coverage of each complexity level, not a claim about how often real people ask each kind; the real-world mix is unknown and is a stated limitation.

**Gold labels and correctness**

- **Statutes:** the spec's source units. On test, annotators may add articles, and the lawyer adjudicates.
- **Decisions, by pooling:** after the test run, collect each question's top 10 units from every condition. Annotators judge only that pool, and unjudged units count as not relevant (Voorhees and Harman, 2005).
- **Reference answers and rubric points:** drafted from Stage A's answer points. On test, the law students review them and the lawyer signs them off.
- **Correct** means every rubric point is covered and nothing legally wrong is stated. Anything else is incorrect.

**Reviewers**

| Role | Who | Does |
| --- | --- | --- |
| Adjudicator | The practicing lawyer | Settles disagreements, signs off test reference answers, spot-checks 10% of single-annotated items |
| Annotators | Two UC College of Law students, if they agree | Judge relevance; grade the human sample of answers |
| Agreement check | Both annotators on a shared 20% subset | Report Cohen's κ (as in Cho et al., 2026; Miranda, 2023) |

Before annotating, both students and the lawyer label the same 10 items and settle their differences. Human effort goes to the test split; train and dev labels come from the spec, with spot checks.

**Size and split**

| Split | Seeds | Questions (English + Filipino) | Used for |
| --- | --- | --- | --- |
| Train | 240 | 480 | Silver labels and router training |
| Dev | 60, of which at least 10 out of scope | 120 | Pilots and threshold tuning |
| Test | 150–200 | 300–400 | The final run, used once; size set at the M0 gate |

- **Group by primary source article:** every seed built on the same main article goes to the same split.
- **Keep pairs together:** both language versions of a seed stay in one split.
- **Stratify** by complexity level and code-switch band.
- **Report overlap:** the share of test gold articles that also appear in train gold.
- **Test size:** set at the M0 gate from the M0 run's own numbers: the smallest size, in steps of 25 seeds, at which H1 can detect an 8-point gain (Holm α 0.025, 80% power), at least 150 and at most 200. If more than 200 would be needed, the test uses 200 and the smallest detectable gain is pre-registered as a limitation. Each 50 seeds costs about 33 human hours, about 3 of them the lawyer's.
- **M0 seeds** (about 50) join train only if every gold unit is unchanged in v1 (same hash); otherwise they are dropped.

**Limitation.** Results describe performance on synthetic questions. Two robustness checks back the conclusions (see *Statistics* above), and testing on real user questions is future work.

**Limits a reader should know (written 2026-11-15; each is reported with the results).**

- **What L3 measures.** An L3 seed pairs an article with a decision drawn from the citation graph, and Stage A must write a point on how the court applied the rule. So "needs a decision" is partly made by the rubric, and the pairs come from the same graph R3 follows. R3 therefore starts ahead on L3 by construction. H1 is reported with and without L3 seeds; on test the lawyer marks, for each L3 seed, whether a competent answer needs the decision; and the share of rubric points covered is reported beside all-or-nothing correctness.
- **Which seeds survive.** A seed that keeps failing its checks is dropped (`v0b`: 16 of 55, 7 of them L3). The survivors are the questions a model found easy to write and to verify. The check report gives the losses by level and band, and at full scale a dropped seed is replaced in its own cell.
- **Who judged naturalness.** At M0 scale the raters were the three authors; on the `v0d` rerun they knew it was the revised prompt set, and the guide's equivalence examples were added between the rounds (which is why the report also gives the strict figure). The card reports the raters' agreement and each bar's interval: 15 of 20 first-try passes is compatible with 53% to 89%.
- **How the level may show in the wording.** The writer is told the level, so a question's length or connectives may carry it. A classifier given only the question's text is trained to predict the level on train, and its accuracy is reported: if the level can be read off the wording, the router may be learning the writer's habits.
- **Whether the law is current.** 2,000 of the 2,270 articles are `unverified`, and a rubric says what the provision says. Later laws have replaced parts of Books II and IV (for example, the Personal Property Security Act, RA 11057, sec. 66, repeals the Civil Code's articles on pledge, 2085–2123, and others; the Water Code, PD 1067, revised the law on waters). Before full-scale P2.1 the lawyer marks the Titles and articles that later laws superseded, and those leave the pools. The thesis claims answers grounded in the corpus, not legally current advice.

## How the models are chosen

Three roles need language models: **answering** (the generators the architecture is tested with), **writing** (the question writers and their checks), and **judging** (grading answers and labelling relevance). The models are chosen from the literature and from benchmark data under one rule, the role-family rule, and then each is **checked against human judgment before its output is used**. There are no selection pilots (decided 2026-11-06). The contribution is the routing architecture, and every condition runs with every generator, so which generator is used does not change how fairly the conditions are compared.

Each choice below names its basis: **L** = literature, **B** = benchmark data (the SEA-HELM Filipino leaderboard, snapshot dated 2026-09-18, read in all 24 filter views; working notes in `docs/notes/model-selection/`), **C** = model card or official page (read 2026-11-06), **D** = our own data (a check before use), **J** = engineering judgment.

**The answering models: a designed set of three**

| Model | Why it is in the set | Basis |
| --- | --- | --- |
| Gemma 4 31B | The strongest open model on the Filipino leaderboard that fits the Colab G4: statistically tied with the leader in all 16 views where it appears, and on the price frontier | B |
| SEA-LION v4.5 27B | A model tuned for Southeast Asian languages, Filipino among them. General vs regional is one of the axes FilBench and Batayan use to compare models for Filipino | L (Miranda et al., 2025; Montalan et al., 2025), B, C |
| Qwen 3.6 27B | SEA-LION v4.5's own base model. The pair isolates what regional tuning adds | C |

- **Thinking off for all three** (J, B): answers cost 2–3× less G4 time, repeat more reliably, and each condition's cost then reflects its retrieval route rather than how long the model reasons (H2 is about cost). Gemma loses 1.3 points on the leaderboard without thinking, inside the confidence interval. With thinking off, SEA-LION leads its base by 5.9 points (73.28 vs 67.43, intervals well apart), so the regional comparison has something to measure.
- **One router per generator** (J): each generator's silver labels come from its own train runs, so the claim is "the architecture, trained for the model it serves". A router trained on one model and reused would make that model special again.
- **Hypotheses are tested across all three** (see *What we test and how*).

**Role-family rule.** The families used for writing, answering and judging never overlap. Judges rate outputs from their own model or family more favourably (Panickssery et al., 2024; "self-enhancement bias" in Zheng et al., 2023). When the model that generated the data and the judge are related, by being the same model, by inheritance (one is derived from the other) or by belonging to the same family, the judge is biased toward that data (Li et al., 2025, "preference leakage"). So two models are in the **same family** if (1) the same organization trained them, (2) one is fine-tuned, distilled or merged from the other, or both from the same base, or (3) its model card or paper says a main part of its training data came from the other's outputs. Only documented training can be checked, which is a stated limitation. Sharing inside one role is allowed (SEA-LION with Qwen). Writing includes the LLM checks; answering includes the rewrite, decompose and HyDE calls; judging includes correctness, faithfulness, relevance, citation support and relevance labels. Code refuses a job whose roles share a family (Build specs, `configs/models.yaml`).

| Role | Models | Families |
| --- | --- | --- |
| Answering | Gemma 4 31B; SEA-LION v4.5 27B; Qwen 3.6 27B | Google; Alibaba (SEA-LION v4.5 is fine-tuned from Qwen 3.6 27B and distilled from Qwen 3.5 397B, per its card) |
| Writing | GLM 5.2; MiniMax M3 | Z.ai; MiniMax |
| Judging | Muse Glimmer 30B; gpt-oss-120b; DeepSeek V4 Pro (hosted fallback) | Meta; OpenAI; DeepSeek |

**The writers: GLM 5.2 and MiniMax M3, half the seeds each**

| Choice | Why | Basis |
| --- | --- | --- |
| Families left after the answering families are removed, and Meta, OpenAI and DeepSeek are kept for judging | The role-family rule | L |
| GLM 5.2 | The highest Cultural sub-score of any model available to the role (77.0), and statistically tied with the top open model | B |
| MiniMax M3 | The next-highest Cultural score (74.6), and cheap. Its weak point is instruction following (81.4, the lowest of the candidates), which the M0-scale writer bars test | B, C |
| The Cultural score as a guide to natural Filipino questions | Our inference: nobody has shown it predicts question naturalness. Human raters check every M0-scale question and every test question, so a writer whose questions read wrong fails, whatever its score | J, checked by D |
| Two writers, not one | Synthetic test collections can be biased toward LLM-based systems (Rahmani et al., 2024). Two writers keep one model's style out of the whole set, and the results are checked on each writer's half (P8.5) | L, D |
| Hosted, open weights | Writing all seeds costs about ₱760–1,520. Open weights let others rerun the writer later; a hosted closed model can change behaviour under the same name within months (Chen et al., 2023) | J, L |
| Each writer checks the other's seeds | No writer passes its own work (the self-preference evidence above) | L |
| What the writers receive | Public Civil Code text, published decision passages and synthetic situations, no personal data of ours. Z.ai's terms rule out using API content to improve its models unless we agree; MiniMax's terms allow it, with no opt-out (both read 2026-11-06/07). Accepted (2026-11-07): MiniMax plays no other role in the study, so its later use of our inputs cannot touch our results (ETHICS.md) | C, J |
| MiniMax M3 reached through OpenRouter | MiniMax's own API needs a US$25 minimum top-up, out of reach now; OpenRouter's is $5. It is the same model and price, pinned to MiniMax as the provider with fallbacks off, and any reply served by another provider stops the run (decided 2026-11-07). Both writers think at maximum effort (OpenRouter `effort: max` for MiniMax, GLM 5.2's own default); MiniMax's docs say effort levels apply only to M3.1-Flash, so M3 may think adaptively whatever the setting | C, J |

The writers must clear five bars on the M0-scale seeds (MS2, below) before full-scale generation starts.

**The judge: Muse Glimmer 30B, checked against human grades**

| Choice | Why | Basis |
| --- | --- | --- |
| Local first | Judging is the largest model workload in the study. On the G4 it costs only G4 time; hosted it would cost about ₱5,100–17,600. Open, pinned weights keep the grades reproducible (Chen et al., 2023) | J, L |
| Muse Glimmer 30B as the judge | The strongest model of an available family that fits the G4. Its card lists "LLM-as-a-judge" among its intended uses, under Apache 2.0 | B, C |
| gpt-oss-120b as the first fallback | The next model that fits the G4, from another family. It is the weakest of the candidates (71.4), and it is used only if Muse fails the bar | B, J |
| DeepSeek V4 Pro (hosted) as the last fallback | The strongest model left, with the highest Knowledge sub-score (87.0); knowing the law matters most when deciding whether an answer is legally right. It is used only if both local options fail | B, J |
| A pair of judges as an intermediate fallback | Panels of smaller judges from different families can outperform a single large judge, with less intra-model bias, at lower cost (Verga et al., 2024) | L |
| Checked against humans, then corrected | LLM judges lean high in lower-resource languages (Hada et al., 2024), so the judge must agree with the law students' grades, with a separate bar on Filipino answers; prediction-powered inference then corrects its scores with the human sample (Angelopoulos et al., 2023; Saad-Falcon et al., 2024) | L, D |
| The bar: κ ≥ 0.70 | Inside the band Landis and Koch (1977) call "substantial" agreement (0.61–0.80), and fixed before any grading | L, J |

**What the leaderboard can and cannot tell us.** SEA-HELM measures how well a model handles Filipino. It does not measure how well a model grades legal answers or writes natural questions, and FilBench shows that rankings shift between tasks (Miranda et al., 2025). So the leaderboard only decides which models are tried; the checks below decide whether their output is used.

**Checks before use** (rules fixed 2026-11-06, before any data)

| ID | Check | Data | Rule | When |
| --- | --- | --- | --- | --- |
| MS2 | Writers | The M0-scale seeds (about 50 on v0c), half per writer; LLM checks run by the other writer; two blind raters per seed. From 2026-11-10: GLM 5.2 writes all of them and runs its own LLM checks (questions `v0b`); the same five bars apply to it alone | A writer is used if it clears all five bars: ≥ 60% of seeds pass all six checks on the first try; ≤ 2.0 tries per accepted seed; ≥ 80% of Filipino questions in their target band within two tries; ≤ 15% rejected as unnatural in each language; ≥ 85% of pairs equivalent. Both clear: half each. One clears: it writes all full-scale seeds and rewrites the other's M0 seeds. Neither: revise the prompts once and rerun on 20 new seeds | P2.4a (M0 scale) |
| MS4 | Decoding | The M0 run (C0–C5 × three generators) | Temperature 0 unless more than 2% of answers loop or hit the token cap; then each model card's sampling settings with a fixed seed per question | M0.1 |
| MS11 | Test size | The M0 run: how often conditions disagree, and how often a seed's two language versions flip together | The smallest size, in steps of 25 seeds, at which H1 can detect an 8-point gain (Holm α 0.025, 80% power); at least 150, at most 200 | M0.3 |
| MS5 | Answer gates | The dev answer round, each generator | Filipino questions answered in Filipino ≥ 95%; answers citing an ID not in their context ≤ 2%; cut off or looping ≤ 2%. A generator that fails a gate is not swapped out: the cause is found and fixed, the team decides, and it is reported | P4.3 |
| MS6 | Judge | 120 dev answers (40 questions × 3 generators), graded blind by the law students, both on a shared 30 | The students must agree at κ ≥ 0.60, or the grading guide is fixed first. Muse Glimmer is the judge if its κ with the settled grade is ≥ 0.70 overall and ≥ 0.60 on Filipino, with Filipino no more than 0.10 below English. Otherwise try, in order: gpt-oss-120b; the pair (correct only if both say so); DeepSeek V4 Pro. If none passes, revise the judge prompt once; then the team decides and the thesis reports it | P4.4 |
| MS7 | Model relevance labels | 200 dev (question, decision passage) pairs from the P4.2 pools, labelled by both students | The judge model labels the test pools if its κ with the settled label is at least the students' κ minus 0.05 and it finds ≥ 80% of the passages the students called relevant; the students then label a 20% sample. Otherwise P7.2 stays fully human. LLM relevance labels have matched human labellers elsewhere (Thomas et al., 2023; Upadhyay et al., 2024), but only a check on our data shows whether they do here | P4.4 |
| MS12 | H3: test or estimate | C1's English − Filipino gap on dev, across the three generators | If the gap is smaller than the change the test can detect at its M0-gate size (about 9–14 points), H3 is pre-registered as an estimate with its CI. The M0 run gives an early warning | P4.3, before P6.1 |

**Settled without a check (2026-11-06):** hosted writers and local judges, with the hosted judge used only as the last fallback; no closed-model generator (the gap to closed frontier models is a stated limitation, backed by the leaderboard: the three closed models above Gemma are statistically tied with it at 15–100× the price); humans grade every answer for 10% of test seeds; no real user questions (a limitation).

**What it costs.** API at ₱63 per US$ (the ECB's rate on 2026-11-06 was 63.02; prices read 2026-11-06): writers about ₱760–1,520 for all seeds; the hosted judge, only if needed, about ₱5,100–8,800 run off-peak. G4: about 2–3 hours for the M0 run, about 3–5 hours for the dev answer round and judge checks, plus about 4–8 hours because each generator has its own train runs. Human time for the checks: the team about 8 hours at M0 scale (blind ratings and the judge dry run), the law students about 19 hours (judge calibration and relevance check).

## Software development model: Spiral

LexRoute-PH follows Boehm's Spiral model. The case rests on fit, because no study compares development methodologies head to head for ML research software. Spiral is risk-driven: each loop sets objectives, resolves its biggest open risks first, builds what those answers allow, and ends in a review that commits to the next loop (Boehm, 1988, 2000).

Two things make it fit:

- **Our risks are technical.** They come from routing, retrieval and judging, not from shifting requirements, and Spiral exists to retire technical risk.
- **It says when to stop iterating.** Open, exploratory loops run while those risks dominate. Once only execution risk is left, the last loop runs as a fixed sequence on the sealed test. None of the alternatives builds in both halves.

![Spiral model · four quadrants per loop, four loops, anchor-point gates](img/spiral-model.png)

### What the Spiral model is, from its primary sources

- **A risk engine, not a chain of mini-waterfalls.** Boehm (1988) introduced the spiral as a risk-driven alternative to document-driven development. Risk decides how much prototyping, specification and testing each activity gets, and prototyping is a way to reduce risk at any stage. Boehm (2000) later restated it as a generator of process models driven by risk, and warned that reading it as a sequence of waterfall increments is the commonest mistake.
- **Six invariants** (Boehm, 2000). A real spiral:
  - settles key artifacts together
  - covers objectives, constraints, alternatives, risks, review and commitment in every cycle
  - lets risk set the level of effort
  - lets risk set the level of detail
  - uses three anchor-point milestones
  - attends to the whole life cycle

  Each invariant comes with a "look-alike" process that breaks it, such as risk plans that nobody acts on.
- **Three anchor-point gates** (Boehm, 1996, 2000):
  - **LCO** (Life Cycle Objectives) commits to architecting once at least one feasible architecture exists.
  - **LCA** (Life Cycle Architecture) commits to one detailed definition, and only when "all major risks \[are\] resolved or covered by risk management plan" (Boehm, 2000, Table 1).
  - **IOC** (Initial Operational Capability) commits to operation.
- **Its latest form**, the Incremental Commitment Spiral Model (ICSM), makes evidence a deliverable. Each review can proceed, skip ahead, rework or stop, and small teams may use increments of two to four weeks (Boehm et al., 2014).

### Why it fits LexRoute-PH

Three arguments. Each separates what the sources establish from what we argue from them.

**1. ML and RAG development is risky experimentation.**

- **Established:**
  - At Microsoft, the ML workflow is highly non-linear: evaluation loops back to any earlier stage, and improving one component can lower the quality of the whole system (Amershi et al., 2019).
  - ML work needs more preliminary experiments and more iterative design (Wan et al., 2021), and its uncertainty makes effort and time hard to plan (Nahar et al., 2023).
  - Entanglement and configuration debt are risks specific to ML (Sculley et al., 2015).
  - RAG systems have seven recurring failure points, and their robustness evolves during development rather than being designed in at the start (Barnett et al., 2024).
  - Lifecycle models used in industry lack feasibility-study and risk-assessment stages (Haakman et al., 2021).
- **Our argument:** these are exactly the risks a risk-driven model retires one by one, so Barnett's failure points can seed the risk register. None of these sources names Spiral; the link is ours.

**2. The final evaluation must be frozen.**

- **Established:**
  - Preregistration fixes the questions and the analysis before outcomes are seen (Nosek et al., 2018).
  - Reusing a holdout after seeing results breaks its guarantees (Dwork et al., 2015), and overfitting during model selection can rival the gaps between methods (Cawley & Talbot, 2010).
  - Leakage was found in 294 papers across 17 fields (Kapoor & Narayanan, 2023).
  - A legal-AI evaluation preregistered its query set before testing (Magesh et al., 2025).
- **Our argument:**
  - **The freeze belongs at the LCA gate:** components fixed, hypotheses and tests preregistered, test split sealed.
  - **After it, the last loop runs in sequence.** Boehm allows a waterfall-like stretch once only execution risks remain (Boehm, 1988), which is our confirmatory run.
  - **Agile cannot protect a frozen protocol.** It welcomes changes late in development (Beck et al., 2001), and Scrum protects a goal only within a sprint of a month or less (Schwaber & Sutherland, 2020).

**3. It works for student teams on a fixed calendar.**

- **Established:** USC student teams ran spiral anchor points as real reviews that teams could fail, over two semesters. After risk lists were added, failures at the first review fell from about 25% to about 5%. Teams held the schedule fixed and prioritized scope (Boehm & Port, 2001).
- **Caveat:** this is before-and-after data, not a controlled comparison.

### How our phases map onto the spiral

| Loop | Runbook | Risks it retires | How | Ends at |
| --- | --- | --- | --- | --- |
| 1. Feasibility | P0, then the M0-scale pass: P1 (v0 corpus, done 2026-11-05), P2 to gate G2a, P3, M0.1–M0.3 | Parsing, scraping, generation quality, code-switch bands, compute budget, test size | A small end-to-end pass on the v0 corpus with the three generators and dry runs of scoring and judging | LCO-style review (the M0 gate) |
| 2. Full build | P1–P3 at full scale | Validity flags, question overlap and naturalness, annotator agreement | Data cards, check reports, κ | Commitment reviews G1–G3 |
| 3. Choose and train | P4–P5 | Wrong embedder, generator or judge; noisy router; abstention threshold | Dev-split pilots, judge calibration, cross-validation | LCA-style gate: freeze and preregistration (G4, G5, P6.1) |
| 4. Confirmatory run | P6.2–P8 | Execution only | The sealed test once, then scoring and analysis, in sequence | IOC-style gate: the defense |

Three more pieces fit inside the loops:

- **Time-boxes:** the five coding sessions act as time-boxed increments.
- **ML quality checks:** CRISP-ML(Q)'s risk-based checks serve as the checklist for the ML work in each loop (Studer et al., 2021).
- **Fallback:** if the router shows no benefit at the LCA review, we report the non-adaptive baseline results. ICSM counts a fallback as a valid reason to proceed (Boehm et al., 2014).

Boehm defined these gates for building software, not for research, so this mapping is our adaptation.

### Alternatives considered

| Model | What its own sources say | Why it is not our governing model | What we borrow |
| --- | --- | --- | --- |
| Waterfall | Royce (1970) himself called single-pass development risky and prescribed a pilot run first | Our components stay unknown until pilots run, so late discovery is likely | The sequential confirmatory run; "do it twice" as the basis for the M0-scale pass |
| V-Model | Verification and validation at every level of design | Assumes a full specification up front; heavyweight | Traceability from research question to hypothesis, metric, sealed test and result |
| Agile / Scrum | Welcomes late change; sprints of a month or less (Beck et al., 2001; Schwaber & Sutherland, 2020) | Cannot protect a frozen protocol; no risk-analysis step. Its evidence base is rated very low (Dybå & Dingsøyr, 2008), and Scrum scored lowest on quality among student data-science teams (Saltz et al., 2017) | Backlog, definition of done, retrospectives |
| Prototyping | About 40% less code and 45% less effort, but less robust products (Boehm, Gray & Seewaldt, 1984) | A technique with no gates or risk ranking, not a full life cycle | Declaring the v0 corpus throwaway or evolutionary |
| Iterative and incremental | Spiral's own family; Spiral formalised risk-driven iteration (Larman & Basili, 2003) | No rule for what each increment must resolve | Time-boxed sessions |
| CRISP-DM / CRISP-ML(Q) | Data-mining and ML process models; CRISP-ML(Q) adds risk-based checks and a disjoint test set (Chapman et al., 2000; Studer et al., 2021) | Not software life cycles; no project gates | Their checklists inside each loop |
| Agile–Stage-Gate hybrid | Sprints inside go/kill gates (Cooper & Sommer, 2018) | Evidence from manufacturing; no risk-analysis step | Go/kill gate logic |

### Criticisms and our answers

| Criticism | Source | Our answer |
| --- | --- | --- |
| Best suited to very large, complex, ambitious systems | Boehm (1988) | Risk, not size, drives the model, and Boehm endorses partial use. Student teams have run it (Boehm & Port, 2001), and ICSM allows short increments for small teams |
| Depends on risk-assessment expertise | Boehm (1988) | The adviser, the panel and the lawyer review at each gate; risks are ranked by exposure, and the hardest (router benefit, Filipino retrieval, judge validity) get effort first |
| Misread as a chain of mini-waterfalls | Boehm (2000); Boehm et al. (2014) | Backtracking is allowed before LCA; the chapters and the prototype are developed together |
| Risk plans nobody acts on | Boehm (2000) | Every risk-register entry has an owner, a pilot or mitigation, and a review date |
| Prototypes grown into products lose robustness | Boehm, Gray & Seewaldt (1984); Sculley et al. (2015) | The v0 corpus is declared evolutionary for its code and a record for its data, and losing pilot code is deleted at the LCA gate |
| "Costly for small projects" | Repeated in blogs and slides; no peer-reviewed source found | We cite Boehm's own scope statement instead, and keep the gates light |

### Keeping it a real spiral

Boehm's look-alikes give the panel a test: a risk register that never changes which pilots run, gates that never say no, or leftover pilot code would make this a spiral in name only. So the proof is in the records we keep:

- dated revisions of the risk register (`docs/Risk-register.md`, started 2026-11-15: every entry has an owner, a mitigation, a review date and a status)
- pilot decisions tied to named risks
- each gate's decision (proceed, rework, rescope or fall back), with its evidence
- a hashed preregistration and a deviation log

### Limits of the evidence

- **Missing links in the literature.** No study compares development methodologies head to head for ML research software. No peer-reviewed source applies Spiral to RAG or LLM systems, and none ties development gates to preregistration. Those links are our reasoning, and the thesis says so.
- **Department guide.** Check the department's thesis guide for any required list of methodologies before the chapter is final.
- **Before citing:**
  - Confirm Boehm (1988) page numbers, which are approximate to within one page.
  - Read the PNAS text of Nosek et al. (2018) before quoting its advice on sealed data.
  - Confirm the pages and DOIs for Amershi et al. (2019) and Nahar et al. (2023), and the title of the 2014 CrossTalk article.

The full evidence report, *Spiral model evidence for LexRoute*, lists every reference with its verification status. The references for this section are in the Evidence tab.

## Decisions, open items and risks

The design is locked except for a few small items, and none of them blocks the work in progress. The reasoning behind each locked choice is in the Evidence tab.

**Locked (Oct 29 – Nov 2, 2026)**

| Area | Decision |
| --- | --- |
| Corpus | The Civil Code, the special laws the questions need, and every SC decision in a date window, civil or not |
| v0 corpus | The whole Civil Code and one year of decisions (v0c): the corpus for the M0-scale pass. Thesis results use v1, which adds RA 9653, Rule 70 and the full date window (changed 2026-11-06) |
| Languages | English, and natural Filipino with code-switching allowed, spread from near-pure Tagalog to heavy Taglish |
| Questions | Fully synthetic: two-stage guided generation, six automatic checks and human review; no hand-written questions |
| Code-switch bands | Fixed at 0.10 and 0.30; confirmed at M0 scale, then frozen |
| Split | By primary source article, with an overlap report |
| Generators | Gemma 4 31B, SEA-LION v4.5 27B and Qwen 3.6 27B on the G4, tested as a co-equal set, thinking off, one router each; chosen from the literature and benchmark data, no selection pilot (changed 2026-11-06) |
| Question writers | GLM 5.2 and MiniMax M3, half the seeds each, checking each other; the M0-scale pass qualifies them (2026-11-06). At M0 scale GLM 5.2 writes and checks every seed, because MiniMax M3 could not be paid for (2026-11-10) |
| Judge | Muse Glimmer 30B on the G4, checked against human grades at P4.4; fallbacks in order: gpt-oss-120b, the pair, DeepSeek V4 Pro (changed 2026-11-06) |
| Reviewers | A practicing lawyer adjudicates; UC College of Law students annotate, if they agree |
| Delivery | Two passes through one runbook: M0 scale on the v0 corpus (about 50 seeds, a C0–C5 run with the three generators, dry runs of scoring and judging), then full scale on v1 (changed 2026-11-06) |
| Test size | 150–200 seeds, set at the M0 gate by the power rule (changed 2026-11-06) |
| Development model | Spiral (Boehm): four risk-driven loops with LCO-, LCA- and IOC-style gates; the evaluation freezes at the LCA gate |

**Still to decide**

- [ ] The decision date window for the full corpus (the prototype uses one year).
- [x] The generators, writers and judge (2026-11-06; see *How the models are chosen*).
- [ ] Reviewer commitments: the lawyer's time, and two student annotators.
- [ ] Pre-registered thresholds: the cost margin and the minimum correctness gain. The judge-agreement bar is set (κ ≥ 0.70 overall, ≥ 0.60 on Filipino). Proposed 2026-11-15, to confirm at the M0 gate: H2's non-inferiority margin, 8 points; the cost unit, mean seconds per question.
- [ ] The lawyer's validity pass on the Civil Code (which Titles and articles later laws superseded), before full-scale P2.1.
- [ ] Whether the law students write 30–50 real questions as an unscored probe (route mix and retrieval only). It would answer the first objection to a synthetic set; it costs reviewer time and reopens "no hand-written questions".
- [ ] Whether RA 9653 and Rule 70 stay in scope: both are about lease, a leftover of an earlier, narrower scope, and the question plan draws only Civil Code articles.
- [ ] The university's ethics requirement for the annotators, and the licence under which code and questions are released (ETHICS.md).

**Risks**

| Risk | What we do about it |
| --- | --- |
| Generated questions echo source wording or favor one route | Two-stage blind generation, the banned-term check, human review of high-overlap items, and robustness reruns on the low-overlap half |
| Results may not transfer to real user questions | Stated as a limitation, backed by the robustness checks; testing on real questions named as future work |
| Validity flagging across the whole Code takes longer than planned | A first pass on v0 (the Family Code block plus source notes), finished in v1 |
| Colab falls back from the G4 to an A100, or compute units run out | Log the GPU per run, compare latency within one GPU type, checkpoint every question, budget from the P3.9 smoke run and the P4 round |
| M0 seeds built on v0 no longer match v1 | They join train only if every gold unit is unchanged in v1 (same hash); otherwise they are dropped |
| H3 can't be detected at an affordable test size | The M0 run warns early; H3's status is decided on dev before P6.1, and it becomes an estimate if the gap is too small |
| A hosted provider changes the model behind an ID | Official APIs, or a pinned OpenRouter provider with fallbacks off; the provider is logged on every call |
| An API model is updated or retired mid-study | Pin the dated version, run all conditions in one short window, save every raw response |
| The scraper is blocked or misses pages | Rate limits, a page cache, a failure log, and reported coverage |
| Parsing errors in irregular decisions | Fixed-size fallback, golden-file tests, and a reported fallback rate |
| The generator already knows the Civil Code | C0 measures it; report it either way |
| Always-translate (C3) ties the router (C7) | Still a result: compare their cost, especially on heavily code-switched questions |
| A small training set gives a noisy router | Simple models, cross-validation, escalation at low confidence |
| The judge misreads Filipino | A separate agreement bar on Filipino answers, human grading of a sample, and PPI correction |
| Retrieval misses so often that routing cannot matter (RS-11: 26–47% of answers said the sources did not cover the question) | Recall@5 of gold statutes under C2 is an M0 gate reading; P4.2 pilots separate statute and passage lists and a passage budget of "up to 3" |
| The cost side of H2 has little room (RS-11: always-R3 took 25–69% more seconds than always-R1, with input tokens within 3%) | The M0 run measures the cost ratios; the M0 gate decides whether H2's cost claim stays a test or is reported as a description |
| L3's need for a decision is partly made by the rubric and the graph | H1 with and without L3; the lawyer's mark on test; partial credit reported |
| Rubrics rest on provisions that later laws replaced | The lawyer's validity pass before full-scale P2.1; the claim is "grounded in the corpus" |

Ethics: every answer carries a not-legal-advice line, questions contain no personal data, and scraping follows each site's terms. ETHICS.md also covers the people who review and grade, and how AI assistance was used in building the system.
