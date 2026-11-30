# Ethics, sources and limits (P0.5)

**Status: draft.** The cells marked **TO CHECK** need a person to read the site's robots.txt and terms of use and fill them in. Nobody scrapes until every M0 source row is complete (Gate G0).

## Sources

| Source | Used for | Start URL | robots.txt | Terms of use | Checked by, on |
| --- | --- | --- | --- | --- | --- |
| LawPhil: Civil Code (RA 386) | Statutes (P1.1) | `https://lawphil.net/statutes/repacts/ra1949/ra_386_1949.html` | None: `/robots.txt` returns 404, so nothing is disallowed and there is no crawl-delay; our 5 s limit applies | Read by a person. Pages carry a CC BY-NC 4.0 notice: non-commercial use with attribution | robots.txt: Claude Code, 2026-11-03; terms: Anthony Cedric Navalta (confirmed 2026-11-03) |
| LawPhil: SC decisions index | Jurisprudence (P1.3) | `https://www.lawphil.net/judjuris/judjuris.html` (main index), crawling to the 2025 and 2026 year pages (e.g. `juri2026/juri2026.html`) | None: `/robots.txt` returns 404 on `www.lawphil.net` too | Read by a person. Same CC BY-NC 4.0 notice | robots.txt: Claude Code, 2026-11-03; terms: Anthony Cedric Navalta (confirmed 2026-11-03) |
| RA 9653 (Rent Control Act of 2009) | Statutes (P1.1) | **TO CHOOSE** | **TO CHECK** | **TO CHECK** | |
| Rules of Court, Rule 70 | Statutes (P1.1) | **TO CHOOSE** | **TO CHECK** | **TO CHECK** | |

Both LawPhil start URLs were given by the team. `lawphil.net` and `www.lawphil.net` are separate hosts for robots.txt; both were checked.

**Attribution.** Anything we publish or share that uses LawPhil pages credits *The LawPhil Project, Arellano Law Foundation*. The underlying statutes and decisions are Philippine government works, which have no copyright (RA 8293, sec. 176), but LawPhil's pages carry a CC BY-NC 4.0 notice.

## Scraping rules

All scraping follows these rules. The scraper code enforces them, and live scraping runs only when a person starts it.

- **Robots first.** The scraper reads each host's robots.txt before the first request and skips any disallowed URL, logging it as `skipped_robots`. A robots.txt that refuses us (401, 403) or stays unreachable after one retry counts as "disallow everything".
- **Rate limit (proposed):** one request at a time, at most one request every 5 seconds per host. A robots.txt `Crawl-delay` that is longer wins.
- **Cache everything.** Every page is saved raw under `data/raw/` with its URL, retrieval time and SHA-256. A statute or decision page is never fetched twice. The listing pages (the jurisprudence index, year and month pages) change as LawPhil adds decisions, so each data version fetches them once and keeps its own snapshot (`data/raw/decisions/_listings/<version>/`); resuming the same version reuses it. Parsing reads only the cache.
- **Failures.** Retry once after a transient failure (a network error, HTTP 429 or 5xx), backing off first (P1.3). Other answers, such as 404, are final and are not requested again in that run. Every failure is logged in `data/scrape_log_vN.csv`, and a rerun of the same version tries failed decisions once more.
- **Identify honestly.** The User-Agent names the project (`LexRoute-PH thesis research scraper`), with no impersonation of a browser and no personal contact details.
- **Scope.** Only the pages the study needs: the statutes above and one year of decisions in M0, then the chosen date window at full scale.

## Hosted model providers (P2.2–P2.4)

The two question writers are called through their providers' APIs (GLM 5.2 through Z.ai's official API; MiniMax M3 through OpenRouter, pinned to MiniMax, because MiniMax's own API needs a US$25 minimum top-up; decided 2026-11-07), from a team member's laptop (Stage A and B) and from Colab (the checks), with keys from `.env` or Colab's Secrets panel, never git (CONVENTIONS, *Models*). Approved by Anthony Cedric Navalta on 2026-11-06.

| Provider | Model | Sent | Terms of use / API data policy | Trains on API inputs? | Keeps inputs for | Checked by, on |
| --- | --- | --- | --- | --- | --- | --- |
| Z.ai | GLM 5.2 (`glm-5.2`) | Civil Code article text; decision passages; generated situations, questions and answer points | [Terms of service](https://chat.z.ai/legal-agreement/terms-of-service) (updated 2026-04-14); [privacy policy and DPA](https://chat.z.ai/legal-agreement/privacy-policy) (updated 2025-09-29). Operator: Jingsheng Hengxing Technology Pte. Ltd., Singapore; data "generally processed in Singapore" | No, unless we agree: "For enterprises and developers using API Services, we will not use your User Content for developing or improving Services unless you explicitly agree to such use." | No period stated: the DPA says API data is stored only "temporarily … for the purposes of providing the API Services or in compliance with applicable laws" | Claude Code, 2026-11-06 (user approved); confirmed by Anthony Cedric Navalta, 2026-11-07 |
| MiniMax | MiniMax M3 (`minimax-m3`) | The same | [Terms of service](https://platform.minimax.io/protocol/terms-of-service) and [API privacy policy](https://platform.minimax.io/protocol/privacy-policy), both effective 2026-03-30. Operator: Nanonoble Pte. Ltd., Singapore; data "stored in the data center located in the United States" | **Yes, it may**, with no opt-out in the terms: "you retain your ownership rights in Client input and generated content. We may use the input and generated content to provide, maintain, develop, and improve our Services, comply with applicable law, enforce our terms and policies, and keep our Services safe." (The privacy policy adds that personal data is not used "for training to profile or target consumers".) | No period stated: "We may retain and use your personal data for as long as it is necessary or permitted by law or to fulfil the purpose for which it was collected." | Claude Code, 2026-11-07 (pages rendered in a headless browser; user approved); confirmed by Anthony Cedric Navalta, 2026-11-07 |
| OpenRouter (the route to MiniMax M3, decided 2026-11-07) | The same text, passed on to MiniMax (pinned, fallbacks off) | [Terms](https://openrouter.ai/terms); [privacy and logging](https://openrouter.ai/docs/features/privacy-and-logging). Operator: OpenRouter, Inc., New York, USA | No: "We do not train on your data." Routing to providers that may train (MiniMax, per its terms above) must be switched on in the account's privacy settings | "Prompt and completion are not logged by default"; request metadata (time, model, token counts) is kept. Unused credits may expire after 365 days | Claude Code, 2026-11-07 (user approved); **a person confirms** |

- **What is sent is public, or made up.** Statutes and decisions are Philippine government works, already published by the Court and LawPhil. The situations and questions are synthetic, with fake personas. No team member's or reviewer's personal data is sent.
- **Decision passages can name private parties.** They are sent exactly as published, never edited (decided 2026-11-06), only the passages an L3 seed needs (at most 3 per seed). Nothing else about the parties is extracted or sent.
- **LawPhil's CC BY-NC notice.** Sending page text to a provider to write test questions is part of the study's non-commercial research use; the questions credit nothing to LawPhil because they quote nothing (the overlap and banned-term checks enforce that).
- **Budget.** About ₱210–400 for the M0 scale (55 seeds), at ₱63 per US$; run sheet RS-05 computes it from the providers' price pages on the day.
- **From 2026-11-10, only Z.ai receives text at M0 scale.** OpenRouter declined every card, so GLM 5.2 writes and checks all 55 M0 seeds (questions `v0b`). Before that, 27 Stage A prompts (public Civil Code text and published decision passages) went to MiniMax through OpenRouter on 2026-11-08 and 2026-11-09; their replies are kept in `v0` and used nowhere in `v0b`.
- **MiniMax may use what we send to improve its models** (its terms, above); Z.ai does not unless we agree. **Accepted (Anthony Cedric Navalta, 2026-11-07):** everything sent is public law text, published decision passages (unedited, at most 3 per L3 seed) or synthetic text with fake personas, and MiniMax plays no other role in the study, so its later use of our inputs cannot touch our results. The thesis states it in the ethics section and Methodology.

## Cloud GPU providers (full scale; decided 2026-11-22)

Colab could not hand out a G4 reliably (RS-12b, 2026-11-21), so full-scale GPU work moves to rented cloud machines (user, 2026-11-22). Only machines are rented: the open models (generators, judge, embedder) run on them under our own control, and **no model provider receives any text**. Accounts and credits: Anthony Cedric Navalta's AWS account (Paid plan, US$200 credit, expiring October 2027) and a teammate's Google Cloud US$300 new-customer trial (account holder to be named here; not yet claimed; claimed only when the full-scale runs are dated, because the trial runs 90 days from the claim; the pipeline lead's own Google account doesn't qualify, 2026-11-29). The Google credit is spent first once claimed; AWS is the reserve and pays for the M0.2 judge session.

| Provider | What runs there | Copied onto the machine's disk | Terms / data processing | Checked by, on |
| --- | --- | --- | --- | --- |
| Amazon Web Services (EC2) | `lexroute` at a git tag, on one RTX PRO 6000 96 GB machine (`g7e.4xlarge`, `us-east-1`; `us-east-2` as the backup; decided 2026-11-30 after the account's advanced features were activated, replacing the H100 in Sydney of 2026-11-29) | The corpus, indexes and questions from Drive; the run logs it writes (copied back to Drive) | [AWS Customer Agreement](https://aws.amazon.com/agreement/); [AWS data privacy](https://aws.amazon.com/compliance/data-privacy/) | **Acceptable** (2026-11-30): AWS doesn't access or use the content we put on the machine except to provide the service or as required by law; acceptable for public law text, synthetic questions and our own logs. Checked and agreed by all three members: Anthony Cedric Navalta, Leander Keith Calimlim and Eriza Cheyenne Estrella |
| Google Cloud (Compute Engine) | The same, on one RTX PRO 6000 machine (G4, Singapore; the machine type and zone confirmed when the trial is claimed) | The same | [Google Cloud terms](https://cloud.google.com/terms); [Cloud data processing addendum](https://cloud.google.com/terms/data-processing-addendum) | **To check before the first run: a person confirms** |

- **What is copied is what Drive already holds:** public law text, published decision passages, synthetic questions with fake personas, and our own logs. No reviewer's or annotator's personal data goes onto a machine.
- **Machines are stopped and their disks deleted after each session** (the cloud run sheet ends with that step and a check). Logs live on Drive, as now.
- **Spending guard:** a budget alert on each account before any machine starts. Since AWS's advanced features were activated (2026-11-30), the AWS account can't have a spend limit, so its budget alert is the only guard.

## Personal data

- **Questions contain no personal data.** They are synthetic, generated from fake personas, and reviewers check for real names during P2.6.
- **Court decisions are public records,** but they can name private parties. We keep their text exactly as published (never edited) and use it only for retrieval inside the study. We don't extract, index or report personal details about the parties.
- **Storage.** `data/` lives on the team's Google Drive, never in git, and isn't redistributed. The final archive holds hashes and data cards; any shared copy of the raw text follows the sources' terms.

## People who review, annotate and grade (added 2026-11-15)

The study asks people for judgments: the three members rate questions, two law students
judge relevance and grade answers, and a practising lawyer adjudicates and signs off the
test answers. Nothing about them is studied, and no personal data about them is collected
beyond their initials on their own work. Even so:

- **Taking part is voluntary,** and each reviewer is told in writing what the work is, how
  many hours it takes, how their judgments are used, and that they are named in the
  acknowledgements only if they agree.
- **Their judgments are stored by initials** in the sheet and the seed files; the grading key
  that links an answer to its condition stays with the pipeline lead (Build specs, *Columns
  of `grading`*).
- **TO CHECK before the first annotation (P2.8):** whether the University of the
  Cordilleras requires ethics clearance or a consent form for student annotators, and
  whether they may be paid or credited. The answer and its date are written here.

## How AI assistance was used (added 2026-11-15)

Stated here so the thesis and any paper can say it plainly.

- **The system under study uses language models by design:** the question writers (GLM 5.2),
  the three answering models and the judge. Their roles and limits are in Design, *How the
  models are chosen*.
- **The code, tests, run sheets and most of these documents were written with Claude Code**
  (Anthropic), working from the team's decisions. Every design decision was taken or
  approved by a member and is dated in Evidence and PROGRESS; where a choice was first
  proposed by the assistant, the record says so.
- **Run reports were filed by Claude Code** from the screen output, logs and accounts a
  member supplied, and each report says that at its top. The runs themselves were started
  and watched by a member.
- **Human judgments are human:** the naturalness and equivalence ratings, the code-switch
  hand tags, the legal review, the relevance labels and the answer grades are made by
  people, without an assistant.
- **What the members must be able to do without it:** explain every result and every rule
  to the panel, and rerun any step from its run sheet. Each member runs RS-01 and files
  their own report for that reason.

## The not-legal-advice line

Every answer ends with this line, in the reply's language (Build specs, answer prompt rule 6):

- **English:** "This is legal information, not legal advice."
- **Filipino:** "Ito ay impormasyong legal, hindi legal na payo." (agreed by Anthony Cedric Navalta, 2026-11-07)

The abstention reply (when the sources don't cover the question) carries the same line.

## Sign-off

- [x] The two LawPhil rows are complete (terms read by Anthony Cedric Navalta, confirmed 2026-11-03).
- [ ] The RA 9653 and Rule 70 rows are complete.
- [x] The rate limit is confirmed against each site's robots.txt.
- [x] The Filipino disclaimer is agreed.
- [x] MiniMax's use of inputs to improve its services is accepted (Anthony Cedric Navalta, 2026-11-07).
- [x] A person confirms the Z.ai and MiniMax rows (read by Claude Code, 2026-11-06 and 2026-11-07) before RS-05.
- [ ] A person confirms the OpenRouter row before RS-05.
- [ ] The university's requirement for annotators (clearance, consent, payment or credit) is checked and written above, before P2.8.
- [ ] All three members have read *How AI assistance was used* and agree it is accurate.
