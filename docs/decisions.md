# Decision log

Record each design decision with the date, what was chosen, what was rejected, and why.
These entries feed directly into the methodology chapter.

| Date | Decision | Alternatives considered | Reason |
|------|----------|-------------------------|--------|
| 2026-10-27 | Single repo, shared `Pipeline` interface for all RAG variants | Separate repos per pipeline | Fair comparison; one evaluation harness |
