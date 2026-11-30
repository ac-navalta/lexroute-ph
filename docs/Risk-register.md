# Risk register

The register the Spiral model asks for (Design, *Keeping it a real spiral*): every risk has
an owner, what is done about it, the date it is next looked at, and its status. It is read at
every gate, and a gate's decision names the risks it closed or left open. Started 2026-11-15
from Design's risk table and the 2026-11-14/15 review; before that the risks had no owners
or dates.

**How to use it.** Add a row when a risk is found. Change a row's status and add a dated
line under *Revisions* when something is learned; never delete a row. Owners are roles
(Runbook, *Suggested roles*); the team writes the member's name beside each role once.

Exposure is likelihood × impact, each low, medium or high, as the team sees it today.

| # | Risk | Exposure | Owner | What is done about it | Next review | Status |
| --- | --- | --- | --- | --- | --- | --- |
| R1 | The lawyer and the two law students are not yet asked (P0.4). Every test label, reference answer and human grade depends on them | High × high | Questions lead | Send the requests now, with hours: about 12 lawyer hours on test items and the validity pass; students from P4. If only one student agrees, κ is reported from a shared subset with the lawyer | Before the M0 gate | **Open** |
| R2 | Retrieval misses so often that routing cannot matter (RS-11: 26–47% of answers said the sources did not cover the question; 10 questions) | High × high | Pipeline lead | M0.2 reading: Recall@5 under C1 and C2. P4.2 pilots separate statute and passage lists and a passage budget of up to 3 | M0 gate | Open |
| R3 | No room for a router to help: the best fixed route is already close to the oracle, or C0 is close to the retrieval conditions | Medium × high | Pipeline lead | C0 added to the M0 run; M0.2 reads the oracle's lead. Under about 8 points, the thesis leads with cost and the language gap (decided before the test) | M0 gate | Open |
| R4 | H2's cost claim has little room (RS-11: always-R3 took 25–69% more seconds than always-R1; input tokens within 3%) | High × medium | Pipeline lead | Cost unit fixed (mean seconds per question). M0 measures the ratios; the M0 gate decides whether the cost claim is a test or a description | M0 gate | Open |
| R5 | H4 cannot be detected: language changes the route for about 22% of Filipino questions, and C6 reads language through the probe | High × medium | All three | H4 is an estimate with its CI, with the route-difference table and the leak measure (decided 2026-11-15) | P6.1 | Mitigated |
| R6 | L3's need for a decision is partly made by the rubric and by the graph R3 follows | Medium × high | Questions lead | check_v2 shows no source IDs; H1 with and without L3; the lawyer's mark on test L3 seeds; partial credit reported | P2.8 | Open |
| R7 | Rubrics rest on provisions later laws replaced (88% of articles `unverified`) | Medium × high | Data lead, with the lawyer | The lawyer's validity pass before full-scale P2.1; superseded articles leave the pools; the claim is "grounded in the corpus" | Before full-scale P2.1 | Open |
| R8 | Generated questions echo source wording or favour one route | Medium × high | Questions lead | Two-stage blind generation, banned terms, the overlap read, robustness on the low-overlap half; the text-only level classifier (P5.3) | Gate G2 | Open |
| R9 | The code-switch counter mislabels words, so bands and H5 are wrong | Medium × medium | Questions lead | The hand check (RG-04): two taggers, 50 questions | Before full-scale P2.1 | Open |
| R10 | Citation links are wrong or missing (never measured; "NCC" was missed) | Medium × medium | Data lead | RG-05 (30 links, 10 decisions); NCC read from the next ingest | Gate G1 (v1) | Open |
| R11 | Dev (120 questions) is over-read by many pilots | Medium × medium | Pipeline lead | Candidates written before the numbers; a default is kept unless beaten by more than the paired half-width; 10 out-of-scope seeds in dev | Gate G4 | Mitigated |
| R12 | One model wrote every question (MiniMax M3 not payable) | Medium × medium | Questions lead | MiniMax may qualify until full-scale P2.1; otherwise stated as a limitation and P8.5's per-writer check is dropped | Full-scale P2.1 | Open |
| R13 | Colab hands out an A100 instead of a G4, or units run out; no total GPU budget written | Medium × medium | Pipeline lead | GPU logged per line; latency compared within one GPU type; every model runs on either GPU with the same vLLM engine limits (2026-11-19), so a comparison runs all three on one GPU type (the M0 run: A100 80 GB, 2026-11-21); judge calls batched; full scale moves to cloud GPUs (AWS, Google Cloud; about US$500 credit; 2026-11-22), with one GPU type per comparison, the RTX PRO 6000 96 GB on AWS (`g7e.4xlarge`, us-east-1), Google Cloud and Colab (2026-11-30; the H100 of 2026-11-29 replaced); M0.3 writes the budget for answering and judging against the credit | M0 gate | Open |
| R14 | A run's inputs cannot be traced (pip ignores the lockfile; the seed file is rewritten; a resume mixes versions) | Low × high | Pipeline lead | The run manifest; question text in every log line; resume refused on any change (2026-11-15) | — | **Closed** |
| R15 | Two Colab sessions write the same registry on Drive | Low × high | Pipeline lead | One session at a time (CONVENTIONS); a new run refuses an unknown log file | Every run sheet | Mitigated |
| R16 | The judge misreads Filipino, or favours a family | Medium × high | Pipeline lead | The κ bars at P4.4 with a separate Filipino bar; the role-family rule in code; the human sample as a bias check | Gate G4 | Open |
| R17 | Test size cannot detect the effect (over 200 seeds needed) | Medium × high | All three | The M0 gate sets the size by rule; H1 alone is the confirmatory family, matching the rule's α; H3 becomes an estimate if too small | M0 gate | Open |
| R18 | A hosted provider changes the model behind an ID, or a model is retired | Low × medium | Questions lead | Pinned provider, provider logged per call, every prompt and reply saved | Full-scale P2.2 | Mitigated |
| R19 | The scraper is blocked, misses pages or saves half a page | Low × medium | Data lead | Rate limits, a failure log, coverage reported; pages written whole or not at all (2026-11-15) | Gate G1 (v1) | Mitigated |
| R20 | The work rests on one member and on AI-written code the others cannot defend | Medium × high | All three | Each member runs RS-01 and files their own report; every PR has "What to look at"; the AI-assistance statement in ETHICS.md | Every gate | Open |
| R21 | Annotators take part without the university's ethics clearance or written consent | Low × high | Questions lead | ETHICS.md, *People who review and grade*: check the requirement before the first annotation | Before P2.8 | Open |

## Revisions

- **2026-11-30.** R13: the card is the RTX PRO 6000 again. AWS's advanced features were activated
  (user; the US$200 credit stayed; the spend limit is gone for good, so the budget alert is the
  only guard). The user edited the Region policy to allow EC2 in all 17 enabled Regions, and a
  survey (`tools/gpu_survey.py`) found `g7e.4xlarge` (RTX PRO 6000, 128 GiB RAM) at US$4.00/h
  on demand in us-east-1, us-east-2 and us-west-2 (spot US$1.57–4.00), against US$6.88 for the
  H100 in the US and US$8.944 in Sydney. Per answer the two cards cost about the same; the
  RTX PRO 6000 is also Colab's and Google's G4. Next: the G and VT quota (16 vCPUs, on-demand and
  spot) in us-east-1 and us-east-2 (RS-18 step 5); the Region policy narrowed to Sydney, us-east-1,
  us-east-2 and us-west-2; M0.3 writes the budget in RTX PRO 6000 hours.

- **2026-11-29.** R13: the proposed RTX PRO 6000 can't be had on AWS. The AWS account (new AWS
  experience) is held to Sydney by an AWS-managed policy (a `us-east-1` dry run was refused),
  and Sydney's only single GPU big enough is the H100 (`p5.4xlarge`, 80 GB; US$8.944/h on demand,
  US$3.94–6.07/h spot). Google Cloud offers a single H100 in Singapore and Melbourne (Spot or
  Flex-start only). The card is now the H100 80 GB on both clouds (user); AWS's advanced features
  (US Regions, RTX PRO 6000) were declined for now as irreversible. The Google credit becomes a
  teammate's trial: the user's own account has billing accounts and doesn't qualify. Next: AWS
  P-instance quota in Sydney (16 vCPUs, on-demand and spot); the M0 judge on `p5.4xlarge` (RS-17);
  M0.3 writes the budget in H100-hours.

- **2026-11-23.** R2 and R4, from the M0 run's logs (RS-15, run by Claude at the user's request; `scores/m0_readings_m0.md` on Drive). **R2, more exposed than thought:** gold-statute Recall@5 over the 106 in-scope questions is 0.20 under C1 (dense only) and 0.15 under C2 (hybrid), the same for all three models; Recall@10 0.32 / 0.25 (C1, EN / FIL) and 0.22 / 0.21 (C2). The hybrid list ranks gold *lower* than dense alone. The best route is R2's rewrite (C3: 0.26, 0.33 with Gemma's rewrites). Under C1 and C2, 26–34% of in-scope answers say the sources don't cover the question. Every out-of-scope question was declined by C1–C5, but C0 (closed book) declined 1 of 30. Status stays Open; M0.3 decides whether P4.2 (separate statute and passage lists, a larger budget) comes before anything else. **R4, as RS-11 said:** always-R3 (C4) takes 1.22× (SEA-LION, Qwen) to 1.57× (Gemma) the seconds of always-R1 (C2), with twice the model calls and input tokens within 4%; C2's two identical runs differ by at most 0.2 s per question. The M0 gate decides whether H2's cost claim is a test or a description.

- **2026-11-22.** R13: Colab units run low (about 34 left after two M0.1 sessions; the
  monthly refill is a month away) and a G4 can't be secured. Full scale moves to rented cloud
  GPUs (user): AWS (Paid plan, US$200 credit, expiring October 2027) and Google Cloud (US$300 credit, claimed only
  when the full-scale runs are dated). Proposed card: the RTX PRO 6000, which both clouds and the
  Colab G4 offer, so sessions can move between them and still count as one GPU type; confirmed at
  M0.3. Next: AWS GPU quota request (8 vCPUs, G and VT, on-demand and spot) and budget alerts.
- **2026-11-21.** R13: Colab kept giving no G4, which blocked RS-12b. The M0 run (M0.1)
  now runs all three models on an A100 80 GB, the type all three already loaded on (RS-11,
  RS-12 part 1). Its time per question is A100 time. Still open: the GPU budget, and which
  GPU type full scale uses (M0.3); moving to a paid cloud provider was set aside for now
  (user, 2026-11-21).
- **2026-11-19.** R13: the vLLM engine limits are set by the code (256 / 8,192), so SEA-LION
  and Qwen run on a G4 and every model has the same settings on either GPU; a comparison runs
  all three models on one GPU type (RS-12). Still open: the GPU budget.
- **2026-11-15.** Register started. R1–R21 entered from Design's risk table (R8, R12, R13,
  R16–R19) and from the review of 2026-11-14/15 (the rest). R14 closed and R5, R11, R15,
  R19 mitigated by the changes merged with this file. R1 is marked as the most urgent open
  risk: it is on the critical path and nothing has been sent.
