# Runbook

## How to use this runbook

The runbook has one live view, **Full scale**, which covers the whole study in **two passes through the same steps** (decided 2026-11-06): first **M0 scale**, a small pass on the v0 corpus (about 50 seeds, a C1–C5 run with the three generators, dry runs of scoring and judging, then the M0 gate), then **full scale** on v1. Where a step differs at M0 scale, it says so in an *At M0 scale* line. The old **M0 prototype** view is kept as the record of how the v0 corpus was built.

**Which view to read**

| You are… | Read |
| --- | --- |
| Doing any new step, at either scale | Full scale (its *Order of work* table shows where you are) |
| Checking how the v0 corpus was built | M0 prototype (the record) |

**Every step reads the same way**

- **Do:** the actions, in order.
- **Output:** the named files or records the step produces. Every output carries a version: M0-scale outputs are v0; full-scale outputs start at v1.
- **Done when:** the check that closes the step.
- **Why:** the design section or paper behind the step, when it is not obvious.

A step's input is the previous step's output unless it says otherwise. The exact file shapes, settings, prompts and commands for each step are in the Build specs tab.

**Step IDs make everything traceable.** P1.3 means phase 1, step 3. Use step IDs in commit messages, file headers and run-registry rows, so any file or number leads back to the step that made it.

**Suggested roles.** Assign one person per role. Everyone reviews every gate.

| Role | Leads phases | Also owns |
| --- | --- | --- |
| Data lead | P1 | Scraper health, data cards, Drive storage |
| Questions lead | P2, P7 | Reviewer contact, annotation guidelines, agreement reports |
| Pipeline lead | P3, P4, P5, P6 | CI, run registry, Colab runs |
| All three | P0, P8 | Pre-registration, analysis, writing |

**Four rules that never bend**

1. Nothing reads the test split before P6. Pilots and tuning use dev only.
2. Every run gets a row in the run registry *before* it starts.
3. Frozen means frozen. Changing a frozen choice reopens that phase's gate, and the change is logged.
4. Raw outputs are never edited. Scoring always reads the raw logs, so it can be rerun.

## Phases at a glance

The study runs as nine phases in a fixed order, twice: P1–P3 and the M0 run at M0 scale (P1 done as v0c, 2026-11-05; gates G2a and M0), then P1–P8 at full scale.

![Phase map · nine phases, eight gates, one test run](img/phase-map.png)

Each gate is a checklist at the end of its phase, in each view. Tick it before the next phase starts.

| Phase | Lead | Steps | Runs on |
| --- | --- | --- | --- |
| P0 Setup | All three | P0.1–P0.5 | Laptops, GitHub |
| P1 Corpus | Data lead | P1.1–P1.7 | Laptops; Colab G4 for the dense index |
| P2 Questions | Questions lead | P2.1–P2.9 (P2.4a at M0 scale) | Laptops; the two question-writer APIs; annotators and the lawyer |
| P3 Pipeline | Pipeline lead | P3.1–P3.9 | Laptops and CI; Colab for the smoke run |
| P4 Pilots | Pipeline lead | P4.1–P4.6 | Colab G4 and APIs; law students for judge calibration and the relevance-label check |
| P5 Router | Pipeline lead | P5.1–P5.5 | Colab G4 or API for the route runs; laptops for training |
| P6 Test run | Pipeline lead; all three sign | P6.1–P6.4 | The frozen generator setup |
| P7 Scoring | Questions and Pipeline leads | P7.1–P7.8 | Annotators and the lawyer; laptops; the judge |
| P8 Analysis | All three | P8.1–P8.7 | Laptops |
