# Evidence

## Decision log

Each design choice is listed with its evidence and the alternative it beat. Use this tab when a panelist asks "why this and not that?". Citations refer to your literature review unless they appear in the added references below.

**Data**

| Decision | Choice | Evidence | Alternative rejected, and why |
| --- | --- | --- | --- |
| Statute unit | One article, with metadata and a validity flag | Qin et al. (2024); Ma et al. (2024); Nghiem et al. (2026) | Fixed token chunks: they split rules from their exceptions |
| Decision unit | Facts, issues and ruling passages | Ma et al. (2024); Tran et al. (2026) | Whole decisions: they exceed encoder limits |
| Jurisprudence collection | Every decision in a date window, tagged after scraping | Cho et al. (2026); engineering judgment | Filtering by case type while scraping: unreliable |
| M0 statutes | The whole Civil Code, with first-pass validity flags | Engineering judgment: real distractors and early edge cases | A lease-only slice: it would flatter M0's retrieval numbers |
| M0 special laws | RA 9653 and Rule 70 wait for full scale; M0 indexes v0b (the Civil Code and 2025–2026 decisions) | Team decision, 2026-11-04 | Adding them to M0: a new corpus version and a new scrape before P1 could close |
| M0 corpus after the parser fixes | v0c: v0b's saved pages re-parsed with the fixed parser (`ingest decisions --pages-from v0b`); no new crawl | User decision, 2026-11-05. On the 14 saved decisions, the old and new parser differ only where the fixes say: 4 decisions change (one `cite_id`, recovered G.R. numbers, cleaner captions, ruling sub-headings kept `ruling`), 10 are identical | A new crawl (v0c from LawPhil): it would mix the fixes with whatever LawPhil changed since 2026-11-03, so no difference could be traced to its cause; the full-scale v1 crawl does that job. Keeping v0b for M0: its mislabelled rulings would distort the M0 retrieval check and the reviews |
| Retriever | Hybrid BM25 + bge-m3, fused with RRF | Zhang et al. (2021, 2023); Chen et al. (2024a); Cormack et al. (2009) | Dense only: inconsistent against BM25 across languages |

**Routing**

| Decision | Choice | Evidence | Alternative rejected, and why |
| --- | --- | --- | --- |
| Router signals | Complexity + language ID + code-switch ratio | Jeong et al. (2024); Tiopes et al. (2026); Marina et al. (2025) | Binary language ID: hides the Taglish middle ground |
| Router model | Logistic regression or random forest | Marina et al. (2025); Tiopes et al. (2026) | A fine-tuned classifier: needs more data than the study has |
| Router labels | Silver labels from outcomes, with a complexity fallback | Jeong et al. (2024) | Hand-assigned routes: slow and subjective |
| When to decide | Before generation | Jeong et al. (2024); Marina et al. (2025) | Reflection or low-confidence tokens (Asai et al., 2024; Jiang et al., 2023): need training or token probabilities |
| Code-switch ratio as a router feature | English ÷ (English + Tagalog) for every question, so English is about 1 and near-pure Tagalog about 0; no counted words: 1 for `en`, 0 for `fil` (decided 2026-11-12) | Design's expected policy reads one scale, how English the question is (heavy Taglish may not need R2); the ratio's own definition (Build specs, *Code-switch ratio*) and Testing's fixture (a pure-English question → 1) | Forcing 0 for English (the spec's first wording): English would share pure Tagalog's value, so a linear router would need `lang` to undo it. C6 uses neither feature, so only C5 and C7 are affected |
| Legal-term glossary (`n_legal_terms`) | The 36 fixed legal words of *Banned terms* plus 74 everyday Civil Code words in English and Filipino, hand-made for the M0 books and listed in CONVENTIONS; persona words left out (decided 2026-11-12) | Design: glossary hits as a complexity signal (Jeong et al., 2024; Marina et al., 2025: cheap external features). Prompt set v2 bans the 36 fixed words from every generated question, so they alone would give about 0 everywhere | The fixed lists alone: a constant feature, no information. A glossary drawn from the corpus: the statute records keep Title and Chapter numbers, not their names. Persona words: Stage B is given the persona, so they would measure the generation plan, not the asker |

**Retrieval and context**

| Decision | Choice | Evidence | Alternative rejected, and why |
| --- | --- | --- | --- |
| Routes | R1 single-step, R2 cross-lingual bridge, R3 multi-step with citation links | Lewis et al. (2020); Artetxe et al. (2023); Asai et al. (2021); Trivedi et al. (2023); Xu et al. (2025) | A no-retrieval route: legal answers must cite (Mallen et al., 2023; Magesh et al., 2025) |
| R2 search aids | Rewrite, optionally with HyDE; generated text is never evidence | Ma et al. (2023); Gao et al. (2023); Wang et al. (2023) | Feeding generated text to the generator: unverifiable |
| Context | One fixed budget, strongest first | Liu et al. (2024) | Route-specific budgets: they confound the comparison |
| C1's code path | R1's code with `retrieval.mode: dense_only`: the dense list alone, no BM25 and no fusion (decided 2026-11-13) | Design: C1 is "dense top-k on the raw question", the standard baseline. RRF over one list is a strictly decreasing function of rank (1 ÷ (60 + rank)), so the order is the dense order exactly (checked by a test); sharing the search code means C1 and C2 differ only in the BM25 list and fusion, which is the comparison H1 makes | A separate C1 retriever: two copies of the dense search could drift apart, and a difference between C1 and C2 could then come from the code rather than from hybrid retrieval |
| C1's logged route | `none`, as for C0 (decided 2026-11-13) | Build specs: C1 has "no fusion, no routing"; the schema already allows `none`. P5's silver labels and C8 read only C2–C4, whose routes are fixed, so nothing reads C1's route | `R1`: it would imply a router chose R1, and the route counts in P8's router analysis would mix C1 in with C2 |
| Reranker before P4.2 | Only `off` is accepted; any other value stops `run` before it registers (decided 2026-11-13) | P4.2 decides whether to rerank and with which model; no model is named or pinned yet (Design, *How the models are chosen*) | Accepting a model name now: a run could load an unchosen, unpinned model, and the registry row would not show it |

**Generation and judging**

| Decision | Choice | Evidence | Alternative rejected, and why |
| --- | --- | --- | --- |
| How models are chosen | From the literature and benchmark data under the role-family rule, then each role's output checked against human judgment before use; no selection pilots. Each choice names its basis: literature, benchmark data, model card, our data or engineering judgment (Design, *How the models are chosen*; decided 2026-11-06) | Miranda et al. (2025); Montalan et al. (2025); Susanto et al. (2025, SEA-HELM); FilBench shows rankings shift between tasks, so the leaderboard only decides which models are tried | Selection pilots (a six-arm generator contest): the contribution is the architecture, every condition runs with every generator, and pilots this small (±7–9 points) mostly measure noise |
| Generators | Gemma 4 31B, SEA-LION v4.5 27B and its base Qwen 3.6 27B, all on the G4, tested as a co-equal set | SEA-HELM TL snapshot 2026-09-18: Gemma 4 31B is tied with #1 in all 16 views where it appears and is on the price frontier. General vs regional is a FilBench/Batayan axis; SEA-LION v4.5's card names Qwen3.6-27B as its base (MIT), so the pair isolates regional tuning | One generator: the result could be a property of that model. Closed frontier models: tied with Gemma on the leaderboard at 15–100× the price; the gap is a stated limitation |
| Router per generator | C6 and C7 are trained separately for each generator, on its own train runs | Engineering judgment: silver labels depend on which model answered (Jeong et al., 2024, label from outcomes) | One router trained on Gemma and reused: Gemma becomes special again, and a weak result on Qwen could not be told apart from poor transfer |
| Primary analysis across generators | One test per hypothesis on all three generators' answers (paired bootstrap over seeds, Holm across hypotheses); each generator's estimate reported as a consistency check | Dror et al. (2018); Koehn (2004); Holm (1979) | Separate tests per generator: three times the tests, weaker each, and a 2-of-3 outcome is hard to interpret |
| Thinking mode | Off for all three generators | SEA-HELM: Gemma 4 31B loses 1.3 points without thinking (inside the CI); SEA-LION v4.5 leads its base 73.28 vs 67.43 with thinking off and ties it with thinking on. Engineering judgment: thinking off costs 2–3× less G4 time, repeats more reliably, and keeps each condition's cost (H2) about retrieval rather than reasoning length | Thinking on: costlier and noisier for a difference the leaderboard can't see, and it would hide the regional difference |
| Decoding | Temperature 0 unless more than 2% of M0-run answers loop or hit the cap; otherwise the model card's sampling with a fixed seed | Gemma 4 and Qwen 3.6 model cards (read 2026-11-06) recommend sampling at temperature 1.0 in thinking mode and warn of repetition | Temperature 0 unconditionally: may loop |
| Output contract | Unit-ID citations, the question's language, abstention | Gao et al. (2023); Chirkova et al. (2024); Liu et al. (2025); Chen et al. (2024b) | Free-form answers: cannot be verified |
| Judge | Muse Glimmer 30B on the G4, used if κ with human grades ≥ 0.70 overall and ≥ 0.60 on Filipino; fallbacks in order: gpt-oss-120b, the pair, DeepSeek V4 Pro (hosted); PPI-corrected | Hada et al. (2024); Landis and Koch (1977) for the κ bands; Verga et al. (2024) on panels from disjoint families; Angelopoulos et al. (2023) and Saad-Falcon et al. (2024) for the correction. Muse Glimmer's card lists LLM-as-a-judge as an intended use | An unvalidated judge: leans high in Filipino. A hosted judge by default: about ₱4,700–16,200 more, and hosted models change under the same name (Chen et al., 2023) |
| Question writers | GLM 5.2 and MiniMax M3, half the seeds each, each checking the other's seeds; qualified by five bars at M0 scale (about 50 seeds on v0c) | Hosted open-weight models from families used nowhere else; SEA-HELM Cultural scores 77.0 and 74.6 (the Cultural score as a guide to natural questions is our inference, checked by human ratings). Two writers: synthetic test collections can be biased toward LLM-based systems (Rahmani et al., 2024). Cross-checking avoids self-preference (Panickssery et al., 2024) | Muse Glimmer as a writer: lowest Cultural score (67.2) of the three, and Meta is needed as a judge family. One writer: its style would run through the whole set |
| Relevance labels for pooling | A judge model labels test pools if it matches the law students on 200 dev pairs; students label a 20% sample | Thomas et al. (2023): LLM labels "as good as human labellers" at Bing; Upadhyay et al. (2024): LLM labels reproduce the system rankings of TREC Deep Learning 2019–2023 | Fully human pooling: about 120 student hours at 200 test seeds |
| Model families | Writing, answering and judging use separate families. Same family = same organization, a fine-tune/distillation/merge of the other or a shared base, or documented training on the other's outputs (Design) | Panickssery et al. (2024); Zheng et al. (2023) on self-enhancement bias; Li et al. (2025): same model, inheritance and same family all bias the judge toward the generator's data; model cards read 2026-11-06 (SEA-LION v4.5: Qwen base and teacher; Muse Glimmer: distilled from Meta's Muse Spark) | One family throughout: self-preference and circular questions. Counting only the developer: a fine-tune would hide its base's family |

**Evaluation**

| Decision | Choice | Evidence | Alternative rejected, and why |
| --- | --- | --- | --- |
| Question set | Fully synthetic: two-stage blind generation, six automatic checks, human review | Rahmani et al. (2024); Zheng et al. (2025); Montalan et al. (2025) | Hand-written questions: too slow for the timeline; unguided generation: inflated retrieval; translated Filipino: translationese |
| Split | By primary source article, with an overlap report | Engineering judgment: keeps test articles out of tuning and router training | Seed-only split: articles in test would also have shaped tuning |
| Code-switch bands | Fixed at 0.10 and 0.30, confirmed in M0, then frozen | Montalan et al. (2025); engineering judgment | Data-driven thirds: balanced, but hard to interpret or pre-register |
| Level mix | A third per level in every split, fixed before any data; M0 reports the route mix but changes nothing | User decision, 2026-11-06. Engineering judgment: equal coverage of each complexity level; a rare route is handled by the router's balanced class weights | Rebalancing the levels after M0: changing the test mix after seeing which routes win could inflate H1 and H2. A train-only safety valve: considered, not adopted |
| Robustness | Main comparisons rerun on the low-overlap half, on unedited questions, and on each writer's half | Zheng et al. (2025) | A human-written replication set: dropped for time |
| Test size | 150–200 test seeds, set at the M0 gate from the M0 run's measured disagreement rates | Paired-proportion power (Connor, 1987): at 15–25% discordant pairs and Holm α 0.025, H1 can detect about 7–9 points with one generator (less across three); H3's gap change about 9–12 | 100 seeds: H1 could only detect 10–12 points. A fixed 200 without measuring: may cost about 33 human hours per 50 seeds more than the power needs |
| Human grading sample | Every answer for a stratified 10% of test seeds, all conditions and generators, blind | Angelopoulos et al. (2023) and Saad-Falcon et al. (2024): PPI; engineering judgment: a paired sample corrects the differences the hypotheses test, and grading many answers per question halves the minutes per answer | 15% of answers by condition: unpaired, and it covered one pipeline for the same hours |
| Delivery | Two passes through one runbook: M0 scale on the v0 corpus, then full scale on v1 | User decision, 2026-11-06; Royce (1970) and Boehm (1988) on a pilot pass first. The M0 pass runs on v0c while v1 waits for its date window, terms and reviewers | Full scale from the start (briefly adopted the same day): the code would meet real data first on thesis data, and test size would rest on assumptions |
| Gold labels | Generation source + pooled judgments, lawyer-adjudicated | Voorhees and Harman (2005); Cho et al. (2026) | Exhaustive judging: infeasible |
| Pre-registration | Plan and thresholds locked before the test run | Magesh et al. (2025) | Deciding the analysis after seeing results |
| Statistics | Paired tests, bootstrap CIs, Holm correction, difference-in-differences, mixed model | Dror et al. (2018); Koehn (2004); Barr et al. (2013); Holm (1979) | Unpaired tests: they ignore the paired design |
| Development model | Spiral: four risk-driven loops; the evaluation freezes at an LCA-style gate | Boehm (1988, 2000); Boehm & Port (2001); Amershi et al. (2019); Nosek et al. (2018) | Agile/Scrum: cannot protect a frozen protocol; Waterfall: no early learning loop; CRISP-DM: not a software life cycle |

**Implementation (M0 code, Sessions 1–2, 2026-11-03)**

These choices come from building the skeleton and the scoring code. Most of them rest on engineering judgment and serve three goals:

- every reported number can be rebuilt exactly from the raw logs;
- mistakes stop the run instead of quietly skewing results;
- each metric and test measures what the hypothesis states.

*Reproducibility*

| Decision | Choice | Evidence | Alternative rejected, and why |
| --- | --- | --- | --- |
| RRF arithmetic | Exact fractions; ties broken by best rank, then `unit_id` | Cormack et al. (2009) for RRF; engineering judgment for exactness | Floating-point sums. Their result depends on the order the lists are added (e.g. `(0.1 + 0.2) + 0.3 ≠ 0.1 + (0.2 + 0.3)`), so equal scores can compare unequal. The tie-break rule then never applies, and a rescore can disagree with the live run |
| Config identity | Hash the merged config (`base.yaml` plus the condition file) as canonical JSON | Engineering judgment | Hashing the condition file alone. Editing `base.yaml` (e.g. the budget) would leave two differently configured runs with the same hash, and the registry couldn't tell them apart |
| Condition label | A `condition` key inside each config | Engineering judgment | Taking it from the file name. That lives outside the hashed content, and it breaks for copied files and for `frozen_v1.yaml` |
| Run IDs | condition\_split\_date\_commit. A resumed run keeps its ID; a new run that would collide gets `_2`, `_3` | Engineering judgment | Refusing the second run: it blocks legitimate same-day reruns such as the P6.2 determinism check. Adding a timestamp to every ID: longer IDs, and a resumed run would no longer match its own log |
| Run registry | Register before running; refuse duplicate run IDs; rewrite the file in one atomic step; `registry init --dummy` for the G0 row | Runbook rule 2 | Writing the row at the end. A crashed run would leave no trace, and a half-written CSV could corrupt the record |

*Failing loudly*

| Decision | Choice | Evidence | Alternative rejected, and why |
| --- | --- | --- | --- |
| Record schemas | Typed records that reject unknown fields and bad values | Testing tab: scoring bugs change conclusions without raising an error | Plain dictionaries. A typo such as `recal_at_5` would make a question look gold-less and drop it from averages without any error, and `r3` vs `R3` would split one route into two groups |
| Config keys | Unknown keys stop the run, naming the dotted path | Engineering judgment | Ignoring them. A typo such as `per_list: 10` would leave the default of 20 in place, and you would believe a setting was tuned when it never changed |
| Test-split seal | Reading any `test_*` file fails unless the code passes `sealed_test_ok=True` | Runbook rule 1; CLAUDE.md rule 4 | A written rule alone. It's easy to break by accident (a script that loads every `*_v1.jsonl`); the explicit flag makes every legitimate test read easy to find and audit |
| Test LLM | A stub with fixed, clearly fake replies; the answer stub cites its first source or replies `INSUFFICIENT:` | CLAUDE.md rule 3 | Real models in tests. They cost money, need the network, and vary between runs, so a failure couldn't separate a code bug from model behaviour |

*Measuring the claim*

| Decision | Choice | Evidence | Alternative rejected, and why |
| --- | --- | --- | --- |
| Retrieval metric unit | Map units to `cite_id` and keep only each one's first appearance; score the fused ranking rebuilt from the logged lists | Gold is defined by `cite_id` (Build specs); engineering judgment | Scoring raw units. Gold behind a split article drops in rank because of how the text was split, not retrieval quality (rank 4 vs rank 2 in the worked example), which confounds condition comparisons. Scoring `context_units` won't work either, since the budget caps it at 8 and recall@10 can't be computed |
| Citation "in force" | A cited statute counts as in force unless it is `repealed`; `amended` and `unverified` count as in force | Testing tab: the check exists to flag citations of repealed articles | Only `in_force` counts. In M0 most articles are `unverified` (first-pass flags only), so almost every citation would score as not in force and the column would carry no signal. Amended articles are still law |
| Answer points | Each point stores the `cite_id` it rests on | Engineering judgment, for the necessity check (P2.4) | Plain strings. They lose which source backs which point, so an L2 seed that really needs only one source is harder to spot and review |
| Bootstrap unit | Resample seeds, so the EN and FIL versions move together | Build specs (Statistics); Koehn (2004) for paired bootstrap | Resampling questions. That breaks the EN–FIL pairing, so seed difficulty leaks back into the H3 difference and the interval comes out the wrong width |
| McNemar variant | Exact binomial below 25 discordant pairs; otherwise chi-square with continuity correction | Build specs; Dror et al. (2018). Tests use the worked example in Agresti's *Categorical Data Analysis* | Chi-square throughout: unreliable with few discordant pairs. Uncorrected chi-square for large counts is also acceptable; with large counts the two hardly differ |
| Multiple comparisons | Holm step-down adjustment | Holm (1979) | No correction. Six tests at α = 0.05 give a 1 − 0.95⁶ ≈ 26% chance of at least one false positive. Bonferroni controls the same error but has less power |

**Implementation (P1.6–P1.7, Session 3, 2026-11-04)**

| Decision | Choice | Evidence | Alternative rejected, and why |
| --- | --- | --- | --- |
| Index sanity check | Automatic known-item check: units drawn per stratum with the project seed, each searched with its first 12 words; pass at top 5 by `cite_id` | Known-item search with simulated queries (Azzopardi et al., 2007); the question set is fully synthetic (Rahmani et al., 2024) | Hand-written sanity questions. They break the "nothing hand-written" rule, and "a plausible unit in the top 5" needs a judgment call. A known item has exactly one right answer |
| Dense index check | The dense index passes when each sampled unit's whole text ranks it first (self-retrieval); its first-12-words results are a diagnostic (user decision, 2026-11-04) | v0b: dense passed 33 of 40 on first words. All 7 misses had openings that say little about their unit (mean word IDF 3.09 vs 3.82), while 31 of the 33 passes were rank-1 exact hits | Keeping the first-words bar for dense: it tests exact wording, which dense retrieval does not model. Checking only size and IDs: that does not show each row is its own unit's embedding |
| Known-item eligibility | A unit whose 12-word opening occurs, as BM25 tokens, in 5 or more units of other `cite_id`s is not drawn (user decision, 2026-11-05) | v0c: `GR-262376:ruling:2` opened with the elements of trafficking in persons, found in 7 passages; it ranked 12th behind 5 other decisions quoting the same law | Loosening the BM25 bar to top 10: weaker for every unit. Excluding any opening quoted anywhere: would drop the Civil Code articles that decisions quote, the units the thesis needs most |
| BM25 | Own code: Okapi BM25 with Lucene's IDF, k1 = 1.2, b = 0.75, Lucene's English stopwords, no stemming; k1 and b applied at query time | Robertson and Zaragoza (2009) | `rank_bm25`: an IDF quirk (an epsilon floor for common terms) and no active maintenance. `bm25s`: adds scipy. A library hides the formula the hand-computed test checks |
| BM25 files | JSON and JSONL with integers only, sorted, no timestamps | Engineering judgment: the same bytes on Windows and Linux, so a rebuild can be checked by hash | Pickle: tied to the Python version and unsafe to load. `.npz`: fine, but not readable by eye |
| One BM25 index | Statute units and decision passages share one index | Build specs: R1's lists are "BM25 on the question"; assembly fills articles and passages separately | Two indexes: two IDF scales, and an extra list in fusion that the spec doesn't have |
| Dense packages | sentence-transformers and faiss-cpu, as the optional extra `dense` | Engineering judgment: torch is large and CI has no GPU | Installing them always: slow CI on two OSes for code CI can't run. FlagEmbedding: more dependencies for the same dense vectors |

**Implementation (P2.1–P2.4a, Session 4, 2026-11-06)**

| Decision | Choice | Evidence | Alternative rejected, and why |
| --- | --- | --- | --- |
| Code-switch word rule (D4) | Lopsided frequency rule (B′): Tagalog only when Filipino Zipf ≥ English + 1.0, or on a 24-word homograph list; an affixed English stem is English; a close call is English; lingua for leftovers | wordfreq 3.1.1: 1,523 frequent Filipino-list words (Zipf ≥ 4) lie within 1.0 of English, nearly all English words used in Taglish (*security* 4.30 vs 5.20, *file* 4.38 vs 4.75). The rule gets every fixture right, and the brief's sample question gives 5 ÷ 18 = 0.28, matching the hand count | The spec's first rule (Tagalog list first, ties to Tagalog): *the* and *contract* would count as Tagalog. A symmetric margin (the brief's B): Taglish's English words would fall to single-word language ID and count as unknown. Language ID on every word: lingua scored *security* 0.66, *mag-apply* 0.52 |
| Generated question types (D5) | Four defined types (definition, permission, procedure, consequence); `other` stays a router feature | Engineering judgment: an instruction "QUESTION TYPE: other" tells the writer nothing, and P3.1's type feature can only be checked against a defined type | Five types with `other`: about 10 questions with no type to check |
| Personas (D5) | Chosen by the primary article's Title | Engineering judgment: a persona that doesn't fit its article ("borrower" on a sales article) gets the question rejected as unnatural, which would count against the writer for a planning fault | Personas per book: allows such mismatches |
| Out-of-scope topics at M0 (D7) | Five administrative topics nothing in v0c governs | v0c corpus card: 214 of 293 decisions cite no Civil Code article and 56 have criminal captions, so labour, tax and criminal questions might be answerable from the corpus | Design's labour, tax and criminal examples: "should abstain" becomes arguable. Cost of the choice: abstention looks easier than it is (an open question for full scale) |
| Route to MiniMax M3 | OpenRouter, pinned to MiniMax with fallbacks off; a reply from any other provider stops the run (user decision, 2026-11-07) | MiniMax's API needs a US$25 minimum top-up; OpenRouter's is $5, and it lists MiniMax as a provider of `minimax/minimax-m3` at MiniMax's own price ($0.30 / $1.20 per 1M tokens). OpenRouter doesn't log prompts by default or train on them (its FAQ and terms, read 2026-11-07) | MiniMax's M Plan subscription: only M3.1-Flash (a different model), "designed for individual, interactive developer use". Waiting for the $25: delays G2a. GLM writing every seed: no cross-checking writer |
| One writer at M0 scale (2026-11-10) | GLM 5.2 writes all 55 M0 seeds and runs its own LLM checks, in a new questions version `v0b` made by `questions reassign`; `v0` is kept unchanged (user decision) | OpenRouter declined every card from 2026-11-07 to 2026-11-10, including after a completed OTP; the bank found nothing wrong on its side; other users reported the same on OpenRouter's Discord; two tickets and an email got no reply. By then GLM had written its 28 seeds (Stage A and B) and MiniMax 27 (Stage A only; about US$0.12 of calls by the token counts, which OpenRouter allowed before any payment). M0 results are design evidence, never thesis results, and two blind raters rate every M0 seed | Waiting for OpenRouter: no date, and it blocks gate G2a. DeepInfra's copy of M3 (the 2026-11-07 fallback): FP8 instead of the published BF16 weights, a new host to check and an ETHICS row, for a pilot. GLM writing only MiniMax's Stage B: one seed would mix two writers. Cost of the choice: no cross-check at M0 scale, and MiniMax M3 is not qualified; it must clear the writer bars on its own seeds before writing at full scale |
| Blind rating | Two raters per seed; the third settles disagreements in their own tab; seed IDs numbered in shuffled order | Self-preference and rater bias favour a known source (Panickssery et al., 2024); alternating writers would otherwise make a seed's ID give away its writer | Settling in the shared `review` tab: the settler would see the other two ratings and the writer column |

**Writer check and prompt set v2 (P2.4a, 2026-11-12)**

| Decision | Choice | Evidence | Alternative rejected, and why |
| --- | --- | --- | --- |
| Writer decision on `v0b` | GLM 5.2 missed two bars, so the rule applies as frozen: one prompt revision (set `v2`), 20 new seeds (`v0d`), then the team decides. The bars are not changed | RS-08 (ac-navalta/lexroute-ph#32): first-try pass 53% (≥ 60%), tries 1.28, band 87%, rejected EN 3% / FIL 5%, equivalent 64% (≥ 85%); the reject and equivalence counts were recomputed by hand from the dropdowns | Moving a bar after seeing the result: it would make the gate meaningless |
| Equivalence: a shared brief | Stage A also writes `ask` and 2–3 `key_facts`; both Stage B calls receive them and still write separately (user decision) | 14 of 39 pairs not equivalent. In nearly all, each version kept different facts (S0004: the Filipino drops the trademark ruling; S0040: the English invents "ownership papers"). The two v1 Stage B prompts each chose "facts they would mention" on their own. Naturalness was good (3% / 5% rejected), so the separate writing worked for that | Showing the Filipino call the English question: likely aligns them, but invites translated Filipino, the risk separate writing exists to avoid. One call for both versions: the same risk, plus a call-log and schema change |
| The miss does not rest on rater strictness | v0b ratings kept as given; RG-03 gets real examples (S0001 *yes*, S0004 and S0034 *no*) and a `background only:` note, so the rerun can report equivalence both ways | Of the 14 pairs: 9 drop or add a fact that changes the answer, 3 differ only in background, 2 are borderline. Counting all 5 as equivalent gives 30 / 39 = 77%, still under 85% | Re-rating v0b after seeing the result: biased. Leaving RG-03 unchanged: raters read "missing context" as *no* even when the answer is the same |
| Banned terms from set v2 | Only multi-word TF-IDF terms, the heading and its two-word terms, the legal role words, and a fixed list of 15 terms of art | RS-06 (ac-navalta/lexroute-ph#29): S0007 dropped on *damage*, *fault*, *negligence*; S0016 on *materials*, *built*, *land*, *owner*, *value*: words a lay question can hardly avoid. Copying is still caught by the ROUGE-L overlap check and the top-10% read | Keeping single TF-IDF words with a general-English stop list: needs a word list chosen by hand or a download, and still guesses which words are everyday |
| L3 seeds that need both sources | (A) Leave out a passage that repeats 12+ consecutive words of its article; (B) Stage A must give an L3 point on how the court applied the rule, and an article point the passages do not state. The necessity check is unchanged (user decision: A and B together) | The 7 dropped L3 seeds of v0b: longest runs of the article's words in their passages were 40, 15, 14 and 21 (quotes or restatements: S0055, S0006, S0054, S0002) and 6, 5 and 2 (paraphrases: S0008, S0019, S0003). In every one, the article's answer point restated the rule that the decision also states. On corpus v0c, 51 of Book IV's 152 L3 pairs, 12 of Book III's 23 and 5 of Book II's 25 have a quoting passage; after the filter 111, 15 and 20 pairs are left, with 67, 9 and 16 articles not used in `v0b` (the rerun needs 4, 1 and 1). Book III loses 35% of its pairs: check its v1 pool before the full-scale plan | Loosening necessity so a decision always counts as needed: L3 would mean "a decision is involved", not "both are needed", which weakens what the R3 comparison can claim |
| Band cut-offs | Keep 0.10 and 0.30 (P2.4a step 4) | Band hits within two tries: low 95%, mid 79%, high 88%; PASS seeds 15 / 12 / 12. The four mid seeds that missed (try-3 ratios 0.31, 0.41, 0.09, 0.04) split two above, two below, so neither cut-off is misplaced | Adjusting: the rule allows one adjustment, and mid's per-band shortfall is under one seed (16 of 19 would be 84%) |
| Mid band wording (set v2) | The Filipino prompt gives each band as English words per 15-word question (low ≤ 1, mid 2–4, high ≥ 5) | Short questions make one word swing the share: S0015 was 4 English words in 13 (0.31), one word from mid | Leaving the v1 wording ("some English words"): it gives no size |
| Rerun version name | Questions `v0d`; there is no questions `v0c` | Corpus v0c already has the name: `--version v0c --corpus v0c` would read as a typo, and "v0c" would mean two things in run sheets | `v0c`, the next letter: shorter, but ambiguous wherever a sentence says "v0c" |
| Rerun grid | 20 in-scope seeds, thirds by level (7 / 7 / 6), no out-of-scope, no primary article reused from v0b | Keeps the bars comparable with v0b's level mix. 6 L3 seeds is a thin test of the L3 fix; the team may weight the 20 toward L3 instead | More L3 seeds: a better test of change (A)+(B), but the first-try and equivalence bars would then be measured on a different mix |

## References added beyond the review

These sources back decisions your review did not cover yet. Everything else cited in this doc is already in your review.

**Checked against the publisher or ACL Anthology page**

- Artetxe, M., Goswami, V., Bhosale, S., Fan, A., & Zettlemoyer, L. (2023). Revisiting machine translation for cross-lingual classification. In *Proceedings of EMNLP 2023* (pp. 6489–6499). [https://doi.org/10.18653/v1/2023.emnlp-main.399](https://aclanthology.org/2023.emnlp-main.399)
- Asai, A., Kasai, J., Clark, J., Lee, K., Choi, E., & Hajishirzi, H. (2021). XOR QA: Cross-lingual open-retrieval question answering. In *Proceedings of NAACL-HLT 2021*. [https://doi.org/10.18653/v1/2021.naacl-main.46](https://aclanthology.org/2021.naacl-main.46/)
- Gao, T., Yen, H., Yu, J., & Chen, D. (2023). Enabling large language models to generate text with citations. In *Proceedings of EMNLP 2023* (pp. 6465–6488). [https://doi.org/10.18653/v1/2023.emnlp-main.398](https://arxiv.org/abs/2305.14627)
- Magesh, V., Surani, F., Dahl, M., Suzgun, M., Manning, C. D., & Ho, D. E. (2025). Hallucination-free? Assessing the reliability of leading AI legal research tools. *Journal of Empirical Legal Studies, 22*, 216–242. [Stanford Law page](https://law.stanford.edu/publications/hallucination-free-assessing-the-reliability-of-leading-ai-legal-research-tools)
- Panickssery, A., Bowman, S. R., & Feng, S. (2024). LLM evaluators recognize and favor their own generations. *NeurIPS 2024*. [arXiv:2404.13076](https://arxiv.org/abs/2404.13076)
- Rahmani, H. A., Craswell, N., Yilmaz, E., Mitra, B., & Campos, D. (2024). Synthetic test collections for retrieval evaluation. In *Proceedings of SIGIR '24*. [https://doi.org/10.1145/3626772.3657942](https://arxiv.org/abs/2405.07767)

**Checked 2026-11-06 against arXiv abstract pages or Crossref** (added with *How the models are chosen*)

- Angelopoulos, A. N., Bates, S., Fannjiang, C., Jordan, M. I., & Zrnic, T. (2023). Prediction-powered inference. *Science, 382*(6671), 669–674. https://doi.org/10.1126/science.adi6000
- Chen, L., Zaharia, M., & Zou, J. (2023). How is ChatGPT's behavior changing over time? arXiv:2307.09009. https://arxiv.org/abs/2307.09009 *(cite the journal version if one exists; none was shown on the arXiv page)*
- Connor, R. J. (1987). Sample size for testing differences in proportions for the paired-sample design. *Biometrics, 43*(1), 207–. https://doi.org/10.2307/2531961 *(Crossref gives the first page only; confirm the end page, likely 211, on JSTOR)*
- Landis, J. R., & Koch, G. G. (1977). The measurement of observer agreement for categorical data. *Biometrics, 33*(1), 159–174. https://doi.org/10.2307/2529310 *(end page and the κ labels, 0.61–0.80 "substantial", confirmed through a secondary source; check the original table)*
- Li, D., Sun, R., Huang, Y., Zhong, M., Jiang, B., Han, J., Zhang, X., Wang, W., & Liu, H. (2025). Preference leakage: A contamination problem in LLM-as-a-judge. *ICLR 2026*. arXiv:2502.01534. https://arxiv.org/abs/2502.01534
- Susanto, Y., Hulagadri, A. V., Montalan, J. R., Ngui, J. G., Yong, X. B., Leong, W., Rengarajan, H., Limkonchotiwat, P., Mai, Y., & Tjhi, W. C. (2025). SEA-HELM: Southeast Asian holistic evaluation of language models. arXiv:2502.14301. https://arxiv.org/abs/2502.14301 (leaderboard: https://leaderboard.sea-lion.ai)
- Thomas, P., Spielman, S., Craswell, N., & Mitra, B. (2023). Large language models can accurately predict searcher preferences. arXiv:2309.10621. https://arxiv.org/abs/2309.10621 *(the arXiv page names no venue; confirm whether to cite SIGIR 2024)*
- Upadhyay, S., Pradeep, R., Thakur, N., Craswell, N., & Lin, J. (2024). UMBRELA: UMbrela is the (open-source reproduction of the) Bing RELevance Assessor. arXiv:2406.06519. https://arxiv.org/abs/2406.06519
- Verga, P., Hofstätter, S., Althammer, S., Su, Y., Piktus, A., Arkhangorodsky, A., Xu, M., White, N., & Lewis, P. (2024). Replacing judges with juries: Evaluating LLM generations with a panel of diverse models. arXiv:2404.18796. https://arxiv.org/abs/2404.18796
- Zheng, L., Chiang, W.-L., Sheng, Y., Zhuang, S., Wu, Z., Zhuang, Y., Lin, Z., Li, Z., Li, D., Xing, E. P., Zhang, H., Gonzalez, J. E., & Stoica, I. (2023). Judging LLM-as-a-judge with MT-Bench and Chatbot Arena. *NeurIPS 2023 Datasets and Benchmarks Track*. arXiv:2306.05685. https://arxiv.org/abs/2306.05685

**Standard references cited from memory: confirm page numbers and DOIs before submission**


- Lewis, P., et al. (2020). Retrieval-augmented generation for knowledge-intensive NLP tasks. *NeurIPS 33*.
- Kwon, W., et al. (2023). Efficient memory management for large language model serving with PagedAttention. *SOSP '23*. (This is the vLLM paper.)
- Voorhees, E. M., & Harman, D. K. (Eds.). (2005). *TREC: Experiment and evaluation in information retrieval*. MIT Press. (This is the source for pooling.)
- Robertson, S., & Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond. *Foundations and Trends in Information Retrieval, 3*(4), 333–389.
- Azzopardi, L., de Rijke, M., & Balog, K. (2007). Building simulated queries for known-item topics: An analysis using six European languages. *SIGIR '07*.
- Cormack, G. V., Clarke, C. L. A., & Büttcher, S. (2009). Reciprocal rank fusion outperforms Condorcet and individual rank learning methods. *SIGIR '09*.
- Nogueira, R., & Cho, K. (2019). Passage re-ranking with BERT. arXiv:1901.04085.
- Press, O., Zhang, M., Min, S., Schmidt, L., Smith, N. A., & Lewis, M. (2023). Measuring and narrowing the compositionality gap in language models. *Findings of EMNLP 2023*.
- Joulin, A., Grave, E., Bojanowski, P., & Mikolov, T. (2017). Bag of tricks for efficient text classification. *EACL 2017*.
- Dror, R., Baumer, G., Shlomov, S., & Reichart, R. (2018). The hitchhiker's guide to testing statistical significance in natural language processing. *ACL 2018*.
- Koehn, P. (2004). Statistical significance tests for machine translation evaluation. *EMNLP 2004*.
- Barr, D. J., Levy, R., Scheepers, C., & Tily, H. J. (2013). Random effects structure for confirmatory hypothesis testing: Keep it maximal. *Journal of Memory and Language, 68*(3).
- Holm, S. (1979). A simple sequentially rejective multiple test procedure. *Scandinavian Journal of Statistics, 6*(2), 65–70.

List the pre-2021 entries as methods references, outside your 50-paper count.

**Citation key fixes for the review**

- Chen et al. (2024a) is M3-Embedding; Chen et al. (2024b) is RGB.
- Li et al. (2025a) is BordIRLines; Li et al. (2025b) is LexRAG.
- Cite SLR as Ma et al. (2024), the year of its journal issue.

**References for the development model section**

Taken from the evidence report *Spiral model evidence for LexRoute*, which records each entry's verification status. Entries marked *confirm* need checking on the publisher's site before submission.

- Amershi, S., Begel, A., Bird, C., DeLine, R., Gall, H., Kamar, E., Nagappan, N., Nushi, B., & Zimmermann, T. (2019). Software engineering for machine learning: A case study. In *2019 IEEE/ACM 41st International Conference on Software Engineering: Software Engineering in Practice (ICSE-SEIP)* (pp. 291–300). IEEE. https://doi.org/10.1109/ICSE-SEIP.2019.00042 *(confirm pages and DOI)*
- Barnett, S., Kurniawan, S., Thudumu, S., Brannelly, Z., & Abdelrazek, M. (2024). Seven failure points when engineering a retrieval augmented generation system. In *Proceedings of the IEEE/ACM 3rd International Conference on AI Engineering – Software Engineering for AI (CAIN 2024)* (pp. 194–199). ACM. https://doi.org/10.1145/3644815.3644945
- Beck, K., Beedle, M., van Bennekum, A., Cockburn, A., Cunningham, W., Fowler, M., Grenning, J., Highsmith, J., Hunt, A., Jeffries, R., Kern, J., Marick, B., Martin, R. C., Mellor, S., Schwaber, K., Sutherland, J., & Thomas, D. (2001). *Manifesto for agile software development*. https://agilemanifesto.org/ *(confirm signatory list)*
- Boehm, B. W. (1988). A spiral model of software development and enhancement. *Computer, 21*(5), 61–72. https://doi.org/10.1109/2.59 *(confirm pinpoint pages)*
- Boehm, B. (1996). Anchoring the software process. *IEEE Software, 13*(4), 73–82. https://doi.org/10.1109/52.526834
- Boehm, B. (2000). *Spiral development: Experience, principles, and refinements* (W. J. Hansen, Ed.; Special Report CMU/SEI-2000-SR-008). Software Engineering Institute, Carnegie Mellon University. https://apps.dtic.mil/sti/pdfs/ADA382590.pdf
- Boehm, B. W., Gray, T. E., & Seewaldt, T. (1984). Prototyping versus specifying: A multiproject experiment. *IEEE Transactions on Software Engineering, SE-10*(3), 290–303. https://doi.org/10.1109/TSE.1984.5010238
- Boehm, B., Lane, J. A., Koolmanojwong, S., & Turner, R. (2014). *The incremental commitment spiral model: Principles and practices for successful systems and software*. Addison-Wesley Professional.
- Boehm, B., & Port, D. (2001). Educating software engineering students to manage risk. In *Proceedings of the 23rd International Conference on Software Engineering (ICSE 2001)* (pp. 591–600). IEEE. *(confirm DOI)*
- Cawley, G. C., & Talbot, N. L. C. (2010). On over-fitting in model selection and subsequent selection bias in performance evaluation. *Journal of Machine Learning Research, 11*(70), 2079–2107. http://jmlr.org/papers/v11/cawley10a.html
- Chapman, P., Clinton, J., Kerber, R., Khabaza, T., Reinartz, T., Shearer, C., & Wirth, R. (2000). *CRISP-DM 1.0: Step-by-step data mining guide*. CRISP-DM Consortium.
- Cooper, R. G., & Sommer, A. F. (2018). Agile–Stage-Gate for manufacturers: Changing the way new products are developed. *Research-Technology Management, 61*(2), 17–26. https://doi.org/10.1080/08956308.2018.1421380
- Dwork, C., Feldman, V., Hardt, M., Pitassi, T., Reingold, O., & Roth, A. (2015). The reusable holdout: Preserving validity in adaptive data analysis. *Science, 349*(6248), 636–638. https://doi.org/10.1126/science.aaa9375
- Dybå, T., & Dingsøyr, T. (2008). Empirical studies of agile software development: A systematic review. *Information and Software Technology, 50*(9–10), 833–859. https://doi.org/10.1016/j.infsof.2008.01.006
- Haakman, M., Cruz, L., Huijgens, H., & van Deursen, A. (2021). AI lifecycle models need to be revised: An exploratory study in Fintech. *Empirical Software Engineering, 26*(5), Article 95. https://doi.org/10.1007/s10664-021-09993-1
- Kapoor, S., & Narayanan, A. (2023). Leakage and the reproducibility crisis in machine-learning-based science. *Patterns, 4*(9), Article 100804. https://doi.org/10.1016/j.patter.2023.100804
- Larman, C., & Basili, V. R. (2003). Iterative and incremental development: A brief history. *Computer, 36*(6), 47–56. https://doi.org/10.1109/MC.2003.1204375
- Nahar, N., Zhang, H., Lewis, G., Zhou, S., & Kästner, C. (2023). A meta-summary of challenges in building products with ML components – Collecting experiences from 4758+ practitioners. In *2023 IEEE/ACM 2nd International Conference on AI Engineering – Software Engineering for AI (CAIN)* (pp. 171–183). IEEE. https://doi.org/10.1109/CAIN58948.2023.00034 *(confirm pages and DOI)*
- Nosek, B. A., Ebersole, C. R., DeHaven, A. C., & Mellor, D. T. (2018). The preregistration revolution. *Proceedings of the National Academy of Sciences, 115*(11), 2600–2606. https://doi.org/10.1073/pnas.1708274114
- Royce, W. W. (1970). Managing the development of large software systems. In *Proceedings of IEEE WESCON* (pp. 1–9). IEEE. *(cite the reprint you use, with "Original work published 1970")*
- Saltz, J. S., Shamshurin, I., & Crowston, K. (2017). Comparing data science project management methodologies via a controlled experiment. In *Proceedings of the 50th Hawaii International Conference on System Sciences* (pp. 1013–1022). http://hdl.handle.net/10125/41273
- Schwaber, K., & Sutherland, J. (2020). *The Scrum guide*. https://scrumguides.org/docs/scrumguide/v2020/2020-Scrum-Guide-US.pdf
- Sculley, D., Holt, G., Golovin, D., Davydov, E., Phillips, T., Ebner, D., Chaudhary, V., Young, M., Crespo, J.-F., & Dennison, D. (2015). Hidden technical debt in machine learning systems. In *Advances in Neural Information Processing Systems 28* (pp. 2503–2511). Curran Associates.
- Studer, S., Bui, T. B., Drescher, C., Hanuschkin, A., Winkler, L., Peters, S., & Müller, K.-R. (2021). Towards CRISP-ML(Q): A machine learning process model with quality assurance methodology. *Machine Learning and Knowledge Extraction, 3*(2), 392–413. https://doi.org/10.3390/make3020020
- Wan, Z., Xia, X., Lo, D., & Murphy, G. C. (2021). How does machine learning change software development practices? *IEEE Transactions on Software Engineering, 47*(9), 1857–1871. https://doi.org/10.1109/TSE.2019.2937083

Magesh et al. (2025) is listed above. The ICSM points on review outcomes and short increments come from a 2014 CrossTalk article by Boehm, Turner, Lane and Koolmanojwong (https://apps.dtic.mil/sti/pdfs/ADA604677.pdf); confirm its title before citing it separately from the book.
