# Testing and reproducibility

## Test plan

Software tests keep the pipeline correct. A bug in the scoring or citation code changes the thesis's conclusions without raising an error, so those modules get the strictest coverage.

**Test levels**

| Level | Scope | When it runs | Volume |
| --- | --- | --- | --- |
| Unit | Pure functions: parsing, features, fusion, metrics, citation parsing | Every push, on CPU, in GitHub Actions | Many |
| Integration | Each route and the router on a fixture corpus, with a stub LLM that returns fixed outputs | Every push, on CPU | Some |
| End-to-end smoke | One condition on 10 questions with the real model on Colab | Before every experiment run (P3.9) | Few |
| Experiment validity | Oracle and random context, determinism, completeness, judge agreement | P6.2 and P6.4 | Few, all mandatory |

The fixture corpus holds about 30 articles and 10 decision passages, stored in `tests/fixtures/`. It is small enough for CPU and varied enough to exercise every code path.

**What to test, by module**

| Module | Test type | Example case | Coverage target |
| --- | --- | --- | --- |
| `eval/retrieval.py` | Unit, hand-computed cases | Gold {a}, ranking \[b, a, c\] → MRR 0.5, Recall@1 = 0, Recall@3 = 1 | 95% |
| `eval/citations.py` | Unit | Parses \[CC-1673\] and \[GR-123456\]; a citation to a repealed article is invalid; one outside the retrieved set is flagged | 95% |
| `assemble.py` | Unit | Lists \[a, b, c\] and \[b, c, d\] under RRF → b ranks first; output never exceeds the budget; a weak top score → abstain | 95% |
| `eval/stats.py` | Unit, published worked examples | McNemar and Holm results match a textbook example | 90% |
| `features.py` | Unit | "Pwede ba akong i-evict ng landlord?" → Filipino with a ratio above 0; *i-evict* counts as English; a pure-English question → ratio 1 | 90% |
| `router.py` | Unit + integration | Silver label = cheapest correct route; no route correct → complexity fallback; a seed split across folds fails the test | 90% |
| `questions/overlap.py` | Unit | A question containing one of its article's banned terms fails; a lay paraphrase passes; ROUGE-L matches a hand-computed value | 90% |
| `questions/checks.py` | Unit + integration, stub LLM | An L2 seed answerable from one unit is relabelled L1; of two near-duplicates only the first is kept; a Filipino question measured at 0.05 against a 'high' target fails the band check; Stage B's prompt never contains the provision text | 90% |
| `ingest/` | Unit + golden files | Art. 1673 parses whole; "Article 1670 in relation to Article 1687" → two links; duplicate G.R. numbers → one record; "WHEREFORE" starts a ruling segment | 85% |
| `generate.py` | Unit + integration, stub LLM | Every log line has route, unit IDs, tokens, latency, and GPU or API model; a killed run resumes with nothing missing or duplicated | 85% |
| `routes/` | Integration, stub LLM | R3 issues at most three sub-queries and one link hop; R2's generated text never reaches the generator | 80% |
| `scrape/` | Smoke only | Site reachable; rate limit respected; second fetch hits the cache | None |
| `eval/pilot.py` (the writer bars: `questions/report.py`) | Unit, hand-computed cases | Writer bars: 15 of 25 first-try passes = 60% passes, 14 of 25 fails; answer gate: 95 of 100 Filipino answers in Filipino passes, 94 fails; judge: κ 0.70 overall with Filipino 0.58 fails, so the next candidate in the order is tried | 95% |
| `llm/families.py` | Unit | A writer and a judge from the same family stop the job before any call; a model used outside its roles is refused; SEA-LION and Qwen (both answering, same family) are allowed | 95% |
| `questions/codeswitch.py` | Unit, the Filipino fixtures | *i-evict*, *magfile* → English; *nang*, *ng*, *ba*, *na*, *pa*, *po* → Tagalog; the traps *isang*, *ibig*, *pala* stay Tagalog; the brief's sample question → 5 ÷ 18, mid; band edges 0.10 and 0.30 exact | 95% |
| `questions/plan.py`, `stage_a.py`, `stage_b.py` | Unit + integration, stub writers, a FAKE corpus sized for the grid | The M0 grid's counts exactly; same seed, same bytes; banned terms hand-computed by TF-IDF; no provision text, `cite_id`, legal issue or answer point in any Stage B prompt | 90% |
| `questions/sheet.py` | Unit, a fake sheet client | Pushing twice writes nothing; pull changes only review fields and `fil_text`; rating tabs are blind and each seed is in exactly two; a disagreement goes to the third member | 90% |
| `manifest.py`, `pipeline.py` (resume) | Integration, stub LLM | Every run writes a manifest; a resume is refused when the questions file, a prompt or the code changed, and goes on when nothing did; a new run refuses a log file the registry does not know | 90% |
| `io.read_unsealed_seeds` | Unit | The test split's rows are withheld without the flag; no module outside question generation reads seeds directly | 95% |
| `questions/words.py` | Unit, hand-computed | 5 of 6 words agree and one band differs on a hand-made file; the same seed draws the same questions | 90% |
| `llm/api_backend.py` | Unit, a fake transport | Request shape; provider and thinking tokens logged; 429/5xx retried with backoff; a 401 stops without printing the key; an unconfirmed model ID is refused | 95% |

**Write first.** The 95% modules come first, before any real run. Keep the scraper thin and cache raw pages, so parsing tests run offline. Filipino tokenization needs its own fixtures.

## Validity and data checks

These checks protect the *results*, not just the code. Each one catches a failure that passing tests cannot see.

**Data pipeline checks** (run at every data version)

| Check | What passes | When |
| --- | --- | --- |
| Schema | Every record in the corpus and question files has its required fields | P1.7, P2.7 |
| Idempotency | Running ingest twice on the same raw files gives byte-identical output (same hash) | P1.2, P1.4 |
| Integrity | Every gold ID exists in the corpus; every seed has both language versions; no seed or primary article sits in two splits | P2.7 |
| Test seal | The test file's hash matches the data card before and after every test run | P6.4 |

**Experiment validity checks**

| Check | How | What a failure means |
| --- | --- | --- |
| Oracle context | Feed the gold units straight to the generator | Low citation precision means the prompt or generator is at fault, not retrieval |
| Random context | Feed random units | Correctness above closed-book level means the judge is too lenient |
| Determinism | Rerun 20 questions | Different outputs mean the variance must be measured and reported |
| Hardware consistency | Read the GPU or API model in every log line | A mixed setup means latency cannot be compared; rerun or split the analysis |
| Completeness | Count question × condition pairs | Gaps or duplicates mean those runs are redone before scoring |
| Judge agreement | Compare judge and human grades on the calibration set and the P7.5 sample, against the bar (κ ≥ 0.70 overall, ≥ 0.60 on Filipino) | Below the bar means human grades replace the judge for that metric |
| Role families | `llm/families.py` checks every job against `configs/models.yaml` | A shared family between writing, answering and judging means the job never starts |
| Overlap audit | Report the overlap distribution, and have humans review the top 10% | High-overlap items are fixed or dropped, and the main results are rerun on the low-overlap half (P8.5) |
| Code-switch counter | Two members tag 50 Filipino questions word by word; `questions words --score` (RG-04) | Low agreement means the bands and H5 rest on a wrong measure: the rules are fixed and the questions re-banded before full scale |
| Citation links | 30 links checked for precision, 10 decisions read for recall (RG-05) | Many wrong or missed links mean the L3 pool and R3's links are thinner or noisier than assumed: the pattern is fixed and the corpus re-ingested |
| Level and language leaks | On train: predict the planned level from the question's text features; predict the language from C6's features (P5.3) | A level that can be read off the wording means the router may learn the writer's habits; a language that C6 can read means C6 is not a language-blind baseline. Both are reported |
| Run manifest | `--resume` compares the manifest with the machine; `reproduce` reads it | A difference means the run's inputs changed: a new run is started |

## Reproducing any reported number

Every number in the thesis can be traced back to the exact code, data, model and hardware that produced it, and rescored from raw logs without rerunning a model.

**The trace, from a number back to its source**

1. **Reported number:** a cell in a results table.
2. **Table note:** lists the run IDs behind the table (P8.7).
3. **Score file:** `scores/*_v1.csv`, computed only from raw logs.
4. **Raw log:** one line per question per call, never edited.
5. **Registry row:** the run ID gives the code tag, the config, the corpus, question and index versions, the generator and judge versions, and the hardware.
   **Run manifest** (`runs/<run_id>.manifest.json`): the exact code commit, every installed package, each prompt's fingerprint, the model's settings and the fingerprint of every data file the run read.
6. **Data cards:** each data version's SHA-256 hash proves the files are the ones used.

**Recipe: re-derive a table**

1. Read the run IDs in the table note.
2. Look them up in `runs/registry.csv`.
3. Check out the recorded code tag, and restore the data versions, confirming their hashes against the data cards.
4. Rerun only the scoring scripts on the raw logs. Scoring is deterministic, so the numbers must match exactly.
5. To regenerate answers instead (rarely needed), run the recorded config on the same hardware or the same pinned API version. Expect differences no larger than the P6.2 determinism check measured.

**Archive at the end of the study**

- [ ] Code: the final tag, plus every gate tag.
- [ ] Data: corpus and question versions, with their data cards and hashes.
- [ ] Indexes and router files, with their hashes.
- [ ] Configs, prompts and `prereg.md`.
- [ ] Raw logs with their manifests, score files and `runs/registry.csv`.
- [ ] Reports: pilot, validity, agreement, judge agreement.

Store the archive on Google Drive and attach it to a GitHub release of `ac-navalta/lexroute-ph`.
