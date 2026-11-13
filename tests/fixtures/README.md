# Test fixtures

| Path | What it is |
| --- | --- |
| `raw/` | Saved LawPhil pages, unmodified (see `raw/README.md`) |
| `golden/` | Golden files for the parsers (e.g. Art. 1673) |
| `corpus_small.jsonl` | The FAKE fixture corpus (Testing: about 30 articles and 10 decision passages). 30 statute units `CC-9001`–`CC-9030` (3 with no book before Book I, 5 each in Books I–III, 7 in Book IV, 5 with no book after it) and 10 passages of `GR-000001`–`GR-000004`, mixed in one file and told apart by `type`. The text is made-up words marked FAKE, not law. `CC-9006`, `CC-9021` and `GR-000004:issues:1` are too short for the known-item check, and two rulings share a "WHEREFORE, the FAKE petition is DENIED …" opening, so both are skipped. Generated once by a seeded script (2026-11-04); edit it only together with the tests that count its units |
| `questions_small.jsonl` | Six FAKE seeds over `corpus_small.jsonl` for `lexroute run` (P3.8): `S0001` (simple, CC-9001's words), `S0002` (complex: two connectives or more, so C5 takes R3; gold CC-9004 and CC-9020, which GR-000001 cites), `S0003` (mostly-Tagalog Filipino, so C5 takes R2), `S0004` (out of scope), and two that `run` must skip: `S0005` (`DROP`) and `S0006` (split `train`). Written 2026-11-13 by a short script from the `Seed` schema; the texts are made up and marked FAKE |
