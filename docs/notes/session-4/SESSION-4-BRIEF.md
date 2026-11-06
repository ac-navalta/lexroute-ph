# Session 4 brief: decisions Phase 2 needs before any code

This is the decision brief written by an earlier planning session, saved here so Session 4 does not depend on chat history. The text below the status table is the brief as written. Every item was decided by 2026-11-06; follow Build specs, not this brief, where they differ. The Session 4 decisions themselves, including the change to D4, are in [`SESSION-4-DECISIONS.md`](SESSION-4-DECISIONS.md).

## Status (2026-11-06, end of the Session 4 briefing)

| Item | Status | Where the answer is |
| --- | --- | --- |
| D1 Code books | Settled: IV + III + II (the brief's option B). Quota per book IV / III / II: L1 7 / 5 / 5, L2 7 / 5 / 5, L3 10 / 3 / 3 (totals 24 / 13 / 13) | Build specs, *Every tunable number* (M0 Code books) |
| D2 Question-writer family | Superseded: GLM 5.2 (Z.ai) and MiniMax M3, half each, cross-checking. Family definition settled: same organization, fine-tune/distillation/merge or shared base, or documented training on the other's outputs. SEA-LION v4.5 is built on Qwen, so it counts as Alibaba (the brief's Gemma example is out of date) | Design, *How the models are chosen* |
| D2 approvals | Given 2026-11-06: API calls that send public Civil Code text, decision passages (as published) and generated situations to Z.ai and MiniMax. The ETHICS rows exist; their terms cells are TO CHECK | ETHICS.md, *Hosted model providers* |
| D3 Fallback decisions | Settled: keep, and report separately | Build specs, *Seed record* (`provenance.segmentation`) |
| D4 Code-switch counter | Settled: option B′ (B with a lopsided rule; see the decisions file) | Build specs, *Code-switch ratio*; CONVENTIONS |
| D5 Personas and question types | Settled: four generated types (definition, permission, procedure, consequence); personas matched to the article's Title | Build specs, *Every tunable number* |
| D6 What Stage A reads for an L3 seed | Settled: the decision's passages citing the primary article, at most 3, ruling first | Build specs, *Prompt templates* (What SOURCES holds) |
| D7 Out-of-scope topics | Settled for M0: five topics nothing in the corpus governs; full scale open | Build specs, *Out-of-scope topics* |
| D8 `--corpus v0c` on `questions plan` | Settled: yes, recorded in each seed's provenance | Build specs, *Commands by runbook step* |
| D9 Sheets access | Settled: a Google service account (gspread), tested against a fake client | Build specs, *The question sheet* |
| Small choices | Stand, except that the LLM checks are run by the other writer (and, at M0 scale, by both) | Below |
| Run sheets | RS-04 (plan), RS-05 (Stage A and B), RS-06 (check, Colab), RS-07 (sheet setup), plus RS-08 (ratings and the writer report) and review guide RG-03 (blind rating) | `docs/runsheets/`, `docs/review-guides/` |

## 2. Decisions Phase 2 needs before any code

D1–D3 are the ones you asked about. D4–D9 are gaps I found in the spec.

### D1. Which Code books do the ~50 seeds come from?

From the v0c card (citing decisions / articles cited):

| Book | Citing decisions | Articles cited |
| --- | --- | --- |
| Preliminary | 9 | 12 |
| I (Persons) | 5 | 10 |
| II (Property) | 9 | 25 |
| III (Modes of acquiring ownership) | 15 | 20 |
| IV (Obligations and Contracts) | 57 | 102 |

Book I also has 269 of its 377 articles repealed by the Family Code.

**Options**

- **A. IV + III.** Plenty of L3 pairs. But it's narrow: almost everything is contracts, inheritance and prescription.
- **B. IV + II + III.** Adds the "everyday" property topics: neighbours, boundaries, co-owned land. These are where lay Filipino questions sound most natural, and that's the R2 bridge's job. About 5 L3 seeds each from II and III is feasible.
- **C. IV + Preliminary + II.** The Preliminary Title includes the human-relations articles that decisions cite often. But its articles are abstract ("act with justice"), so lay situations get vague, and the necessity check is harder to pass.

**What it changes:** only how M0 tests the routes. Full scale spreads across the whole Code anyway.

**Recommendation:** B, with a quota of about IV 26, II 12, III 12. It's the widest mix of lay topics with enough citing decisions, and none of these books has repealed articles.

### D2. Which model family writes the questions (Stage A, Stage B and the LLM checks)?

(Superseded on 2026-11-06: see the status table. Kept for the record.)

**What's at stake.** Full-scale P2.2 says the writer's family must differ from every generator and judge candidate. So whatever you pick here is removed from both later pilots for the whole thesis.

First, a sub-decision: what counts as a "family"? I recommend: same developer means same family, and a fine-tune inherits its base model's family. So SEA-LION built on Gemma counts as Google. A panel will ask this, so it should be written down.

**Options**

- **A. Anthropic (Claude, API).** Anthropic releases no open-weight models, so the open generator shortlist (Qwen, Llama, Gemma, SEA-LION, gpt-oss) stays whole. GPT and Gemini stay available as API generator and judge candidates. Cost: Claude leaves those pilots.
- **B. OpenAI (GPT, API).** Also strong at writing. It removes GPT from the API pilots, and gpt-oss from the open shortlist.
- **C. Google (Gemini, API).** This removes Gemini and Gemma, and the Gemma-based SEA-LION variants. P4.3 wants a Southeast Asian regional model, so this shrinks that pool.
- **D. An open model on Colab.** No API cost, and no data leaves the project. But the vLLM backend and a model download are needed now, not in Session 5. It removes that family from the open shortlist. Check current FilBench results before trusting its Filipino.

**Recommendation:** A. Its exclusion costs the later pilots the fewest candidates.

Please discount my view here: I'm a Claude model. The argument stands on the structure above (no open weights), not on writing quality. If you'd rather avoid the appearance, B is the next-least-costly choice.

**What I need your OK for:**

- API calls that send public Civil Code text, decision passages and generated situations to that provider. No personal data is involved.
- An ETHICS.md row for the provider's terms.
- Budget, roughly: about 55 seeds, each with 1 Stage A call, 2 Stage B calls and 1–3 check calls. With retries, that's well under 1 million tokens. On a mid-tier API model that's about US$1–5. That's an estimate; the run sheet will compute it from the provider's price page on the day.

You would make the calls from your laptop, with the key in `.env`. I never make them.

### D3. Fallback decisions (17.4%): keep, flag or drop for M0?

**What "fallback" means.** The decision page had no facts, issues or ruling heading. So all its text is labelled `other`, except the Court's own order (the disposition), which is `ruling`.

**Where P2 and M0 use the labels:** almost nowhere.

- Gold is matched by `cite_id`, not by label.
- R3 picks a decision's best passage by similarity, not by label.

**Options**

- **Keep.** No change. The `segmentation: fallback` field already flags these decisions in the data.
- **Flag.** Already done, by that same field. "Flag" only means also reporting them separately in the M0 report.
- **Drop.** Needs a new corpus version v0d, so RS-02 and RS-03 would be redone. Removes about 51 decisions, and the ones removed are the oddly formatted ones, which biases the corpus.

**Recommendation:** keep, and report separately.

- The plan records each L3 seed's decision segmentation.
- The M0 report compares fallback and non-fallback L3 seeds.
- L3 seeds may use fallback decisions, because the passages fed to Stage A are chosen by citation, not by label (see D6).

I can't count how many of the 79 Civil-Code-citing decisions are fallback: `data/` isn't in this container. The plan's dry run will print that number.

### D4. The code-switch counter as specified would mis-count. Spec change needed.

I checked this against wordfreq (word-frequency lists; Apache-licensed code, CC-BY-SA 4.0 data), which has a Filipino list. Two problems:

- **The Filipino list is full of English.** 10,935 of its 30,226 words are also in the top 50,000 English words, including *the*, *and*, *house*, *contract* and *deposit*. The spec says "in the Tagalog list → Tagalog; ties go to Tagalog". So *the* would count as Tagalog, and Taglish questions would come out low band.
- **The "Tagalog prefix + English stem" rule fires on ordinary Tagalog words**, because it runs first: *isang* (i + sang), *ibig* (i + big), *ilang* (i + lang), *pala* (pa + la). All four would count as English.

**Options**

- **A. Hand-curate a clean Tagalog list.** Slow, and hard to defend.
- **B. Compare frequencies.**
  - The rule: Tagalog if the word is at least 1.0 Zipf more common in Filipino than in English, and English if the reverse. (A Zipf score is a frequency on a log scale; 1.0 means about ten times as common.)
  - Close calls go to a short hand list of true homographs, which count as Tagalog per the spec: *may, para, na, pa, ba, po, ako, ko, nang, ng*.
  - Anything still unknown goes to language ID.
  - The affix rule applies only to a word that isn't itself a common Tagalog word. So *magfile* and *i-evict* count as English, and *isang* counts as Tagalog.
- **C. Language ID on every single word.** Unreliable on one-word inputs.

**Recommendation:** B, with lingua (Apache 2.0; has Tagalog; runs offline) for language ID, both for leftover words and for the whole-question language check. The new rule and its fixtures go into Build specs and CONVENTIONS first.

This affects the H5 code-switch analysis, so it's worth getting right now.

### D5. Personas and question types: the spec gives examples, not lists

(Reconcile with the lists put into Build specs on 2026-11-06: see the status table.)

**Recommendation:**

- **Question types** match the router's `qtype_*` feature: definition, permission, procedure, consequence, about a quarter each. Then P3.1's question-type feature can be checked against what the question was generated as.
- **Personas** are lay words, drawn per book, so the draw never pairs a tenant with an inheritance article:

| Book | Personas |
| --- | --- |
| IV | tenant, landlord, buyer, seller, borrower, lender, small-business owner |
| II | neighbour, landowner, co-owner, farmer |
| III | heir, surviving spouse, gift recipient, long-time occupant |

Persona words go into Stage B, so none may be a legal role word like *lessee*.

### D6. For an L3 seed, which part of the decision does Stage A read?

The spec only says "the source units". A whole decision runs to thousands of words.

**Recommendation:** the decision's passages whose `cites` include the primary article, at most 3, with `ruling` ones first. This works the same for fallback decisions.

**Alternative:** the whole ruling segment. It costs more tokens, and the situation drifts to other issues in the case.

### D7. Out-of-scope topics

Design's examples are labour, tax and criminal penalties. But 214 of v0c's 293 decisions don't cite the Civil Code, and 56 have criminal captions. So the corpus does contain labour, tax and criminal cases, and "should abstain" would be arguable for those topics.

**Options**

- **A. Design's examples.** Muddies abstention scoring.
- **B. Topics nothing in the corpus governs:** passport renewal, driver's licence, SSS contributions, voter registration, barangay clearance. The plan prints the top 5 keyword hits for each topic, so a reviewer can confirm it's really outside. The downside: these topics are far from the corpus in wording, so abstention will look easier than it is.

**Recommendation:** B for M0, and log "the decision corpus isn't civil-only" as an open question for full scale.

### D8. How do P2 commands know the corpus is v0c?

`questions plan --version v0` doesn't name a corpus, and `base.yaml` says `corpus_version: v1`.

**Recommendation:** add `--corpus v0c` to `questions plan`, and record it in each seed's provenance. Later commands read it from there, and refuse if the files don't match. The question set stays `questions_v0`. This is a command change, so it needs your OK.

### D9. How does `sheet push`/`pull` reach Google Sheets?

**Options**

- **A. A Google service account (gspread).** You create it once and share the sheet with it. Its key file stays outside the repo. Dropdowns and colour rules work as specified.
- **B. CSV round-trip through Drive.** No credentials, but no live dropdowns, and more room for manual errors.

**Recommendation:** A. I'll build it against a fake sheet client. You do the setup from a run sheet.

### Small choices I'll make unless you veto

- **Seed articles:** in force, and at least 20 words long.
- **L2 pairs:** come from the graph's `cross_refs`. The necessity check relabels any that don't truly need both articles.
- **Answerability and necessity checks:** run on the English question only. They test the sources against the answer points, which are per seed, so this halves the calls.
- **Where `check` runs:** Colab, because the near-duplicate check needs bge-m3, which already works there. `plan`, `stage-a` and `stage-b` run on your laptop.
- **Where files go:** `data/generation_plan_v0.csv`, `data/questions_v0.jsonl` and a call log at `data/qgen_calls_v0.jsonl`. The check report goes in `docs/cards/check_report_v0.md`, committed so the team can review it.
- **Sequencing:** the API backend moves from Session 5 into Session 4, because Stage A needs it.

## 3. Brief for Session 4

### `questions plan`

- **In:** v0c statutes and graph, the books, the fixed random seed 2026.
- **Out:** `generation_plan_v0.csv` and the spec fields: 50 seeds plus 5 out-of-scope.
- **Rule:** about a third per level (L1, L2, L3) and a third per band (low, mid, high); books by the D1 quota; personas and question types per D5; L3 = an article plus a decision that cites it, in the graph. If L3 pairs run short, it takes what exists and prints the shortfall.
- **You'd notice it's wrong if:** the printed counts miss the quotas; an L3 decision doesn't list the article in its `cites`; a rerun gives a different file fingerprint (same seed must give the same file).

### `questions stage-a`

- **In:** each seed plus its source text.
- **Out:** situation, legal issue, 2–4 answer points (each tied to a source), banned terms.
- **Rule:** banned terms are computed per the spec's TF-IDF recipe. Every prompt and reply is logged.
- **You'd notice it's wrong if:** a situation contains article numbers, a banned term or legal jargon; an answer point cites a source the seed doesn't have.

### `questions stage-b`

- **In:** only the situation, persona, question type and band.
- **Out:** the English question, then the Filipino one, in separate calls.
- **You'd notice it's wrong if:** a question adds facts the situation doesn't have; the Filipino reads like a translation of the English.

**The "no provision text" test.** A recording stub captures every Stage B prompt. The test fails if any 8-word run from any source text appears in one, or any `cite_id`, legal-issue text or answer-point text.

### `questions check`

It runs the six checks: banned terms, necessity, answerability, near-duplicate (bge-m3 cosine ≥ 0.90), language ID, band match. It also records ROUGE-L overlap and flags the top 10% per language. Each seed gets PASS, REGENERATE, RELABEL or DROP, and the run writes `check_report_v0.md`.

The code-switch counter follows D4. Its fixtures cover *i-evict*, *magfile*; *nang*/*ng*; the enclitics *ba*, *na*, *pa*, *po*; the traps *isang*, *ibig*, *pala*.

**You'd notice something wrong in the checks if:** you hand-count 3 Filipino questions and get a different band; every seed passes, or almost none do; necessity relabels more than half of the L2/L3 seeds.

### `sheet push` / `sheet pull`

- Push writes only the command-owned columns.
- Pull changes only the review columns and `fil_text`.
- An edited `fil_text` sets `review.edited`, and the checks are rerun on that row.
- Pushing twice changes nothing.

### Sample seed (made up, with fake IDs)

```
seed_id,level,source_units,primary_article,persona,question_type,book,fil_band_target,out_of_scope
S0007,L3,CC-9001;GR-000001,CC-9001,tenant,permission,IV,mid,false
```

- **Stage A situation (FAKE):** "I rented a small apartment for two years and paid two months' deposit. When I moved out, the owner kept all of it because of a crack in the wall that was already there when I moved in."
- **Answer points:** point [CC-9001]; point [GR-000001]
- **Banned terms:** lessor; lessee; …
- **Stage B, English:** "My landlord kept my whole deposit because of a crack that was already there when I moved in. Can he do that?"
- **Stage B, Filipino (target mid):** "Pwede ba nilang i-deduct sa security deposit ko yung repair ng pader kahit luma na talaga yung crack?" 18 words; English: *i-deduct, security, deposit, repair, crack*. Ratio 5 ÷ 18 = 0.28, so mid, and the band matches.
- **Check result:** `banned_terms_ok` true, necessity pass (CC-9001 alone can't cover the GR-000001 point), answerable, no near-duplicate, status: PASS.

### What you'll run, from run sheets written in the same PRs (numbers provisional)

- **RS-04:** `plan`, on your laptop, no network.
- **RS-05:** `stage-a` and `stage-b`, on your laptop, API, with the cost estimate.
- **RS-06:** `check`, on Colab.
- **RS-07:** sheet setup and the first push.
