# Session 4 decisions (2026-11-06)

The decision brief Claude gave at the start of Session 4, and the answers. Cedric chose every recommendation ("I'll go with your recommendations", 2026-11-06). Build specs, CONVENTIONS, Design, the Full-scale runbook and ETHICS were updated to match in the first Session 4 commit. The earlier brief is [`SESSION-4-BRIEF.md`](SESSION-4-BRIEF.md).

| Item | Decision | What changed |
| --- | --- | --- |
| D4 Code-switch counter | **B′**: the brief's option B with a lopsided rule. A word is Tagalog only when it is clearly more common in Filipino (Zipf margin 1.0) or on a 24-word homograph list; a close call is English | Build specs *Code-switch ratio*; CONVENTIONS (word lists, prefixes, homograph list) |
| D5 Question types | Four generated types (definition, permission, procedure, consequence), 13 / 13 / 12 / 12; `other` stays a router feature | Build specs *M0 seed grid* and the Stage A/B prompts |
| D5 Personas | The richer lists, chosen by the primary article's Title, so a persona fits its article | Build specs *Personas* |
| D7 Out-of-scope topics | Five topics nothing in v0c governs (M0 only); full scale open | Build specs *Out-of-scope topics*; Design; Runbook P2.1 |
| D3 Fallback decisions | Keep, and report separately | `provenance.segmentation`; the check report |
| D6 Stage A for L3 | The decision's passages citing the primary article, at most 3, ruling first | Build specs *What SOURCES holds* |
| D8 Corpus | `questions plan --corpus v0c`, recorded in each seed's provenance | Build specs *Commands* |
| D9 Sheets | Google service account (gspread, optional extra `sheets`); a fake client in tests | Build specs *The question sheet* |
| N1 Writer model IDs and thinking | Thinking on for every writer call, both writers. The model IDs and endpoints are left null in `configs/models.yaml` until a person copies them from each provider's page (RS-05 step 1); the API backend refuses a null | Build specs `configs/models.yaml` |
| N2 Key names | `ZAI_API_KEY`, `MINIMAX_API_KEY`, `DEEPSEEK_API_KEY`, `LEXROUTE_SHEETS_KEY_FILE`, `LEXROUTE_SHEET_ID` | `.env.example` |
| N3 Rating tabs | `rate_CN`, `rate_LC`, `rate_EE`; pairs cycle over seeds sorted by writer and level; seed IDs numbered in shuffled order; the third member settles disagreements in their own tab | Build specs *M0-scale rating tabs*; Runbook P2.4a |
| N4 Data to providers | OK to send public Civil Code text, decision passages (as published) and generated text to Z.ai and MiniMax. The terms cells stay TO CHECK for a person | ETHICS *Hosted model providers* |

## The D4 evidence (2026-11-06)

Tested in a throwaway environment with wordfreq 3.1.1 and lingua 2.1.1, on the fixture words.

- **The brief's symmetric rule fails on Taglish.** English words used in Taglish score nearly as high in the Filipino list as in English: *security* 4.30 vs 5.20, *house* 4.95 vs 5.71, *file* 4.38 vs 4.75, *move* 4.44 vs 5.35, *okay* 5.01 vs 5.06. Under "English only if 1.0 more common in English" they would all go to language ID, which scored *security* only 0.66 and *mag-apply* 0.52. So they would count as unknown.
- **Close calls are mostly English.** 1,523 words in the Filipino list with Zipf ≥ 4 sit within 1.0 of their English score, and reading them, nearly all are English words used in Taglish, or names. The few Tagalog ones (*at, may, man, ring, sang, dating, ate, bale, …*) form the homograph list.
- **B′ on the fixtures:** *i-evict*, *magfile*, *nagfa-file*, *i-deduct* → English (affix); *nang, ng, ba, na, pa, po, may* → Tagalog (list); *isang, ibig, ilang, pala* → Tagalog (frequency, before the affix rule); *security, okay* → English. The brief's sample Filipino question gives 5 ÷ 18 = 0.28, mid, matching its hand count.

## Choices made while building (veto any)

- **The Book III personas say *relative of someone who died* and *widow or widower*, not *heir* and *surviving spouse*.** The banned-terms recipe bans the role word *heir*, and *surviving spouse* is the Civil Code's own term, so Stage B would be handed a persona its question may not use. The plain words mean the same.
- **The third rater settles in their own `rate_` tab** rather than in the `review` tab, so the settling vote is blind too.
- **`--backend stub` and `--limit N`** on `stage-a`, `stage-b` and `check`. They are for rehearsing a run sheet with no network, and for doing the first few seeds before spending on the rest.
- **One more run sheet, RS-08,** for pulling the ratings and writing the writer report, so RS-07 stays about sheet setup.

## Later decisions (2026-11-07)

- **N4, MiniMax's use of inputs:** its terms let it use API inputs to improve its services, with no opt-out. Accepted (option A): everything sent is public or synthetic, and MiniMax plays no other role. Recorded in ETHICS.md and Design.
- **The route to MiniMax M3:** MiniMax's own API needs a US$25 minimum top-up the team can't make now. Its M Plan subscription covers only MiniMax-M3.1-Flash and is meant for interactive use, so it was ruled out. Decided: OpenRouter ($5 minimum), pinned to MiniMax as the provider with fallbacks off; the backend refuses a reply served by anyone else and logs `openrouter.ai/<provider>`. Key name `OPENROUTER_API_KEY` (replaces `MINIMAX_API_KEY`). Thinking through OpenRouter is set to `effort: max`, matching GLM (changed the same day from OpenRouter's default, medium).
- **Z.ai:** the GLM Coding Plan is ruled out (its terms forbid "directly invoking model APIs from your own applications", and it reroutes GLM-5.2 to GLM-5.3); the pay-as-you-go minimum top-up is shown only on Z.ai's billing page.
- **`--writer KEY` on `stage-a` and `stage-b` (2026-11-07):** does one writer's seeds only and builds only that writer's backend, so GLM's 28 seeds can run while MiniMax's route is unpaid. Each seed still goes to its own writer; only the timing changes (the call log keeps the dates). The checks (RS-06) still wait for both writers.
- **MiniMax's route, after OpenRouter declined every card (2026-11-07):** Cedric will retry OpenRouter later (option C). Considered and set aside for now: DeepInfra (`MiniMaxAI/MiniMax-M3`, $0.28 / $1.10, FP8; the Hugging Face card's weights are BF16; terms: no training, zero data retention, Deep Infra Inc., USA; its checkout reached the bank), NovitaAI (billing and terms unknown without sign-up), and MiniMax's own US$25. If OpenRouter fails again, DeepInfra is next: first a one-call check that M3 returns a thinking trace there (its documentation doesn't list M3 as a reasoning model; M3's own chat template uses `<mm:think>` tags and a `thinking_mode` switch), then a spec exception pinned to that host with an ETHICS row. A run sheet for that check was drafted on 2026-11-07 and removed unused (Cedric); it would be written again if needed.
