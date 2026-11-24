---
title: "Chapter 3 redraft: Software Development Methodology (Kanban) and Research Design key steps"
---

# How to use this file

This file has two parts. Part A goes into the manuscript. Part B lists the
other changes that should be made to the paper, for approval first; none of
them is in Part A.

- **A1** *replaces* the whole *Software Development Methodology* section
  (manuscript pp. 52–54, from "The proof-of-concept shall be developed using
  the Spiral model…" to "…revise, or simplify the design.").
- **A2** is *appended* to the end of the *Research Design* section, after the
  paragraph ending "…together with its confidence interval" on p. 52. The
  Research Design text above it is unchanged.
- The figures are `fig-research-design.png` (Figure 1) and `fig-kanban.png`
  (Figure 2). They are numbered in order of appearance: the Research Design
  comes first in the chapter. Renumber them if Chapters 1–2 gain figures.
- New references for the reference list are at the end of Part A.

# Part A. Text for the manuscript

## A2. Appended to the end of the Research Design

Figure 1 summarizes the research design and methodology of the study.

**Figure 1**

*Research Design and Methodology of the Study*

![](fig-research-design.png){width=100%}

The key steps of the research design, shown in Figure 1, are as follows.

1. *Prepare the legal sources.* The Civil Code, the related laws, and the
Supreme Court decisions are collected from LawPhil. Each article is stored as
one searchable unit, each decision is divided into shorter passages, and each
article is linked to the decisions that cite it. The texts are then indexed
for searching.

2. *Generate and check the questions.* Questions are generated in English and
in Filipino, each with an answer key. Every question is checked
automatically, the researchers rate each one for naturalness, and the legal
experts verify the answer key of the test portion.

3. *Divide the question set.* The questions are divided into a training
portion for the router, a development portion for tuning, and a test portion
for the final evaluation. The test portion is set aside and is not used until
step 6.

4. *Build and tune the system.* The three retrieval strategies, the router,
and the answer generator are built. Components and settings are chosen on
the development portion, and the learned routers are trained on the training
portion. The legal experts' agreement is checked, and the automated grader is
validated against their grades before it is used.

5. *Freeze the system and the plan.* The final settings of every version, the
expected results, and the tests that decide them are recorded before the test
portion is used. After this point, the system and the analysis plan are not
changed, except to correct errors, which are recorded and reported.

6. *Run the experiment once.* Every version of the system answers every test
question, in English and in Filipino, with each of the three language models.
The path taken, the passages retrieved, the answer, and the time, tokens, and
searches used are recorded for every question.

7. *Evaluate the results.* Retrieval is measured with recall at k and nDCG,
the answers with correctness, faithfulness, relevance, and citation precision
and recall, the router with a confusion matrix, and cost with time, tokens,
model calls, and searches per question. The result of the ideal router is
computed from the results of the fixed strategies.

8. *Test the expected results.* McNemar's test, bootstrap confidence
intervals, and the Holm correction determine whether the differences between
versions are statistically significant, and Δ measures the change in the gap
between English and Filipino questions.

9. *Answer the objectives.* Each result is reported against the specific
objective it serves: routing accuracy against the first, the comparisons
between versions against the second, cost against the third, and the
English–Filipino gap against the fourth.

## A1. Software Development Methodology (replaces the current section)

**Software Development Methodology**

The proof-of-concept shall be developed using Kanban, an agile method for
managing software and other knowledge work (Anderson, 2010). Like other agile
methods, it delivers working software in small increments and responds to
feedback rather than following a fixed plan (Beck et al., 2001). Unlike
Scrum, it does not divide work into iterations of fixed length. All work is
shown on a shared board with a column for each stage, and each task moves
across the board as it progresses. Only a limited number of tasks may be in
progress at one time, so that tasks are finished before new ones are begun.
The rules for moving a task from one column to the next are written down,
and the team meets regularly to review the board and improve its way of
working.

The method suits the study for three reasons. First, machine learning
projects seldom progress in a straight line, since evaluation results often
send developers back to earlier stages (Amershi et al., 2019), and the time
an experiment will take is difficult to predict. Kanban does not commit the
team to a fixed amount of work per iteration, so an experiment that runs
longer than expected does not break a plan. Second, much of the work depends
on people and resources outside the team: the legal experts who label and
grade data, the adviser who reviews each milestone, and long model runs on
rented cloud GPUs. A task that waits on any of these stays visible on the
board while the researchers take up other work. Third, Kanban has worked
well for student teams on data science projects. In a controlled experiment
that compared project management methodologies, student teams using Kanban
were the most effective and those using Scrum the least (Saltz et al., 2017),
and a review of Kanban in software development reports shorter delivery
times, better quality, and better communication within teams (Ahmad et al.,
2013).

Agile methods accommodate changes late in development. In an experiment,
however, modifying the system after the test results are known would
invalidate those results. The study therefore separates how the system is
built from how it is evaluated. Kanban governs the building of the system,
while the evaluation follows the fixed protocol described in the Research
Design: the test questions are set aside until the final evaluation, and the
system's settings and the analysis plan are recorded before the test is run
(Nosek et al., 2018). On the board, this protocol is one of the team's
written policies. No task may read the test questions before the final
evaluation, and once the system is frozen, no task may change it except to
correct an error, which is recorded and reported.

Figure 2 shows the Kanban board, its policies, and the milestones of the
study.

**Figure 2**

*Kanban Methodology of the Study*

![](fig-kanban.png){width=100%}

The key steps of the methodology, shown in Figure 2, are as follows.

1. *Build the backlog.* The work needed to meet each specific objective is
broken into small tasks, such as building a scraper, writing a retrieval
strategy, or running a pilot test. These tasks are listed in the Backlog
column.

2. *Prioritize by risk.* At each meeting, the researchers choose which tasks
move to the Ready column. Tasks that test the most uncertain parts of the
design are taken first, often as small pilot tests run before the full
component is built. An example is checking whether Filipino questions
retrieve the correct English provisions.

3. *Pull work within the limit.* Each researcher takes a task from the Ready
column only when they have finished their current one. At most three tasks,
one per researcher, are in progress at any time.

4. *Build and test.* Each component is written together with automated tests
and is tried on small sample data before it is used on the real data.

5. *Review.* Another researcher reviews each finished task. Tasks that
produce data, such as the collected legal sources or the generated
questions, are also checked by eye, and by the legal experts where legal
judgment is needed. A task that fails its review returns to the In Progress
column.

6. *Done.* A task is done when its tests pass, its review is complete, and
its documentation is updated. This is the team's definition of done. The new
part is then joined to the working system.

7. *Meet every two weeks.* At each meeting, the researchers move the next
tasks into the Ready column (step 2), note what slowed the work, and adjust
the board's limits or policies.

8. *Review each milestone.* The work is grouped into four milestones. The
first builds a small working version on a sample of the sources and questions
to confirm that the design is feasible. The second completes the collection
of legal sources and the full question set, including human review. The
third selects the components and settings on the development set and trains
the router. The fourth freezes the system, runs the final evaluation once,
and analyzes the results. Each milestone ends with a review with the adviser,
in which the researchers decide whether to proceed, revise, or simplify the
design.

## New references (APA 7)

Add these to the reference list. Boehm (1988) can be removed if no other
part of the paper cites it; the current manuscript cites it only in this
section.

Ahmad, M. O., Markkula, J., & Oivo, M. (2013). Kanban in software
development: A systematic literature review. In *2013 39th Euromicro
Conference on Software Engineering and Advanced Applications* (pp. 9–16).
IEEE. https://doi.org/10.1109/SEAA.2013.28 *(DOI not yet confirmed: check the IEEE Xplore record, document 6619482, before submitting)*

Anderson, D. J. (2010). *Kanban: Successful evolutionary change for your
technology business*. Blue Hole Press.

Beck, K., Beedle, M., van Bennekum, A., Cockburn, A., Cunningham, W.,
Fowler, M., Grenning, J., Highsmith, J., Hunt, A., Jeffries, R., Kern, J.,
Marick, B., Martin, R. C., Mellor, S., Schwaber, K., Sutherland, J., &
Thomas, D. (2001). *Manifesto for agile software development*.
https://agilemanifesto.org/

Nosek, B. A., Ebersole, C. R., DeHaven, A. C., & Mellor, D. T. (2018). The
preregistration revolution. *Proceedings of the National Academy of
Sciences, 115*(11), 2600–2606. https://doi.org/10.1073/pnas.1708274114

Saltz, J., Shamshurin, I., & Crowston, K. (2017). Comparing data science
project management methodologies via a controlled experiment. In
*Proceedings of the 50th Hawaii International Conference on System Sciences*
(pp. 1013–1022). https://doi.org/10.24251/HICSS.2017.120

# Part B. Flagged changes elsewhere in the paper (not made; need approval)

## B1. Changes that follow from switching to Kanban

| # | Where | What would change | Why |
| --- | --- | --- | --- |
| 1 | References | Add the five references above; remove Boehm (1988) | It is cited only in the old section |
| 2 | Chapter 3 intro (p. 50) | No change needed: it already names "software development methodology" | — |
| 3 | Table of contents | Add a List of Figures if the department format requires one | The paper had no figures before |
| 4 | Project docs (repo) | `docs/Design.md` (*Software development model: Spiral*), `docs/Evidence.md` (the *Development model* row), `docs/Runbook.md`, `docs/Risk-register.md`, and the figure `docs/img/spiral-model.png` still describe Spiral | Repo docs should match the paper; I'll do this in a separate change once the text is approved |

## B2. Accuracy of reporting: things the paper will claim, so the team must actually do them

| # | Claim in A1 | What has to be true | Suggestion |
| --- | --- | --- | --- |
| 5 | "a shared board" with five columns | The team keeps a real board | A GitHub Projects board on the repo, with the runbook steps as cards. The panel may ask to see it |
| 6 | "At most three tasks, one per researcher" | The limit is kept | Set the column limit in GitHub Projects |
| 7 | "Meet every two weeks" | Meetings happen and are noted | A short dated log (date, tasks moved, what slowed the work) |
| 8 | Milestone reviews with the adviser | Each milestone has a dated review | M1 corresponds to the current M0 gate, so its review is next |
| 9 | Pre-recorded plan (Research Design step 5) | The analysis plan is written and dated before the test run | Already planned (runbook step P6.1); no new work |

## B3. Redundancy and realignment in the existing Chapter 3 text

| # | Where | Issue | Suggested change |
| --- | --- | --- | --- |
| 10 | Research Design, 2nd–3rd paragraphs (pp. 50–52) and the new step 6 | The list of versions is now given twice (the four groups in prose and in Figure 1) | Keep the prose, which explains *why* each group exists; the figure gives the list. Optionally shorten the prose by one or two sentences |
| 11 | Research Design (pp. 50–52) | The body text never says the test portion is set aside or that the plan is fixed before the test run. Steps 3 and 5 now say it, and the Software Development Methodology relies on it | Add one sentence to the body, e.g. after "...attributed to the retrieval method of each version": "The test questions are set aside until the final evaluation, and the settings of every version and the analysis plan are fixed before they are used." Then steps 3 and 5 repeat a stated rule instead of introducing one |
| 12 | Data Gathering Techniques → *Experimentation* (pp. 58–59) | Partly repeats step 6 ("Every question shall be run through each version…") | Keep it: it describes the technique, while step 6 places it in sequence. Optional: cut the first two sentences of its second sentence group, which repeat step 6 |
| 13 | Scope and Delimitation (p. 55): "a test portion of 200 question pairs" | The project's spec sets the test size at the M0 gate from the M0 run, as 150–200 seeds (`docs/Build-specs.md`, *Test size (M0.3)*). "200" may not be final | Write "a test portion of up to 200 question pairs, its size set from a power calculation on the pilot run", or confirm 200 before submission |
| 14 | Tense throughout Chapter 3 | Ch. 3 uses "shall", but the first milestone (the v0 corpus and the pilot) is already under way | Fine for a proposal. If this goes to the final defense, switch finished steps to the past tense |
| 15 | Figure and caption format | I used APA 7 (bold "Figure N", italic title above the image) | Check the department's thesis format for figure captions and numbering (for example, "Figure 3.1") |
