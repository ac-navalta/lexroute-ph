# Conventions (P0.2)

These are the naming and versioning rules every file, command and commit follows. They come from `docs/Build-specs.md` and the runbook. Items marked *proposed* fill a gap the spec leaves open; confirm or change them before ticking the agreement box at the end.

## Unit and citation IDs

A **unit** is one retrievable piece of text. A **cite\_id** is what an answer cites. The parts of one article share their article's cite\_id.

| Source | `cite_id` | `unit_id` | Notes |
| --- | --- | --- | --- |
| Civil Code (RA 386) | `CC-1673` | `CC-1673`, or `CC-1673#p2` for part 2 of a split article | Article numbers are strings, so `CC-1673-A` works |
| RA 9653 (Rent Control Act of 2009) | `RA9653-9` | `RA9653-9` | Section number after the dash |
| Rules of Court, Rule 70 | `ROC70-2` | `ROC70-2` | Section number after the dash |
| SC decision | `GR-123456` | `GR-123456:ruling:3` | decision : segment (`facts`, `issues`, `ruling`, `other`) : part, counted from 1 |

- **Law codes:** `CC` for the Civil Code; `RA<number>` for other Republic Acts; `ROC<rule>` for a Rule of Court. A new source gets a new code here first.
- **Splitting a long article:** `#pN` is added only when the article is split; the parts are numbered from 1 in source order.
- **G.R. numbers:** "G.R. No. 123456" becomes `GR-123456`. A letter prefix is kept with its hyphen: "G.R. No. E-01837" becomes `GR-E-01837` (agreed 2026-11-03). A consolidated case lists every number in `all_gr_numbers`. *Proposed:* the primary `cite_id` is the first G.R. number printed in the caption. Digits are kept as printed, with no padding.
- **Citation pattern:** answers cite with square brackets, `[CC-1673]` or `[GR-123456]`. The checker accepts `CC-`, `RA…-`, `ROC…-` and `GR-` IDs.
- **Fake placeholders:** fixtures and tests use clearly fake IDs: `CC-9001` and up, `GR-000001` and up. Fake text says FAKE. Real legal text enters only through the scrapers (CLAUDE.md rule 5).

## Seed and question IDs

- **Seeds:** `S0001`, `S0002`, …: four digits, never reused.
- **Questions:** the seed ID plus the language, `S0001-EN` and `S0001-FIL`. Every seed holds both versions.

## Data versions

- **v0** is the M0-scale pass (the v0c corpus, the M0 questions and runs) and **v1** onward is full scale, so the two never mix. Files are named `<name>_vN.<ext>`, e.g. `statutes_v0.jsonl`, `index/dense_v0/`.
- **Never overwritten.** Every command that writes data takes `--version` and refuses an existing version. A fix is a new version.
- **A parser fix is a re-parse, not a re-crawl.** A new version that only applies code fixes to an existing corpus is made from the same saved pages with `ingest decisions --pages-from <old>`, so the fixes are its only difference (v0c from v0b, 2026-11-05). A new crawl is for new data (v1).
- **Promotion:** if a v0 output comes out byte-identical at full scale (same SHA-256), it is promoted to v1 instead of rebuilt.
- **Data cards:** each version's card records the file names, line counts and SHA-256 hashes (`lexroute card corpus`, `questions_card_v1.md`).
- **Raw is read-only.** Only the scrapers write into `data/raw/`, and they only add files. Statute and decision pages are shared by every version; the decision listing pages are kept per version under `data/raw/decisions/_listings/<version>/` (agreed 2026-11-04).

## Splits and the test seal

- **Split names:** `train`, `dev`, `test`, plus `m0` for M0-scale seeds. An M0 seed joins train only if every gold unit is byte-identical in v1 (`questions carry`); never test.
- **The seal:** any file whose name starts with `test_` is sealed. Code refuses to read it unless it passes `sealed_test_ok=True`, which only the P6 test run and P7 scoring may do. The unsplit `questions_vN.jsonl` holds the test seeds too, so every reader outside question generation loads seeds with `io.read_unsealed_seeds`, which withholds the test rows under the same flag; a test fails if a module reads seeds any other way (added 2026-11-15).

## Runs and the registry

- **Run IDs:** condition\_split\_date\_commit, e.g. `C3_m0_20261110_a1b2c3d` (date `YYYYMMDD`, 7-character commit). Resuming a run keeps its ID. A new run that would reuse an ID gets `_2`, `_3`, …
- **Register first:** every run adds its row to `runs/registry.csv` with status `running` before it starts, then sets `done` or `failed`. Rows are never deleted.
- **Hardware:** the GPU name from `nvidia-smi`, or the API model ID, read at run start.
- **The run manifest:** `runs/<run_id>.manifest.json`, written once at registration: the code commit, the installed packages, each prompt's fingerprint, the model's `models.yaml` entry and the data files' fingerprints. `--resume` is refused when any of them changed (Build specs, *Run manifest*; added 2026-11-15). A `code_tag` ending in `-dirty` means the run came from a checkout with uncommitted changes; a thesis run never has it, because Colab installs a tag.
- **One session at a time on a Drive folder** (added 2026-11-15). The registry is one file, and Drive shows another session's writes late. Two Colab sessions on the same `lexroute-ph/` folder can take the same run ID or drop each other's rows, so runs are started one session at a time: finish (or stop) one model's session before starting the next. A new run refuses to start if the log file of its ID already exists without a registry row.

## Gates, tags and code

- **Gate tags:** `gate-P0`, `gate-P1`, `gate-G2a` (writers and bands at M0 scale), `gate-P3`, `gate-M0`, `gate-P2`, … on the commit that passes the gate. Colab notebooks install the package at a tag, never at a branch.
- **Step tags:** when a notebook needs code before the next gate, tag the merge commit on `main` with the scope and step, e.g. `m0-p1.6` (agreed 2026-11-04). Never move a tag; a fix gets a new one (`m0-p1.6b`).
- **Commit messages** start with the runbook step ID: `P1.2: parse article headings`.
- **Random seed:** `2026`, stored as `seed` in `configs/base.yaml`. Frozen at P0.2.
- **Configs:** `configs/base.yaml` plus one `cN.yaml` per condition that sets `condition` and only what differs.
- **Dates and times:** ISO 8601. Timestamps are UTC with a `Z`, e.g. `2026-11-03T16:10:42Z`.
- **Prompts:** `prompts/<name>_vN.txt`. Once used in a registered run, a prompt is never edited; a change goes into `_v(N+1)`. Question prompt sets: `v1`, `v2`, and `v3` (set `v2` with `check_v2`; every new question version uses `v3`).

## Models (P2, P3.6, P4.3, P4.4; agreed 2026-11-06)

- **Names:** every model has one short key in `configs/models.yaml` (`gemma-4-31b`, `glm-5.2`, `muse-glimmer-30b`, …). Configs, logs and the registry use that key; the file maps it to the Hugging Face ID or API model ID.
- **Pinning:** open models are pinned to a weights commit, hosted models to a dated API version, recorded as `revision`. A changed revision is a new model for the registry.
- **Hosted providers:** call the official API. If a model is only reachable through OpenRouter, pin the provider (fallbacks off), because OpenRouter can otherwise serve the same ID from different hosts and precisions. Log the provider on every call. MiniMax M3 is the one exception: it goes through OpenRouter, pinned to MiniMax, because the official minimum top-up was out of reach (decided 2026-11-07; Build specs, `configs/models.yaml`). Run hosted batch jobs in off-peak hours where the provider charges less (DeepSeek: off-peak is half price; peak is 01:00–04:00 and 06:00–10:00 UTC, Monday to Friday).
- **Model family:** two models are in the same family if (1) the same organization trained them, (2) one is fine-tuned, distilled or merged from the other, or both from the same base, or (3) its model card or paper says a main part of its training data came from the other's outputs. Writing, answering and judging never share a family (Design, *How the models are chosen*). Record each model's family in `models.yaml` from its model card, with the date read.
- **Keys:** API keys live in `.env` under the names in `.env.example`, never in git.

## Code-switch counting (P2.4, P3.1; agreed 2026-11-06)

The algorithm is in Build specs (*Code-switch ratio*); this section records its word lists and hand lists. Decided 2026-11-06 (D4, option B′), filled in at P2.4 rather than P3.1 because the writer bars use the band.

- Tokens: runs of letters, keeping hyphenated words whole. Words with digits (numbers, peso amounts, unit IDs) are skipped, and so is a capitalised word without a hyphen that doesn't start a sentence (a name or an acronym), except the pronoun *I*.
- Tagging order, first match wins:
  1. The homograph list below → **Tagalog**.
  2. Filipino Zipf ≥ English Zipf + 1.0 → **Tagalog** (so *isang*, *ibig*, *ilang*, *pala* never reach the affix rule).
  3. A Tagalog prefix on an English stem → **English** (*i-evict*, *magfile*, *nagfa-file*).
  4. English Zipf ≥ Filipino Zipf and ≥ 2.5 → **English** (*security*, *okay*, *file*).
  5. A hyphenated word whose parts agree → that language (*araw-araw*).
  6. Otherwise lingua (English vs Tagalog) at confidence ≥ 0.80, else *unknown* and left out.
- ratio = English ÷ (English + Tagalog).
- Bands: low below 0.10, mid 0.10–0.30, high above 0.30 (proposed; confirmed at M0 scale, frozen at P6.1).

**The word lists**

- [x] **Tagalog wordlist:** wordfreq 3.1.1, the Filipino list (`fil`, the "small" list, 30,270 words), read with `zipf_frequency(word, "fil")`. Code: Apache-2.0. Data: CC BY-SA 4.0, as wordfreq's README states (it credits the sources it was built from). The data ships inside the package. `pyproject.toml` pins `wordfreq==3.1.1` (and `lingua-language-detector==2.1.1`) exactly, so the laptops (through `uv.lock`) and Colab (through pip, which does not read the lockfile) count with the same lists, and the same word always gets the same score (pinned exactly on 2026-11-15; before that only `uv.lock` held the version).
- [x] **English wordlist:** wordfreq 3.1.1, the English list (`en`), read with `zipf_frequency(word, "en")`. Same licences.
- [x] **Language ID for leftover words and the whole-question check:** lingua 2.1.1 (`lingua-language-detector`, Apache-2.0), limited to English and Tagalog, offline.

**The hand lists**

- [x] **Prefixes** (rule 3): *i, ipa, ipag, mag, nag, ma, na, pa, mang, maka, naka, pinag, mai, nai*. Each may be followed by a hyphen and by one repeated syllable of 1–3 letters with a hyphen (*nagfa-file*, *mag-a-apply*). The stem must have English Zipf ≥ 2.5 and must not be clearly Tagalog by rule 2. The spec's first list (*i, mag, nag, ma, pa, ipa, mang*) plus the common completed and abilitative forms (*na, naka, maka, nai, mai*) and *ipag, pinag*.
- [x] **Enclitics and *nang*/*ng*:** *ba, na, pa, po, nang, ng* are on the homograph list, so they always count as Tagalog words (each counts once, like any word). Their Filipino Zipf is 2.1–4.0 above English, so rule 2 would catch them too; the list makes the rule explicit.
- [x] **Homograph list** (rule 1), 24 words. Built on 2026-11-06 by listing every word in the Filipino list with Zipf ≥ 3.5 that is within 1.0 of its English score (4,392 words, nearly all English words used in Taglish, or names) and keeping the Tagalog words a legal question could contain:

| Word | Tagalog sense | Why it needs the list |
| --- | --- | --- |
| may | there is, has | English *may* (Filipino 6.82, English 5.98) |
| para | for, so that | Also Spanish/English *para*; kept for the spec's examples |
| na, pa, ba, po | enclitics | Short English collisions (*na*, *pa*, *po*) |
| ako, ko | I, my | Kept for the spec's examples |
| nang, ng | linkers | *ng* collides with abbreviations |
| at | and | English *at* |
| man | even, also | English *man* |
| ring | also (after a vowel) | English *ring* |
| sang | one (short for *isang*) | English *sang* |
| dating | former; arriving | English *dating* |
| ate | older sister | English *ate* |
| bale | so, basically | English *bale* |
| halo | mixed | English *halo* |
| san | where (short for *saan*) | Name prefix *San* (skipped when capitalised mid-sentence) |
| un | that (short for *iyon*/*yun*) | French/English *un-* |
| ha | tag question | English *ha* |
| napa | was made to | English *Napa* |
| e | particle (*e kasi*) | Single letter |
| nay | mother (*Nay*) | English *nay* |

How often the counter agrees with a person is measured by the hand check (review guide RG-04, `lexroute questions words`).

Known misses (listed in review guide RG-03 so reviewers don't re-report them): a Tagalog word that is also English and not on the list counts as English; nativised spellings (*kontrata*, *aplay*) count as Tagalog; *okay* and *ok* count as English.

**Legal terms, names and numbers in the ratio** (P3.1; written 2026-11-12). Legal terms get no rule of their own: an English legal term counts as English like any other English word (*lessee*, *ejectment*, *deposit*), a Filipino one counts as Tagalog (*testamento*, *mana*), and a nativised spelling counts as Tagalog (*kontrata*, above). An affixed English legal word follows the affix rule (*i-evict*, *nag-file* → English). Words with digits (article numbers, G.R. numbers, peso amounts) and capitalised mid-sentence names are skipped, as in the tokens rule above. The router's `cs_ratio` uses exactly this counter (`features.py` calls `questions/codeswitch.py`).

## Router features (P3.1; decided 2026-11-12)

The query features of Build specs, *Router features*, counted by `features.py`. They need no LLM, and the same text always gives the same numbers. Lower-cased words come from the code-switch tokenizer above (runs of letters and digits, hyphenated words whole), and phrase cues are matched as whole words on the lower-cased question with punctuation removed.

- **`lang`:** lingua on the whole question, English vs Tagalog only (the same call as the `language_ok` check): `en` or `fil`. It is read from the text, never from the question's `-EN` or `-FIL` label, because a live question has no label. An English-framed Taglish question (*"Can I file a case kasi …"*) reads as `en`.
- **`cs_ratio`:** the code-switch ratio above, English ÷ (English + Tagalog), for **every** question, so a pure-English question is about 1. A question with no counted words gets 1 if `lang` is `en`, 0 if `fil`. English homographs on the list still count as Tagalog in an English question (*"May I …"*), so an English ratio can sit a little below 1.
  - *Why (decision 1, option A):* one scale for "how English is the question": English about 1, heavy Taglish 0.3–0.5, near-pure Tagalog about 0. That is the scale Design's expected policy reads (the more English, the more likely R1 is enough). Forcing 0 for English (the spec's earlier wording) would give English the value of pure Tagalog, so a linear router would need `lang` to undo it. C6 uses neither feature, so only C5 and C7 see the difference.
- **`n_tokens`:** the number of words, numbers and names included.
- **`n_clauses`:** the number of pieces with at least one word after splitting at `. ? ! ; ,`. Punctuation between two digits (*1,500*, *1.5*) doesn't split, and neither does the period of an abbreviation (*Art.*, *Arts.*, *No.*, *Nos.*, *G.R.*, *Sec.*, *Mr.*, *Mrs.*, *Ms.*, *Dr.*, *Atty.*, *Jr.*, *Sr.*, *vs.*, *e.g.*, *i.e.*, *etc.*).
- **`n_connectives`:** hits on the connective lists, each occurrence counted. An `en` question uses only the English list, so the English preposition *at* is not counted; a `fil` question uses both, because Taglish uses *if* and *but*.
  - English: *and, or, but, if, unless, because, when, while, although, after, before, then*.
  - Filipino: *at, o, pero, ngunit, subalit, kung, kapag, pag, kasi, dahil, kahit, habang, bago, pagkatapos, saka*.
  - Left out: *tapos*, which is as often "finished" (*hindi pa tapos ang kontrata*) as "and then". Known miss: *bago* also means "new" and still counts.
- **`n_legal_terms`:** hits on the glossary below, each occurrence counted. A word hits if it is a glossary entry, or an English entry plus *s* or *es*, or, for a hyphenated word, if its last part does (*i-evict* → *evict*; *nag-file* → *file*, which is not an entry, so no hit). Known misses: an unhyphenated affixed form (*nagrent*) and a Filipino form not on the list (*ipinamana*) don't hit.
- **`has_article_ref`:** true if the question names an article (*Art. 1673*, *Arts. 1670*, *Article 1673*, *Artikulo 1673*), a G.R. number (*G.R. No. 123456*, *GR 123456*), or a bracketed ID (*[CC-1673]*).
- **`qtype_*`:** one-hot over definition, permission, procedure, consequence, other, from phrase cues. The first type in this order whose cue appears wins:
  1. **consequence:** *what happens, what will happen, what would happen, what if, consequence, consequences, mangyayari, paano kung*. First, because *paano kung* means "what if", not "how".
  2. **procedure:** *how do, how can, how should, how to, how does, what should i do, what do i do, what steps, steps, process, paano, proseso, dapat kong gawin, dapat gawin*. Before permission and definition, so "how can I" and "what is the process" are procedures.
  3. **permission:** *can i, can we, can my, can the, can a, can he, can she, can they, could i, may i, allowed, is it legal, entitled, have the right, right to, pwede, puwede, pwedeng, puwedeng, maaari, karapatan, bawal*.
  4. **definition:** *what is, what are, what does, what's, mean, meaning, ano ang, ano ba ang, anong, ibig sabihin, kahulugan*.
  5. **other:** no cue.
  The seed's `spec.question_type` is never read: the router must work on text alone. How often the cues agree with it is reported on the M0 questions.
- **Probe features:** one cheap search on the question as written, BM25 and dense, each list cut to `retrieval.per_list_k` and fused with RRF (`assemble.rrf`). The probe's lists are R1's lists, so a run that takes R1 reuses them.
  - `probe_top1`: the top fused RRF score, unnormalised (at most 2 ÷ 61 with two lists; exactly that when both lists rank the same unit first); 0 if nothing was found.
  - `probe_gap12`: rank 1's fused score minus rank 2's (rank 1's score when there is only one unit).
  - `probe_agree`: the BM25 and dense top 10s by `unit_id`: shared ÷ all distinct (Jaccard); 0 if both are empty.
  - `probe_decision_share`: decision passages ÷ units in the fused top 10; 0 if empty.
  - `probe_n_laws`: distinct law codes (the `cite_id` before its dash: `CC`, `RA9653`, `ROC70`) among the statutes in the fused top 10. Nearly always 1 at M0 scale, where the corpus is the Civil Code only.

**The glossary** (`n_legal_terms`), 110 entries in three parts:

- [x] **The 21 legal role words** of Build specs, *Banned terms* (*lessor, lessee, vendor, vendee, obligor, obligee, heir, donor, donee, mortgagor, mortgagee, bailor, bailee, depositor, depositary, usufructuary, testator, devisee, legatee, pledgor, pledgee*).
- [x] **The 15 terms of art** of *Banned terms*, prompt set v2 (*usufruct, easement, servitude, novation, rescission, accretion, alluvion, avulsion, solidary, legitime, collation, antichresis, subrogation, quasi-delict, laches*).
- [ ] **Everyday Civil Code words**, written for P3.1 (*proposed*; confirm with the boxes at the end), 74 entries, for the topics of the M0 books (IV obligations and contracts, III succession and donation, II property):
  - English (41): *annul, breach, co-ownership, contract, damages, debt, deposit, donate, donation, eject, ejectment, estate, evict, eviction, guarantor, guaranty, inherit, inheritance, interest, lease, liability, liable, loan, mortgage, nuisance, obligation, ownership, partition, payment, pledge, possession, prescription, property, rent, rescind, sale, testament, title, void, voidable, warranty*.
  - Filipino (33): *ari-arian, bayad, benta, bilihan, danyos, deposito, donasyon, garantiya, hatian, interes, isangla, isinangla, kasunduan, kontrata, magmamana, mamana, mana, minana, paalisin, pag-aari, palayasin, pautang, paupahan, pinaalis, pinalayas, renta, sangla, sinangla, tagapagmana, testamento, titulo, upa, utang*. The common inflected forms are listed one by one, because the affix rule only strips Tagalog prefixes from English stems.
  - Left out on purpose: the persona words (*tenant, landlord, buyer, seller, borrower, lender, neighbour, landowner, co-owner, farmer, widow, widower*), because Stage B is given the persona, so they appear in nearly every question by design and would measure the plan, not the asker; *will*, because it is also the English modal verb (*testament* and *testamento* stand for it); *owner* and *may-ari*, because nearly every property question has them.
- *Why (decision 2, option B):* prompt set v2 bans the 36 fixed words from every generated question, so a glossary of those alone would be about 0 on every question, a feature with no information. The everyday words measure what Design asks for, how much legal vocabulary the person used, in either language. The corpus can't supply a glossary: its statute records keep Title and Chapter numbers (`VIII`, `2`), not their names. The list is hand-made, and the thesis says so.

## Agreement

- [ ] Calimlim, Leander Keith A.
- [ ] Estrella, Eriza Cheyenne B.
- [ ] Navalta, Anthony Cedric B.
