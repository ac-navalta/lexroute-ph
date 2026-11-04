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
| **How we test** | Nine conditions answer the same bilingual question set (about 400 seeds). Retrieval, answers, citations and cost are scored separately. |
| **What counts as success** | Hypotheses H1–H5 (see *What we test and how*), with thresholds fixed before the test run. |
| **How we build it** | The Runbook tab, in two views (M0 prototype and Full scale): nine phases, P0–P8. Every step lists its inputs, its outputs and a done-when check. |

**How this doc is organized**

- **Design** (this tab): what the system is and why each part is built that way.
- Runbook: how to build and run it, step by step, in two views: M0 prototype and Full scale.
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
| **Judge** | A language model that scores answers, checked against human grades before it is trusted. |
| **Three-family rule** | The question writer, the generator and the judge each come from a different model family. |
| **Pilot** | A small experiment on the dev split that picks a component (embedder, generator, judge). |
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
  - A long article is split by paragraph but keeps its ID.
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
  - It learns from silver labels: the cheapest route that answered each training question correctly.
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

- **What:** one model, chosen by pilot from open models on the Colab G4 and low-cost APIs, then frozen.
- **How:**
  - **Prompt contract:**
    - answer only from the given units
    - cite articles as \[CC-1673\] and decisions as \[GR-123456\]
    - say so when the corpus has no answer
    - reply in the question's language, quoting the English provision where wording matters
    - end with a not-legal-advice line
  - **Decoding:** temperature 0, a fixed output length, a pinned model version, a checkpoint after every question.
- **Why:** cited answers can be checked for support (Gao et al., 2023). Models often reply in the wrong language without an explicit instruction (Chirkova et al., 2024; Liu et al., 2025). Filipino ability varies widely by model, so the choice is tested rather than assumed (Miranda et al., 2025).
- **Produces:** the answer, its citations, and a log line recording the route, unit IDs, tokens, latency, and the GPU or API model.

## What we test and how

The four specific objectives become five hypotheses, tested on nine conditions with paired statistics. Every reported result traces back to one row of the matrix below.

**Hypotheses**

- **H1, quality:** C7 answers more test questions correctly, with valid citations, than C1 (conventional RAG) and C2 (always R1).
- **H2, efficiency:** C7 matches C3 (always-translate) and C4 (always multi-step) on correctness while costing less per question, and stays within the preset cost margin of C1.
- **H3, language gap:** the English − Filipino correctness gap is smaller under C7 than under C1.
- **H4, language features matter:** C7 beats C6 (the complexity-only router) on Filipino questions.
- **H5, code-switching (exploratory):** for heavily code-switched Filipino questions, C7 picks R1 more often than for near-pure Tagalog ones, with no drop in correctness.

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

- **The judge model** is chosen by pilot (open models vs low-cost APIs) and must clear an agreement bar against human grades before it is trusted (Hada et al., 2024).
- **Humans** grade a stratified sample of about 15% of test answers, across condition, language, code-switch band and complexity.
- **Bias correction:** prediction-powered inference uses that human sample to correct the judge's scores (Saad-Falcon et al., 2024).
- **Three-family rule:** the judge, the generator and the question writer come from different families, since judges favor their own outputs (Panickssery et al., 2024).

**Statistics**

- **Paired comparisons:** every condition answers the same questions. Use McNemar's test for correct/incorrect outcomes, Wilcoxon signed-rank for scores, paired bootstrap 95% CIs, and Holm correction across comparisons (Dror et al., 2018; Koehn, 2004; Holm, 1979).
- **Language gap (H3):** a difference-in-differences of the English − Filipino gap, bootstrapped over seeds.
- **Code-switching (H5):** a mixed-effects logistic model, correct \~ condition × language + condition × code-switch band + (1 | seed) (Barr et al., 2013).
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

The question writer comes from a different model family than the generator and the judge.

**Six automatic checks** (a failure means regenerate, relabel or drop)

| Check | Passes when |
| --- | --- |
| Banned terms | The question contains none of its source article's banned terms |
| Necessity (L2, L3) | No single gold unit on its own covers all the answer points |
| Answerability | All the gold units together cover all the answer points |
| Near-duplicate | Similarity to every accepted question stays below about 0.90 |
| Language ID | The English reads as English; the Filipino reads as Tagalog |
| Band match | The measured code-switch ratio falls in the target band |

Word overlap with the source (ROUGE-L) is also recorded for every question. The 10% with the highest overlap get a human look, even if they passed.

**Human review**

- **Naturalness:** would a real person ask this, this way? Pass, fix or reject.
- **Pair equivalence:** do the English and Filipino versions ask the same thing?
- **Coverage:** every test question is reviewed; train and dev get a 20% sample (every item in M0).

**Out-of-scope items.** About 5% of seeds per split are generated from topics outside the corpus, such as labour, tax or criminal penalties. The correct behaviour is to abstain. A reviewer confirms that nothing in the corpus governs them.

**Code-switch bands.** Low is below 0.10, mid is 0.10–0.30, high is above 0.30: the share of English words, counting affixed English stems like *i-evict* as English. M0 tests these cut-offs; they are frozen before full-scale generation and pre-registered.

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

**Size and split (proposed)**

| Split | Seeds | Questions (English + Filipino) | Used for |
| --- | --- | --- | --- |
| Train | 240 | 480 | Silver labels and router training |
| Dev | 60 | 120 | Pilots and threshold tuning |
| Test | 100 | 200 | The final run, used once |

- **Group by primary source article:** every seed built on the same main article goes to the same split.
- **Keep pairs together:** both language versions of a seed stay in one split.
- **Stratify** by complexity level and code-switch band.
- **Report overlap:** the share of test gold articles that also appear in train gold.
- **M0 seeds** (about 50) all join train.

**Limitation.** Results describe performance on synthetic questions. Two robustness checks back the conclusions (see *Statistics* above), and testing on real user questions is future work.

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
| 1. Feasibility prototype | P0, thin P1–P3, M0.1–M0.2 | Parsing, scraping, generation quality, code-switch bands, compute budget | A thin end-to-end prototype on the whole Civil Code | LCO-style review (the M0 gate) |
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
| Waterfall | Royce (1970) himself called single-pass development risky and prescribed a pilot run first | Our components stay unknown until pilots run, so late discovery is likely | The sequential confirmatory run; "do it twice" as the basis for M0 |
| V-Model | Verification and validation at every level of design | Assumes a full specification up front; heavyweight | Traceability from research question to hypothesis, metric, sealed test and result |
| Agile / Scrum | Welcomes late change; sprints of a month or less (Beck et al., 2001; Schwaber & Sutherland, 2020) | Cannot protect a frozen protocol; no risk-analysis step. Its evidence base is rated very low (Dybå & Dingsøyr, 2008), and Scrum scored lowest on quality among student data-science teams (Saltz et al., 2017) | Backlog, definition of done, retrospectives |
| Prototyping | About 40% less code and 45% less effort, but less robust products (Boehm, Gray & Seewaldt, 1984) | A technique with no gates or risk ranking, not a full life cycle | Declaring M0 throwaway or evolutionary |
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
| Prototypes grown into products lose robustness | Boehm, Gray & Seewaldt (1984); Sculley et al. (2015) | M0's status (throwaway or evolutionary) is declared, and losing pilot code is deleted at the LCA gate |
| "Costly for small projects" | Repeated in blogs and slides; no peer-reviewed source found | We cite Boehm's own scope statement instead, and keep the gates light |

### Keeping it a real spiral

Boehm's look-alikes give the panel a test: a risk register that never changes which pilots run, gates that never say no, or leftover pilot code would make this a spiral in name only. So the proof is in the records we keep:

- dated revisions of the risk register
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

The design is locked except for four small items, and none of them blocks the M0 prototype. The reasoning behind each locked choice is in the Evidence tab.

**Locked (Oct 29 – Nov 2, 2026)**

| Area | Decision |
| --- | --- |
| Corpus | The Civil Code, the special laws the questions need, and every SC decision in a date window, civil or not |
| M0 corpus | The whole Civil Code and one year of decisions; M0 questions drawn from two or three Code books. RA 9653 and Rule 70 wait for full scale (changed 2026-11-04) |
| Languages | English, and natural Filipino with code-switching allowed, spread from near-pure Tagalog to heavy Taglish |
| Questions | Fully synthetic: two-stage guided generation, six automatic checks and human review; no hand-written questions |
| Code-switch bands | Fixed at 0.10 and 0.30; confirmed in M0, then frozen |
| Split | By primary source article, with an overlap report |
| Generator | Best quality per peso among open models (Colab G4) and low-cost APIs, then frozen |
| Judge | Best agreement per peso among open models and low-cost APIs, then validated against humans |
| Reviewers | A practicing lawyer adjudicates; UC College of Law students annotate, if they agree |
| Delivery | Prototype first (M0), then scale |
| Development model | Spiral (Boehm): four risk-driven loops with LCO-, LCA- and IOC-style gates; the evaluation freezes at the LCA gate |

**Still to decide**

- [ ] The decision date window for the full corpus (the prototype uses one year).
- [ ] The generator and judge shortlists, from current FilBench rankings and API prices.
- [ ] Reviewer commitments: the lawyer's time, and two student annotators.
- [ ] Pre-registered thresholds: the cost margin, the minimum correctness gain, and the judge-agreement bar.

**Risks**

| Risk | What we do about it |
| --- | --- |
| Generated questions echo source wording or favor one route | Two-stage blind generation, the banned-term check, human review of high-overlap items, and robustness reruns on the low-overlap half |
| Results may not transfer to real user questions | Stated as a limitation, backed by the robustness checks; testing on real questions named as future work |
| Validity flagging across the whole Code takes longer than planned | A first pass in M0 (the Family Code block plus source notes), finished at full scale |
| Colab falls back from the G4 to an A100, or compute units run out | Log the GPU per run, compare latency within one GPU type, checkpoint every question, budget from M0 measurements |
| An API model is updated or retired mid-study | Pin the dated version, run all conditions in one short window, save every raw response |
| The scraper is blocked or misses pages | Rate limits, a page cache, a failure log, and reported coverage |
| Parsing errors in irregular decisions | Fixed-size fallback, golden-file tests, and a reported fallback rate |
| The generator already knows the Civil Code | C0 measures it; report it either way |
| Always-translate (C3) ties the router (C7) | Still a result: compare their cost, especially on heavily code-switched questions |
| A small training set gives a noisy router | Simple models, cross-validation, escalation at low confidence |
| The judge misreads Filipino | The agreement bar, human grading of a sample, and PPI correction |

Ethics: every answer carries a not-legal-advice line, questions contain no personal data, and scraping follows each site's terms.
