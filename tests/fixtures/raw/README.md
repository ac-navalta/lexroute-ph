# Saved source pages (test fixtures)

Full, unmodified copies of LawPhil pages, saved on 2026-11-03 by `lexroute.scrape.cache.Fetcher` (the same polite fetcher the scrapers use). Parser tests read these offline, and CI never touches the network. The team decided to commit full pages.

**Attribution.** These pages come from **The LawPhil Project, Arellano Law Foundation** (https://lawphil.net). The site's pages carry a Creative Commons Attribution-NonCommercial 4.0 notice. The statutes and court decisions themselves are works of the Philippine government (RA 8293, sec. 176). They are used here for non-commercial academic research only.

| File | Why it is a fixture |
| --- | --- |
| `lawphil.net/statutes/repacts/ra1949/ra_386_1949.html` | The Civil Code (RA 386), the whole page: statute parser, Art. 1673 golden test |
| `lawphil.net/executive/execord/eo1987/eo_209_1987.html` | The Family Code (EO 209): its repealing clause (Art. 253 on this page) is the source of the first-pass `repealed` flags |
| `www.lawphil.net/judjuris/judjuris.html` | Main jurisprudence index: links to the year pages |
| `www.lawphil.net/judjuris/juri2025/juri2025.html` | 2025 year page: links to all 12 month pages |
| `www.lawphil.net/judjuris/juri2026/juri2026.html` | 2026 year page, partial: only Jan, Feb, Apr and Aug were listed when saved |
| `www.lawphil.net/judjuris/juri2025/jan2025/jan2025.html` | A month page: 29 decisions, with separate-opinion links and a "262727-28" range |
| `.../jan2025/gr_251903_2025.html` | Civil case between private parties |
| `.../jan2025/gr_262727_2025.html` | Consolidated G.R. numbers ("262727-28") |
| `.../jan2025/gr_258710_2025.html` | Criminal caption ("People of the Philippines vs. ...") |

Don't edit these files. If LawPhil changes its layout, save a new copy beside the old one and add a test for both.
