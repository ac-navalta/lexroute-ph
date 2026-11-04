# Saved source pages (test fixtures)

Full, unmodified copies of LawPhil pages, saved on 2026-11-03 by `lexroute.scrape.cache.Fetcher` (the same polite fetcher the scrapers use). Pages marked *from the v0 crawl cache* were copied byte for byte from `data/raw/decisions/` after the live v0 run, with no extra request. Parser tests read these offline, and CI never touches the network. The team decided to commit full pages.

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
| `www.lawphil.net/judjuris/juri2025/apr2025/apr2025.html` | Month page with a date typed `April 2,2025` (no space after the comma). From the v0 crawl cache |
| `www.lawphil.net/judjuris/juri2025/aug2025/aug2025.html` | Month page with dates typed `August 6 , 2025` (a space before the comma). From the v0 crawl cache |
| `www.lawphil.net/judjuris/juri2025/nov2025/nov2025.html` | Month page with a letter-prefixed G.R. number (`G.R.No. E-01837`) and dates typed `November 3,2025`. From the v0 crawl cache |
| `www.lawphil.net/judjuris/juri2026/jan2026/jan2026.html` | Month page with greyed-out rows (`<a class=nya xref=...>`): listed, but no HTML page yet. From the v0 crawl cache |
| `.../juri2026/feb2026/gr_268658_2026.html` | Second page layout: plain `RESOLUTION` title. From the v0 crawl cache |
| `.../juri2025/feb2025/gr_259051_2025.html` | `(Formerly UDK No. 17094)` inside the G.R. line. From the v0 crawl cache |
| `.../juri2025/mar2025/gr_255602_2025.html` | `SPECIAL THIRD DIVISION`; ponente printed `LOPEZ, J., J.:`. From the v0 crawl cache |
| `.../juri2025/oct2025/gr_260640_2025.html` | Ponente `LEONEN, ACTING C.J.:`. From the v0 crawl cache |
| `.../juri2025/oct2025/gr_267379_2025.html` | Ponente line before the `DECISION` title. From the v0 crawl cache |
| `.../juri2025/oct2025/gr_223961_2025.html` | No title line between the caption and the ponente. From the v0 crawl cache |
| `.../juri2025/dec2025/gr_252875_2025.html` | Title with a note: `D E C I S I O N (BASED ON COMPROMISE AGREEMENT)`. From the v0 crawl cache |
| `.../juri2025/feb2025/gr_238846_2025.html` | Consolidated case, en banc: two more G.R. lines without brackets (`G.R. No. 238852`, `G.R. No. 238862`), each before its own caption part. From the crawl cache in `corpus_v0b_2026-11-03.tar.gz`, copied 2026-11-04 |
| `.../juri2025/may2025/gr_222312_2025.html` | Consolidated case: three bracketed G.R. lines (`[G.R. No. 222313]` …). From the crawl cache in `corpus_v0b_2026-11-03.tar.gz`, copied 2026-11-04 |
| `.../juri2025/mar2025/gr_257827_2025.html` | Consolidated case: bold bracketed G.R. lines, one with `(FORMERLY UDK No. 17265)`; plain `DECISION` title. From the crawl cache in `corpus_v0b_2026-11-03.tar.gz`, copied 2026-11-04 |
| `.../juri2025/aug2025/gr_260233_2025.html` | Two numbers in the first G.R. line (`G.R. No. 260233 and G.R. No. 266039, August 12, 2025`), then a second G.R. line. From the crawl cache in `corpus_v0b_2026-11-03.tar.gz`, copied 2026-11-04 |

Don't edit these files. If LawPhil changes its layout, save a new copy beside the old one and add a test for both.
