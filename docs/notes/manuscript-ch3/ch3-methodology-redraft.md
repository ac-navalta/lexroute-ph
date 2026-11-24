---
title: "Chapter 3 redraft (v2): Research Design and Software Development Methodology"
---

# How to use this file

Version 2, 2026-11-24. It includes your decisions: the freeze sentence, a
work-in-progress limit with no number, a test size of 200, the trims, a
Kanban-only defense, no line about the adviser reviewing milestones, recent
sources first, and overview-only figures.

| Part | Where it goes in the manuscript | Action |
| --- | --- | --- |
| A1 | Research Design, 2nd paragraph (p. 50) | Replace the paragraph (one sentence added at its end) |
| A2 | End of the Research Design (after "…together with its confidence interval", p. 52) | Append |
| A3 | Software Development Methodology (pp. 52–54) | Replace the whole section |
| A4 | Data Gathering Techniques → *Experimentation* (p. 58) | Delete one sentence |
| A5 | References | Add, and remove two |

Figures 1 and 2 are made in Claude Design from `diagram-prompts.md`. Put each
image where its placeholder is. They are numbered in order of appearance;
renumber them if Chapters 1–2 gain figures.

Every source was checked on 2026-11-24 against its Crossref or publisher
record; the evidence is in `reports/Kanban thesis methodology sources.md`.
Part B lists the few details still to confirm.

# Part A. Text for the manuscript

## A1. Research Design, 2nd paragraph (replace)

In the experiment, several versions of the system answer the same set of
questions. The versions differ only in how they retrieve legal sources, while
the legal sources, the questions, the instructions given to the language
model, and the language models themselves are held constant. Any difference
in the results can therefore be attributed to the retrieval method of each
version. The test questions are set aside until the final evaluation, and the
settings of every version and the analysis plan are fixed before they are
used.

## A2. Appended to the end of the Research Design

Figure 1 presents an overview of the research design and methodology of the
study.

**Figure 1**

*Research Design and Methodology of the Study*

[Insert the Figure 1 image made from `diagram-prompts.md`.]

The research design proceeds through nine steps, shown in Figure 1, each of
which builds on the one before it.

*Prepare the legal sources.* The study begins with the texts that every
answer must rest on. The Civil Code, the related laws, and the Supreme Court
decisions are collected from LawPhil. Each article is stored as one
searchable unit, each decision is divided into shorter passages, and each
article is linked to the decisions that cite it. The texts are then indexed,
so that the system can search them and the citations in its answers can be
checked against them.

*Generate and check the questions.* With the sources in place, the questions
are generated from them in English and in Filipino, each paired with an
answer key drawn from a known provision. Every question is checked
automatically and rated by the researchers for naturalness, and the legal
experts verify the answer keys of the questions reserved for testing, so
that the final evaluation rests on answers that are legally correct.

*Divide the question set.* The checked questions are then divided into three
portions, each with its own purpose: a training portion for the router, a
development portion for tuning, and a test portion of 200 question pairs for
the final evaluation. The test portion is set aside at this point and is not
used again until the experiment, which keeps it free from any influence of
the development work.

*Build and tune the system.* Using only the training and development
portions, the researchers build the three retrieval strategies, the router,
and the answer generator. The components and settings are chosen on the
development portion, and the learned routers are trained on the training
portion. Before the automated grader is relied upon, the agreement among the
legal experts is checked, and the grader is validated against their grades.

*Freeze the system and the plan.* Once the system is complete, its final
settings for every version, the expected results, and the tests that will
decide them are recorded. From this point on, neither the system nor the
analysis plan is changed, except to correct errors, which are recorded and
reported. The freeze ensures that the results that follow test the design as
planned, rather than a design adjusted to fit them.

*Run the experiment once.* Only after the freeze is the test portion
released. The frozen system answers every test question under every version
and with every language model, and each answer is recorded together with the
path taken, the passages retrieved, and the time, tokens, and searches it
used. These records are the evidence for all the analyses that follow.

*Evaluate the results.* From these records, the retrieval, the answers, the
citations, the routing decisions, and the cost of each version are measured
as described in Treatment of Data. The result of the ideal router is also
computed from the results of the fixed strategies, which sets an upper limit
against which the routers can be judged.

*Test the expected results.* The measured differences are then tested for
statistical significance. Paired statistical tests determine whether the
differences between versions are larger than chance alone would produce,
and Δ measures how the gap between English and Filipino questions changes
under the proposed router.

*Answer the objectives.* Finally, each result is reported against the
specific objective it serves: routing accuracy against the first, the
comparisons between versions against the second, cost against the third, and
the English–Filipino gap against the fourth. In this way, every measurement
in the study leads back to a question it was designed to answer.

## A3. Software Development Methodology (replace the whole section)

**Software Development Methodology**

The proof-of-concept shall be developed using Kanban, an agile method for
managing software and other knowledge work (Anderson, 2010). Kanban follows
the agile values of delivering working software frequently and responding to
change (Beck et al., 2001), and it does so by keeping the flow of work
visible and steady. Its practices are to visualize the work and its flow,
limit the work in progress, manage the flow, make policies explicit,
implement feedback loops, and improve collaboratively (Kanban University,
n.d.). All work is shown on a shared board with a column for each stage, and
each task moves across the board as it progresses. Only a limited number of
tasks may be in progress at one time, so that tasks are finished before new
ones are begun. The rules for moving a task from one column to the next are
written down, and the team reviews the board regularly to improve
its way of working.

Kanban suits the nature of the work in this study. Developing a system with
machine learning components is a science-like activity of repeated
experiments, and the uncertainty of each experiment makes its effort
difficult to estimate (Nahar et al., 2022). Stages such as model training are
revisited many times rather than completed once (Haakman et al., 2021), and
retrieval-augmented generation systems in particular become robust through
continuous calibration during development rather than by design at the outset
(Barnett et al., 2024). Engineers who build products on large language models
likewise describe a time-consuming process of trial and error (Parnin et al.,
2025). Kanban fits this pattern because it plans work as a continuous flow of
small tasks rather than as a fixed amount of work per period. An experiment
that runs longer than expected therefore does not disrupt the plan, and its
results can shape the next tasks at once.

Kanban also suits the way the work is organized. Much of the work depends on
people and resources outside the team, such as the legal experts who label
and grade data and the long model runs on rented cloud GPUs, and teams that
build machine learning systems often depend on others for the data they need
(Nahar et al., 2022). On a Kanban board, a task that waits on any of these
stays visible in its column while the researchers take up other work.
Organizations that implemented Kanban reported better visibility of work,
better collaboration, and shorter lead times (Senapathi & Drury-Grogan,
2021), and a systematic review of 38 empirical studies found that Kanban
stands out clearly in a positive way (Özkan et al., 2022). Kanban has also
served student teams well. On data science projects, student teams using
Kanban were the most effective in a controlled experiment (Saltz et al.,
2017), and the Kanban board proved an effective way for students to
communicate within their teams and with their instructor (Saltz & Heckman,
2018). Finally, Kanban starts from what a team already does and improves it
step by step (Kanban University, n.d.), which suits a small team of three
researchers that cannot afford a heavy process.

Kanban's written policies also protect the validity of the experiment. The
study separates how the system is built from how it is evaluated: Kanban
governs the building of the system, while the evaluation follows the fixed
protocol described in the Research Design. Keeping test data apart from every
step of development guards against results that appear better than they are
(Kapoor & Narayanan, 2023), and fixing the analysis plan before the outcomes
are observed separates what was predicted from what was found afterward
(Nosek et al., 2018). A recent evaluation of legal research tools based on
artificial intelligence followed the same practice by registering its
question set before testing (Magesh et al., 2025). On the board, this
protocol is one of the team's written policies. No task may read the test
questions before the final evaluation, and once the system is frozen, no
task may change it except to correct an error, which is recorded and
reported.

Figure 2 presents an overview of the Kanban methodology of the study.

**Figure 2**

*Kanban Methodology of the Study*

[Insert the Figure 2 image made from `diagram-prompts.md`.]

The methodology proceeds through eight steps, shown in Figure 2, which
together carry each task from an idea to a working part of the system.

*Build the backlog.* The work begins with the specific objectives of the
study. The work needed to meet each objective is broken into small tasks,
such as building a scraper, writing a retrieval strategy, or running a pilot
test, and these tasks are listed in the Backlog column. Keeping each task
small makes its progress easy to see and its completion easy to check.

*Prioritize by risk.* At each planning meeting, the researchers choose which tasks
move to the Ready column. Tasks that test the most uncertain parts of the
design are taken first, often as small pilot tests run before the full
component is built, such as checking whether Filipino questions retrieve the
correct English provisions. In this way, the questions most likely to change
the design are answered while change is still inexpensive.

*Pull work within the limit.* Once tasks are ready, each researcher pulls
the next one only when the number of tasks in progress is below the limit
that the team has set. Because no one starts new work before current work is
finished, tasks move steadily across the board instead of piling up half
done.

*Build and test.* While a task is in progress, each component is written
together with automated tests and is tried on small sample data before it is
used on the real data. Errors are thus found while they are still small and
inexpensive to fix.

*Review.* When the work on a task is finished, another researcher reviews
it. Tasks that produce data, such as the collected legal sources or the
generated questions, are also checked by eye, and by the legal experts where
legal judgment is needed. A task that fails its review returns to the In
Progress column, so that nothing reaches the working system unchecked.

*Done.* A task that passes its review is done when its tests pass and its
documentation is updated, which together form the team's definition of done.
The new part is then joined to the working system, and the researcher who
built it is free to pull the next task.

*Check in daily and meet every two weeks.* To keep the flow of work going,
the researchers hold a short check-in at the board every day, where each
reports what was finished, what comes next, and what is blocked, so that a
stalled task is noticed at once. Every two weeks, they hold a longer planning
meeting, at which they move the next tasks into the Ready column, note what
slowed the work, and adjust the board's limits or policies, so that the way
the team works improves along with the system itself.

*Review each milestone.* Finally, the tasks are grouped into four milestones
that mark the larger stages of the study. The first builds a small working
version on a sample of the sources and questions to confirm that the design
is feasible. The second completes the collection of legal sources and the
full question set, including human review. The third selects the components
and settings on the development set and trains the router, and the fourth
freezes the system, runs the final evaluation once, and analyzes the
results. Each milestone ends with a review in which the researchers decide
whether to proceed, revise, or simplify the design before the next milestone
begins.

## A4. Data Gathering Techniques → *Experimentation* (trim)

Delete this sentence, which now repeats the Research Design and step 6:

> Every question shall be run through each version of the system and with
> each language model.

The paragraph then reads: "Experimentation. In a controlled experiment, one
factor is varied while the others are held constant. In the proposed system,
a question is first analyzed for its language and complexity, …" (the rest
is unchanged).

## A5. References (APA 7)

**Remove:** Amershi et al. (2019) and Boehm (1988). After this redraft,
neither is cited anywhere in Chapters 1–3; I checked the whole manuscript.

**Add** (each in its alphabetical place in the reference list):

Anderson, D. J. (2010). *Kanban: Successful evolutionary change for your
technology business*. Blue Hole Press.

Barnett, S., Kurniawan, S., Thudumu, S., Brannelly, Z., & Abdelrazek, M.
(2024). Seven failure points when engineering a retrieval augmented
generation system. In *Proceedings of the IEEE/ACM 3rd International
Conference on AI Engineering – Software Engineering for AI* (pp. 194–199).
Association for Computing Machinery. https://doi.org/10.1145/3644815.3644945

Beck, K., Beedle, M., van Bennekum, A., Cockburn, A., Cunningham, W.,
Fowler, M., Grenning, J., Highsmith, J., Hunt, A., Jeffries, R., Kern, J.,
Marick, B., Martin, R. C., Mellor, S., Schwaber, K., Sutherland, J., &
Thomas, D. (2001). *Manifesto for agile software development*.
https://agilemanifesto.org/

Haakman, M., Cruz, L., Huijgens, H., & van Deursen, A. (2021). AI lifecycle
models need to be revised: An exploratory study in Fintech. *Empirical
Software Engineering, 26*(5), Article 95.
https://doi.org/10.1007/s10664-021-09993-1

Kanban University. (n.d.). *The official guide to the Kanban method*.
Retrieved November 24, 2026, from https://kanban.university/kanban-guide/

Kapoor, S., & Narayanan, A. (2023). Leakage and the reproducibility crisis in
machine-learning-based science. *Patterns, 4*(9), Article 100804.
https://doi.org/10.1016/j.patter.2023.100804

Magesh, V., Surani, F., Dahl, M., Suzgun, M., Manning, C. D., & Ho, D. E.
(2025). Hallucination-free? Assessing the reliability of leading AI legal
research tools. *Journal of Empirical Legal Studies, 22*(2), 216–242.
https://doi.org/10.1111/jels.12413

Nahar, N., Zhou, S., Lewis, G., & Kästner, C. (2022). Collaboration
challenges in building ML-enabled systems: Communication, documentation,
engineering, and process. In *Proceedings of the 44th International
Conference on Software Engineering* (pp. 413–425). Association for Computing
Machinery. https://doi.org/10.1145/3510003.3510209

Nosek, B. A., Ebersole, C. R., DeHaven, A. C., & Mellor, D. T. (2018). The
preregistration revolution. *Proceedings of the National Academy of
Sciences, 115*(11), 2600–2606. https://doi.org/10.1073/pnas.1708274114

Özkan, N., Bal, S., Gürgen Erdoğan, T., & Gök, M. Ş. (2022). Scrum, Kanban
or a mix of both? A systematic literature review. *Annals of Computer
Science and Information Systems, 30*, 883–893.
https://doi.org/10.15439/2022F143

Parnin, C., Soares, G., Pandita, R., Gulwani, S., Rich, J., & Henley, A. Z.
(2025). Building your own product copilot: Challenges, opportunities, and
needs. In *2025 IEEE International Conference on Software Analysis,
Evolution and Reengineering* (pp. 338–348). IEEE.
https://doi.org/10.1109/SANER64311.2025.00039

Saltz, J., Shamshurin, I., & Crowston, K. (2017). Comparing data science
project management methodologies via a controlled experiment. In
*Proceedings of the 50th Hawaii International Conference on System Sciences*
(pp. 1013–1022). https://doi.org/10.24251/HICSS.2017.120

Saltz, J. S., & Heckman, R. R. (2018). A scalable methodology to guide
student teams executing computing projects. *ACM Transactions on Computing
Education, 18*(2), 1–19. https://doi.org/10.1145/3145477

Senapathi, M., & Drury-Grogan, M. L. (2021). Systems thinking approach to
implementing Kanban: A case study. *Journal of Software: Evolution and
Process, 33*(4), Article e2322. https://doi.org/10.1002/smr.2322

**Age of the sources.** Eight of the fourteen are from 2021–2025, and the
Kanban University guide is the current web page. The five older ones are
foundational:
- Anderson (2010) defines the Kanban method.
- Beck et al. (2001) is the Agile Manifesto.
- Nosek et al. (2018) is the standard reference on preregistration.
- Saltz et al. (2017) and Saltz and Heckman (2018) are the main studies of
  Kanban in student data-science teams; nothing newer covers that setting.

# Part B. Still to confirm before submission

| # | Item | What to do |
| --- | --- | --- |
| 1 | Saltz et al. (2017): end page 1022 | The start page (1013) and DOI are verified; the end page is inferred from the paper's length. Check the PDF |
| 2 | Saltz & Heckman (2018): article number | ACM journals cite an article number (for example "Article 9") in place of pages. Take it from the DOI page and replace "1–19" if needed |
| 3 | Kanban University guide: date | If the page shows a publication date, replace "n.d." with that year and drop "Retrieved … from" |
| 4 | Anderson (2010): publisher | Blue Hole Press is listed by several booksellers, but no library record was found. Check the copyright page if you have the book |
| 5 | Saltz et al. (2017), Senapathi & Drury-Grogan (2021), Saltz & Heckman (2018) | The findings cited come from the abstracts. Skim each paper once so you can answer panel questions about it |
| 6 | Figures | Make them in Claude Design from `diagram-prompts.md`, then check that the step numbers match the lists in A2 and A3 |
| 7 | Department format | The captions follow APA 7 (bold "Figure N", italic title above the image). Check the department's thesis format |
| 8 | Repo docs | `docs/Design.md` (*Software development model: Spiral*), `docs/Evidence.md` (the *Development model* row), `docs/Runbook.md`, `docs/Risk-register.md` and `docs/img/spiral-model.png` still say Spiral. I'll update them in a separate change once you accept this text |
