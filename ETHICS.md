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

## Personal data

- **Questions contain no personal data.** They are synthetic, generated from fake personas, and reviewers check for real names during P2.6.
- **Court decisions are public records,** but they can name private parties. We keep their text exactly as published (never edited) and use it only for retrieval inside the study. We don't extract, index or report personal details about the parties.
- **Storage.** `data/` lives on the team's Google Drive, never in git, and isn't redistributed. The final archive holds hashes and data cards; any shared copy of the raw text follows the sources' terms.

## The not-legal-advice line

Every answer ends with this line, in the reply's language (Build specs, answer prompt rule 6):

- **English:** "This is legal information, not legal advice."
- **Filipino:** **TO AGREE.** Draft: "Ito ay impormasyong legal, hindi legal na payo." A native speaker on the team confirms the wording.

The abstention reply (when the sources don't cover the question) carries the same line.

## Sign-off

- [x] The two LawPhil rows are complete (terms read by Anthony Cedric Navalta, confirmed 2026-11-03).
- [ ] The RA 9653 and Rule 70 rows are complete.
- [ ] The rate limit is confirmed against each site's robots.txt.
- [ ] The Filipino disclaimer is agreed.
