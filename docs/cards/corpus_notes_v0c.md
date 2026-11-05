These notes record the team's decisions about v0c. The card copies them in; every number above them is computed from the files.

- **What v0c is.** v0b's saved pages re-parsed with the fixed parser (`lexroute ingest decisions --version v0c --pages-from v0b`), with no new crawl (user decision, 2026-11-05). The decision pages, the Civil Code and Family Code pages and the scrape log are v0b's; only the parsing differs. v0c replaces v0b as the M0 corpus. v0b is kept as built.
- **What changed from v0b**, all from fixes made after v0b was built (PROGRESS, 2026-11-03 to 2026-11-05):
  - Inside the Court's ruling, a heading that matches no cue (an issue number, a "G.R. No. …" line in a consolidated case, a quoted rule's caption) stays `ruling`; a heading that is only a numeral or letter keeps the current segment. In v0b, such headings turned the rest of the ruling `other`, sometimes including the Court's own disposition.
  - "Proceedings before the Court" is the Supreme Court's own proceedings, so its passages are `other`, not `facts`.
  - Every G.R. line of a consolidated case counts in `all_gr_numbers`, and the G.R. lines stay out of the caption. The first printed G.R. number is the `cite_id`: v0b's `GR-266039` is `GR-260233` here.
  - Citation and title regex fixes from the 2026-11-05 code review.
- **Statutes are unchanged.** `statutes_v0c.jsonl` should be byte-identical to `statutes_v0b.jsonl`: the statute parser's output did not change.
- **Carried over from v0b:**
  - 2026 is partial on LawPhil (January, February, April and August when v0b was crawled), and June 2025 lists one decision.
  - GR-278101 returned HTTP 404 twice: a dead link on LawPhil.
  - Rows with no HTML page (`nya`) were not fetched.
  - The six letter-prefixed G.R. rows (GR-E-01837, GR-E-02219, GR-E-02159, GR-E-02865, GR-E-02172, GR-E-00411) were skipped by the v0b crawl, so v0c doesn't have them either. They wait for the v1 crawl.
  - **Open:** whether to drop or flag the fallback decisions (about 17%) for M0.
