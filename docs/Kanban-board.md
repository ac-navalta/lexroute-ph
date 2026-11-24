# Kanban board

The thesis names Kanban as the software development methodology (Chapter 3).
The paper describes a shared board, a limit on work in progress, written
policies, daily check-ins with a planning meeting every two weeks, and four
milestone reviews, so the team
keeps all five for real. This page sets them up. The board lives on GitHub
Projects, linked to this repository.

**Board:** https://github.com/users/ac-navalta/projects/4 (created 2026-11-24).
Every card is an issue in this repository with the label `kanban` and its
milestone label (`M1`–`M4`); the starting cards are issues #72–#88. Opening an
issue with the `kanban` label adds it to Backlog, and closing it moves it to
Done (the board's workflows). Moves between Ready, In progress and Review are
made by the team on the board.

## 1. Create the board (one time, about 10 minutes, any member)

1. On GitHub, open the repository, then **Projects → Link a project → New
   project**. Choose the **Board** template and name it `LexRoute-PH Kanban`.
2. Open the **Status** field (⋯ on any column → *Edit details*, or *Settings →
   Status*) and set its options, in this order:
   `Backlog`, `Ready`, `In progress`, `Review`, `Done`.
3. **Work-in-progress limit.** On the `In progress` column, ⋯ → *Set limit*.
   The team chooses the number and writes it in the policy table below. GitHub
   shows the column in red when the limit is passed; it does not block a move.
4. Add a single-select field **Milestone** with options `M1 Feasibility`,
   `M2 Full data`, `M3 Tuning and router`, `M4 Final evaluation`.
5. Add a text field **Step** for the runbook step ID (for example `M0.2`,
   `P2.6`), so every card leads back to the runbook.
6. **Settings → Manage access:** add all three members as *Write*. Add the
   adviser as *Read* if they want to see the board.
7. Add the starting cards from section 4: in `Backlog`, *+ Add item* and type
   the title. A card can stay a draft. Convert it to an issue only when it
   needs a discussion thread.

## 2. Written policies

These are the rules the paper refers to. Change them only at a planning meeting, and
note the change in the log.

| Policy | Rule |
| --- | --- |
| Pulling work | A member takes a card from `Ready` when they have room under the limit. Nobody pulls from `Backlog` directly |
| Work-in-progress limit | `In progress` holds at most **___** cards (set by the team at the first planning meeting) |
| Priority | At each planning meeting, the cards that test the most uncertain part of the design go to `Ready` first. These are often small pilots run before the full component |
| Waiting | A card that waits on someone outside the team (the legal experts, a Colab or cloud run) stays in its column with a note saying what it waits for |
| Review | Another member reviews every card before `Done`. Cards that produce data are also checked by eye, using the run sheet or review guide, and by the legal experts where legal judgment is needed. A card that fails review goes back to `In progress` |
| Definition of done | Tests pass (CI green); the review is done; the docs are updated (`docs/PROGRESS.md`, and `docs/Repo-tour.md` if files changed); for a real run, the *Run report* issue is filed |
| Freeze | No card may read the test split before P6. After the freeze (P4.6, P5.5, P6.1), no card may change the system or the analysis plan, except a recorded error correction, which goes in the deviation log |

## 3. Meetings and milestones

**Every day: check-in.** A short check-in at the board: what each member
finished, what comes next, what is blocked. Update the cards; a blocked card
gets a comment saying what it waits for. No log entry needed.

**Every two weeks: planning meeting.** Replenish (move the next cards to `Ready`), then reflect
(what slowed the work; change a limit or a policy if needed). Write one entry
in [`Kanban-log.md`](Kanban-log.md).

**Milestone review.** At the end of each milestone, the team reviews the
results and decides whether to proceed, revise or simplify. The decision goes
in the log, with the evidence.

| Milestone | Runbook steps | Review |
| --- | --- | --- |
| M1 Feasibility | P0, the M0-scale pass (P1, P2 to G2a, P3, M0.1–M0.3) | The M0 gate |
| M2 Full data | P1–P2 at full scale | Gates G1, G2 |
| M3 Tuning and router | P3 at full scale, P4, P5 | Gates G3–G5 and the freeze |
| M4 Final evaluation | P6–P8 | The defense |

## 4. Starting cards (state on 2026-11-24; created as issues #72–#88)

Taken from `docs/PROGRESS.md` and the runbook. Check the first column
against the latest `PROGRESS.md` before adding them.

| Status | Card | Step | Milestone |
| --- | --- | --- | --- |
| Done | M0.1 run C0–C5 on the M0 questions | M0.1 | M1 |
| Done | Retrieval, citation and cost scores; readings (RS-15) | M0.2 | M1 |
| In progress | 40-answer dry-run grading by the members (RS-16, RG-06) | M0.2 | M1 |
| Ready | Judge run on the M0 answers (RS-17) | M0.2 | M1 |
| Backlog | Disagreement, flip rate and route mix from the judge's grades (7b) | M0.2 | M1 |
| Backlog | M0 report, test-size calculation, M0 gate | M0.3 | M1 |
| Review | All three members review the corpus card (RG-01) | P1.7 | M1 |
| Backlog | Send reviewer requests | P0.4 | M1 |
| Backlog | MiniMax M3 qualification, or the record that it did not qualify | P2.1 | M2 |
| Backlog | Full-scale corpus: statutes, decisions, indexes, data card | P1.1–P1.7 | M2 |
| Backlog | Full-scale questions: plan, generation, checks, review, seal | P2.1–P2.9 | M2 |
| Backlog | Full-scale routes, assembly and scoring checks | P3 | M3 |
| Backlog | Pilots and freeze config v1 | P4.1–P4.6 | M3 |
| Backlog | Router training, threshold and freeze | P5.1–P5.5 | M3 |
| Backlog | Pre-registration, validity checks, the test run | P6.1–P6.4 | M4 |
| Backlog | Scoring: pools, relevance, metrics, human sample, judge, oracle | P7.1–P7.8 | M4 |
| Backlog | Analysis and write-up | P8.1–P8.7 | M4 |

Split a large card into smaller ones when it moves to `Ready`, for example
P2.6 into one card per reviewer batch.
