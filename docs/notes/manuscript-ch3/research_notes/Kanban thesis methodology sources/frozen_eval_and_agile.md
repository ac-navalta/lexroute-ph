# Frozen evaluation protocol and agile/Kanban: citable sources

Verification method (2026-11-24): every DOI below was resolved against the Crossref API (api.crossref.org/works/{doi}) and its metadata (authors, title, venue, volume, issue, pages) was compared against the record. Discovery used Consensus search. Content claims were checked against the abstract or full text where noted. "VERIFIED" = metadata matched Crossref; content claims flagged where only the abstract was read.

## Q1. Recent (2021-2026) peer-reviewed sources supporting a held-out test set / preregistration / fixing the analysis plan before results in ML or NLP

### Takeaway
Strong, verified recent support exists: Kapoor & Narayanan (2023) show that failing to separate test data from all development steps (leakage) produced reproducibility failures across 17 fields and 329 papers; van Miltenburg et al. (2021) argue NLP should preregister; REFORMS (2024) gives a consensus checklist for ML-based science; Magesh et al. (2025) is a directly analogous legal-AI evaluation that preregistered its 202-query set before running it. Nosek et al. (2018) is the foundational source for "define the analysis plan before observing outcomes."

### Cited Findings

**Kapoor & Narayanan (2023) - VERIFIED**
- APA 7: Kapoor, S., & Narayanan, A. (2023). Leakage and the reproducibility crisis in machine-learning-based science. *Patterns, 4*(9), Article 100804. https://doi.org/10.1016/j.patter.2023.100804 — [Crossref](https://api.crossref.org/works/10.1016/j.patter.2023.100804)
- Finding: data leakage is "a widespread problem" that has "led to severe reproducibility failures"; the authors found 17 fields with errors "collectively affecting 329 papers" and give an 8-type leakage taxonomy — [arXiv abstract](https://arxiv.org/abs/2207.07048)
- Finding (full text, arXiv version): "If the training dataset is not separated from the test dataset during all pre-processing, modeling and evaluation steps, the model has access to information in the test set before its performance is evaluated"; taxonomy items include [L1.1] No test set, [L1.2] Pre-processing on training and test set, [L1.3] Feature selection on training and test set — [arXiv PDF](https://arxiv.org/pdf/2207.07048). Note: quoted from the arXiv preprint; the Patterns publisher page returned 403, so check wording against the published version before quoting verbatim.
- Finding: proposes "model info sheets" for reporting ML-based science to detect and prevent leakage — [arXiv PDF](https://arxiv.org/pdf/2207.07048)

**van Miltenburg, van der Lee & Krahmer (2021) - VERIFIED**
- APA 7: van Miltenburg, E., van der Lee, C., & Krahmer, E. (2021). Preregistering NLP research. In *Proceedings of the 2021 Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies* (pp. 613–623). Association for Computational Linguistics. https://doi.org/10.18653/v1/2021.naacl-main.51 — [Crossref](https://api.crossref.org/works/10.18653/v1/2021.naacl-main.51)
- Finding: defines preregistration as "specifying what you are going to do, and what you expect to find in your study, before carrying out the study," notes it is rarely discussed in NLP, proposes preregistration questions for NLP study types, and argues for registered reports — [Consensus record / abstract](https://consensus.app/papers/details/w:f007edab-1bc2-44f3-b241-be2094536121/?utm_source=claude_desktop)

**Søgaard, Hershcovich & de Lhoneux (2023) - VERIFIED (counterpoint, useful for balance)**
- APA 7: Søgaard, A., Hershcovich, D., & de Lhoneux, M. (2023). A two-sided discussion of preregistration of NLP research. In *Proceedings of the 17th Conference of the European Chapter of the Association for Computational Linguistics* (pp. 83–93). Association for Computational Linguistics. https://doi.org/10.18653/v1/2023.eacl-main.6 — [Crossref](https://api.crossref.org/works/10.18653/v1/2023.eacl-main.6)
- Finding: weighs pros and cons; among the cons, preregistration "must allow for reclassification of research as exploratory" and may bias NLP toward confirmatory research — [Consensus record / abstract](https://consensus.app/papers/details/w:c6e6d67e-e425-4ca1-a65b-5f109b05e06f/?utm_source=claude_desktop). Supports the thesis allowing *recorded* deviations (error corrections) and labelling any post-freeze analysis as exploratory.

**Kapoor et al. (2024), REFORMS - VERIFIED**
- APA 7: Kapoor, S., Cantrell, E. M., Peng, K., Pham, T. H., Bail, C. A., Gundersen, O. E., Hofman, J. M., Hullman, J., Lones, M. A., Malik, M. M., Nanayakkara, P., Poldrack, R. A., Raji, I. D., Roberts, M., Salganik, M. J., Serra-Garcia, M., Stewart, B. M., Vandewiele, G., & Narayanan, A. (2024). REFORMS: Consensus-based recommendations for machine-learning-based science. *Science Advances, 10*(18), Article eadk3452. https://doi.org/10.1126/sciadv.adk3452 — [Crossref](https://api.crossref.org/works/10.1126/sciadv.adk3452)
- Finding: a 32-question checklist with guidelines, developed by consensus of 19 researchers, for designing, conducting and reporting ML-based science with transparency and reproducibility — [Consensus record / abstract](https://consensus.app/papers/details/w:5c830434-87e0-45a5-a446-22eb622cb04b/?utm_source=claude_desktop)
- CAUTION: Crossref returned only the first 8 surnames in my query output (Kapoor, Cantrell, Peng, Pham, Bail, Gundersen, Hofman, Hullman). Authors 9–19 listed above are from memory and are UNVERIFIED; check the full author list on the Science Advances page before using the reference.

**Pineau et al. (2021) - VERIFIED (JMLR, no DOI)**
- APA 7: Pineau, J., Vincent-Lamarre, P., Sinha, K., Larivière, V., Beygelzimer, A., d'Alché-Buc, F., Fox, E., & Larochelle, H. (2021). Improving reproducibility in machine learning research (A report from the NeurIPS 2019 Reproducibility Program). *Journal of Machine Learning Research, 22*(164), 1–20. https://jmlr.org/papers/v22/20-303.html — [JMLR page](https://jmlr.org/papers/v22/20-303.html)
- Finding: NeurIPS 2019 introduced a reproducibility program with three parts (a code submission policy, a community reproducibility challenge, and an ML Reproducibility Checklist in submission) to "improve the standards across the community" — [JMLR page](https://jmlr.org/papers/v22/20-303.html). Supports recording settings so results can be checked. It does not, from the abstract alone, address test-set sealing specifically (see Gaps).

**Magesh et al. (2025) - VERIFIED (directly analogous legal-AI evaluation)**
- APA 7: Magesh, V., Surani, F., Dahl, M., Suzgun, M., Manning, C. D., & Ho, D. E. (2025). Hallucination-free? Assessing the reliability of leading AI legal research tools. *Journal of Empirical Legal Studies, 22*(2), 216–242. https://doi.org/10.1111/jels.12413 — [Crossref](https://api.crossref.org/works/10.1111/jels.12413)
- Finding: describes itself as "the first preregistered empirical evaluation of AI-driven legal research tools," with "a comprehensive, preregistered dataset" — [arXiv abstract](https://arxiv.org/abs/2405.20362)
- Finding: the authors preregistered "our study and associated queries with the Open Science Foundation"; "The dataset was preregistered on March 22, 2024"; and "We did not run any preregistered query against any tool prior to registration, with one exception, changes-in-law-73" (footnote 16). The dataset has 202 queries (Table 2: 80 + 70 + 22 + 30) — [arXiv HTML full text](https://arxiv.org/html/2405.20362). Note: from the arXiv version; section and footnote numbers may differ in the JELS version.

**Nosek, Ebersole, DeHaven & Mellor (2018) - VERIFIED, FOUNDATIONAL (pre-2021)**
- APA 7: Nosek, B. A., Ebersole, C. R., DeHaven, A. C., & Mellor, D. T. (2018). The preregistration revolution. *Proceedings of the National Academy of Sciences, 115*(11), 2600–2606. https://doi.org/10.1073/pnas.1708274114 — [Crossref](https://api.crossref.org/works/10.1073/pnas.1708274114)
- Finding: "Mistaking generation of postdictions with testing of predictions reduces the credibility of research findings"; the solution is "to define the research questions and analysis plan before observing the research outcomes—a process called preregistration" — [Consensus record / abstract](https://consensus.app/papers/details/w:faed4623-409b-49d0-80b2-58b9304ea809/?utm_source=claude_desktop)

**Optional extra (UNVERIFIED as peer-reviewed)**
- Vaccaro (2026), "Preregistration for experiments with AI agents," SSRN: lists researcher degrees of freedom in LLM experiments (model selection, prompt wording, settings, outcome-contingent redesign) and proposes a preregistration template — [Consensus record](https://consensus.app/papers/details/w:5e6d82d9-0f6f-41d2-9b11-094f5c4273d5/?utm_source=claude_desktop). SSRN working paper, not peer-reviewed; no DOI checked.
- Thomas et al. (2026), "Mitigating LLM-based p-hacking by preregistering for the next LLM," arXiv: says LLM research is easy to p-hack by tuning prompts or decoding parameters until a desired result is reached — [Consensus record](https://consensus.app/papers/details/w:99544973-03f1-44d0-80c7-89f8610de9c5/?utm_source=claude_desktop). Preprint; not verified.

### Inferences
- The thesis rule (test questions sealed until final evaluation; settings and analysis plan recorded before the run; only recorded error corrections afterwards) maps directly onto: Kapoor & Narayanan's leakage types L1.1–L1.3 (no tuning, pre-processing or feature/setting selection on the test set); Nosek et al.'s definition of preregistration; and Magesh et al.'s practice of preregistering the query set and not running it on any tool before registration.
- Magesh et al. is the strongest analogue for a legal-RAG thesis: same domain (legal AI research tools, which are RAG systems), same practice (frozen, preregistered query set), and it even records its one deviation (changes-in-law-73). That supports the thesis's "recorded corrections" clause.
- Søgaard et al. (2023) gives a balanced line: preregistration must let deviations be relabelled as exploratory, which fits "only recorded error corrections are allowed."

### Gaps
- Albertoni et al. (2023) on reproducibility in ML: not searched or verified within the call budget. UNVERIFIED; do not cite until checked.
- "Bertinetto et al." preregistration in ML: no such source found or checked. Possibly confused with the NeurIPS 2020/2021 "Pre-registration Workshop" (Bertinetto, Henriques, Albanie et al.), which I did not verify. UNVERIFIED.
- Pineau et al. (2021): only the abstract was read. I did not confirm whether the checklist text explicitly names the held-out test set. Cite it for reproducibility and recorded settings, not for test sealing.
- REFORMS authors 9–19 still need checking against the publisher page.

## Q2. Foundational: Nosek et al. (2018)

### Takeaway
Verified exactly as given: PNAS 115(11), 2600–2606, doi 10.1073/pnas.1708274114, authors Nosek, Ebersole, DeHaven and Mellor. Mark it as foundational (2018).

### Cited Findings
- Crossref metadata: "The preregistration revolution," Brian A. Nosek, Charles R. Ebersole, Alexander C. DeHaven, David T. Mellor; *Proceedings of the National Academy of Sciences* 115(11), 2600–2606; issued 2018-03-12 (online) — [Crossref](https://api.crossref.org/works/10.1073/pnas.1708274114)
- Abstract: preregistration "distinguishes analyses and outcomes that result from predictions from those that result from postdictions," and practical strategies exist when the ideal is not fully met, e.g. when the data already exist — [Consensus record](https://consensus.app/papers/details/w:faed4623-409b-49d0-80b2-58b9304ea809/?utm_source=claude_desktop)

### Inferences
- The "preexisting data" point supports the thesis: the question set is generated before evaluation, so the safeguard is sealing it and recording the plan before anyone looks at test results.

### Gaps
- None.

## Q3. Agile Manifesto: correct APA 7 citation and relevant values/principles

### Takeaway
Cite all 17 signatories in the order shown on agilemanifesto.org, year 2001, with the site URL. The values "Working software over comprehensive documentation" and "Responding to change over following a plan," plus principles 2, 3, 7 and 12, support Kanban's continuous, change-tolerant delivery.

### Cited Findings
- Signatories in site order: Kent Beck, Mike Beedle, Arie van Bennekum, Alistair Cockburn, Ward Cunningham, Martin Fowler, James Grenning, Jim Highsmith, Andrew Hunt, Ron Jeffries, Jon Kern, Brian Marick, Robert C. Martin, Steve Mellor, Ken Schwaber, Jeff Sutherland, Dave Thomas; "© 2001, the above authors" — [agilemanifesto.org](https://agilemanifesto.org/)
- APA 7 reference (APA 7 lists up to 20 authors in full, so all 17 are listed): Beck, K., Beedle, M., van Bennekum, A., Cockburn, A., Cunningham, W., Fowler, M., Grenning, J., Highsmith, J., Hunt, A., Jeffries, R., Kern, J., Marick, B., Martin, R. C., Mellor, S., Schwaber, K., Sutherland, J., & Thomas, D. (2001). *Manifesto for agile software development*. https://agilemanifesto.org/ — [agilemanifesto.org](https://agilemanifesto.org/)
  - In-text: (Beck et al., 2001).
  - For the principles page, either cite the same reference or add: Beck, K., et al. [same 17 authors] (2001). *Principles behind the Agile Manifesto*. https://agilemanifesto.org/principles.html
  - Formatting choice (mine, not from the site): APA 7 drops "Retrieved from" and needs no retrieval date for a stable page. Alphabetising "van Bennekum" under V is an APA rule for the reference-list position, but inside the author list keep the site's order.
- The four values: "Individuals and interactions over processes and tools"; "Working software over comprehensive documentation"; "Customer collaboration over contract negotiation"; "Responding to change over following a plan" — [agilemanifesto.org](https://agilemanifesto.org/)
- Principles relevant to Kanban (verbatim) — [Principles page](https://agilemanifesto.org/principles.html):
  - P1: "Our highest priority is to satisfy the customer through early and continuous delivery of valuable software."
  - P2: "Welcome changing requirements, even late in development. Agile processes harness change for the customer's competitive advantage."
  - P3: "Deliver working software frequently, from a couple of weeks to a couple of months, with a preference to the shorter timescale."
  - P7: "Working software is the primary measure of progress."
  - P8: "Agile processes promote sustainable development. The sponsors, developers, and users should be able to maintain a constant pace indefinitely."
  - P10: "Simplicity--the art of maximizing the amount of work not done--is essential."
  - P11: "The best architectures, requirements, and designs emerge from self-organizing teams."
  - P12: "At regular intervals, the team reflects on how to become more effective, then tunes and adjusts its behavior accordingly."

### Inferences
- For a Kanban thesis: P1 and P3 (continuous, frequent delivery) match Kanban's continuous flow without fixed sprints; P2 and the value "Responding to change" justify changing the build plan; P8 matches WIP limits and a steady pace; P11 and P12 are the two principles Saltz & Heckman (2020) found students internalise under Kanban (see Q4).
- The methodology's split (agile for building, a fixed protocol for evaluation) can be framed as: "Responding to change over following a plan" applies to the system; it does not apply to the sealed test set, where changing the plan after seeing results would be postdiction (Nosek et al., 2018).

### Gaps
- The Manifesto does not mention Kanban; Kanban as a method comes from other sources (e.g., D. J. Anderson's 2010 book), which I did not verify here.

## Q4. Recent (2021+) peer-reviewed sources on agile/Kanban in research software or student projects

### Takeaway
2021+ evidence is thin but exists. Baxter et al. (2022) is a peer-reviewed case study of Agile Scrum in scientific software. Didkivska & Vakaliuk (2026) study Kanban in student IT projects, and Villanueva et al. (2025), a Philippine-authored review, covers Kanban workflow efficiency. The strongest Kanban-in-student-projects evidence is older: Saltz & Heckman (2018, 2020) and Ahmad et al. (2018). Mark those as foundational.

### Cited Findings

**Baxter et al. (2022) - VERIFIED (2021+, research software, Scrum not Kanban)**
- APA 7: Baxter, A. L., BenZvi, S. Y., Bonivento, W., Brazier, A., Clark, M., Coleiro, A., Collom, D., Colomer-Molla, M., Cousins, B., Delgado Orellana, A., Dornic, D., Ekimtcov, V., ElSayed, S., Gallo Rosso, A., Godwin, P., Griswold, S., Habig, A., Hill, R., Horiuchi, S., . . . Xu, Y. (2022). Collaborative experience between scientific software projects using Agile Scrum development. *Software: Practice and Experience, 52*(10), 2077–2096. https://doi.org/10.1002/spe.3120 — [Crossref](https://api.crossref.org/works/10.1002/spe.3120). APA 7 rule for 21+ authors: first 19, an ellipsis, then the final author. Crossref lists the last real author as "Yiyang Xu"; check the order on the publisher page.
- Finding: in a SuperNova Early Warning System / SCiMMA case study, a parallel Agile Scrum framework "promoted communication, ensured that the scientists had an active role in development," and the study "suggests that... Agile Scrum methods can address emergent concerns" in scientific computing — [Consensus record / abstract](https://consensus.app/papers/details/w:30e5fb1d-3620-47d8-aa9a-0fc9b39f2586/?utm_source=claude_desktop)

**Didkivska & Vakaliuk (2026) - VERIFIED (2021+, Kanban, students)**
- APA 7: Didkivska, S. O., & Vakaliuk, T. A. (2026). Development of soft skills among IT students through project-based work using the Kanban methodology. *Discover Education, 5*(1), Article 617. https://doi.org/10.1007/s44217-026-01706-4 — [Crossref](https://api.crossref.org/works/10.1007/s44217-026-01706-4)
- Finding: a longitudinal study of 35 Applied Informatics students over eight sessions (six Kanban iterations) building Django apps; the share rating themselves high on problem-solving and debugging rose from 28.6% to 80.0% (self-assessment) — [Consensus record / abstract](https://consensus.app/papers/details/w:9e285832-b8c7-4b02-a41d-30a991068554/?utm_source=claude_desktop)

**Villanueva et al. (2025) - VERIFIED metadata only (2021+, Kanban, Philippine authors)**
- APA 7: Villanueva, J. C. A. E., Villanueva, L. V. M., Chawag, M. S., Pangan, E. J., Bayani, E. F., & Clemente, J. R. D. (2025). A systematic literature review of workflow efficiency in software development through the Kanban framework. In *Proceedings of the 2025 7th World Symposium on Software Engineering* (pp. 55–60). ACM. https://doi.org/10.1145/3779657.3779666 — [Crossref](https://api.crossref.org/works/10.1145/3779657.3779666)
- Content NOT read (title only). Initials built from Crossref given names (e.g., "JC Aushley Ervas"); check the authors' preferred form before use. UNVERIFIED for content.

**Saltz & Heckman (2020) - VERIFIED, FOUNDATIONAL (pre-2021; Kanban, students, maps to the Manifesto)**
- APA 7: Saltz, J., & Heckman, R. (2020). Exploring which agile principles students internalize when using a Kanban process methodology. *Journal of Information Systems Education, 31*(1), 51–60. https://doi.org/10.62273/wegl9935 — [Crossref](https://api.crossref.org/works/10.62273/wegl9935). The DOI was assigned retroactively by JISE; it resolved in Crossref.
- Finding: mapping student comments to the 12 Manifesto principles, students "focused on self-organizing teams and reflection at regular intervals," and these two principles "led to improved team communication and coordination" — [Consensus record / abstract](https://consensus.app/papers/details/w:7e86b82a-83ea-4ac5-96df-abc7848f2c87/?utm_source=claude_desktop)

**Saltz & Heckman (2018) - VERIFIED, FOUNDATIONAL (Kanban beat Scrum for student data science projects)**
- APA 7: Saltz, J. S., & Heckman, R. R. (2018). A scalable methodology to guide student teams executing computing projects. *ACM Transactions on Computing Education, 18*(2), 1–19. https://doi.org/10.1145/3145477 — [Crossref](https://api.crossref.org/works/10.1145/3145477)
- Finding: in a controlled comparison of four methodologies for semester-long student data science projects, "the Agile Kanban approach was found to be much more effective than the Agile Scrum methodology"; students struggled to estimate two-week sprints, and the Kanban board "was found to be an effective way for students to communicate with each other as well as with their instructor" — [Consensus record / abstract](https://consensus.app/papers/details/w:e09a8465-26e6-4f89-bda9-38cfc4cf86ee/?utm_source=claude_desktop)

**Ahmad, Dennehy, Conboy & Oivo (2018) - VERIFIED, FOUNDATIONAL (Kanban mapping study)**
- APA 7: Ahmad, M. O., Dennehy, D., Conboy, K., & Oivo, M. (2018). Kanban in software engineering: A systematic mapping study. *Journal of Systems and Software, 137*, 96–113. https://doi.org/10.1016/j.jss.2017.11.045 — [Crossref](https://api.crossref.org/works/10.1016/j.jss.2017.11.045). Consensus lists it as 2017 (online date); Crossref issue date is March 2018, so use 2018.
- Finding: maps Kanban literature from 2006 to 2016 (382 studies, 23 primary papers plus 23 experience reports); notes the research is "largely descriptive" with "limited rigorous research" — [Consensus record / abstract](https://consensus.app/papers/details/w:c25f9711-1439-4905-9b83-a4e394fae8f4/?utm_source=claude_desktop)

**Heaton & Carver (2015) - VERIFIED, FOUNDATIONAL (scientific software)**
- APA 7: Heaton, D., & Carver, J. C. (2015). Claims about the use of software engineering practices in science: A systematic literature review. *Information and Software Technology, 67*, 207–219. https://doi.org/10.1016/j.infsof.2015.07.011 — [Crossref](https://api.crossref.org/works/10.1016/j.infsof.2015.07.011)
- Finding: across 43 papers, "many scientific software developers have unconsciously adopted an agile-like development methodology," and SE practices "still need to be tailored" to scientific software — [Consensus record / abstract](https://consensus.app/papers/details/w:2735075c-cc43-4db4-9490-a701765a3c53/?utm_source=claude_desktop)

**Sletholt et al. (2011) - FOUNDATIONAL, DOI NOT VERIFIED**
- "A literature review of agile practices and their effects in scientific software development" (SE-CSE workshop, 2011): says scientific research shares agile's emphasis on "responsiveness to change and collaboration"; projects with agile practices perceived their testing as better than average — [Consensus record](https://consensus.app/papers/details/w:3bbc34bd-31be-4449-9065-bbe8aec8dcdb/?utm_source=claude_desktop). DOI and pages UNVERIFIED.

### Inferences
- For "Kanban suits a student research prototype," the best chain is: Saltz & Heckman (2018), where Kanban beat Scrum for student data science projects because sprint estimation was hard; Saltz & Heckman (2020), which ties Kanban to Manifesto principles 11 and 12; Didkivska & Vakaliuk (2026) for recent student Kanban evidence; Baxter et al. (2022) and Heaton & Carver (2015) for agile in scientific and research software.
- Ahmad et al. (2018) supports an honest limitation: evidence on Kanban is largely descriptive.
- Villanueva et al. (2025) may be locally relevant (Philippine authors), but read it before citing.

### Gaps
- I found no 2021+ peer-reviewed study of Kanban specifically in research software engineering or ML/RAG research prototypes. Say so rather than overstate.
- Not checked: RSE-community sources on agile (e.g., US-RSE or deRSE papers, the 2026 RSMM maturity model by Deekshitha et al. in *Information and Software Technology*, found by Consensus but not verified).
- Sletholt et al. (2011) DOI not verified.
