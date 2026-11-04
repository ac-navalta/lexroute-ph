These notes record the team's decisions about v0b. The card copies them in; every number above them is computed from the files.

- **M0 corpus.** v0b is the M0 corpus (user, 2026-11-03). It holds the whole Civil Code and the decisions LawPhil lists for 2025 and 2026, which is wider than the runbook's "one full year". RA 9653 and Rule 70 are not in M0; they wait for full scale (user, 2026-11-04).
- **2026 is partial.** LawPhil's 2026 year page lists only January, February, April and August, and June 2025 lists one decision. The last decision date above is where this version's coverage ends.
- **GR-278101** returned HTTP 404 in both the v0 and the v0b runs, so it is a dead link on LawPhil.
- **Rows with no HTML page** (`<a class=nya …>`) were not fetched. LawPhil lists GR-278353 on its January 2026 page but dates it 2025-01-28.
- **Letter-prefixed G.R. numbers.** The v0b crawl skipped them, because `gr_numbers()` did not accept a letter prefix yet; the code accepts it from commit `45f3de2`.
  - GR-E-01837 (*Co vs. People*, 2025-11-03): v0b stays the M0 corpus without it, and the full-scale v1 crawl picks it up (user, 2026-11-03).
  - **Open:** this card also finds GR-E-02219, GR-E-02159, GR-E-02865, GR-E-02172 and GR-E-00411, skipped for the same reason. PROGRESS counted only GR-E-01837. No decision yet; the obvious one is the same as for GR-E-01837.
- **Re-parse differences.** The 7 passages that would change are the "Proceedings Before the Court" relabelling (`facts` → `other`) made after v0b was built (pre-merge review, 2026-11-03/04). v0b is kept as built.
- **Fallback segmentation** (17.4%): whether to drop or flag fallback decisions for M0 is still open.
