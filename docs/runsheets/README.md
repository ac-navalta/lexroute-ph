# Run sheets

A run sheet tells any team member how to do one real run on their own: what to type, what the
screen should show, and what to check. You don't need Claude Code or any coding to follow one.
Do the one-time setup in [`../Getting-started.md`](../Getting-started.md) first.

**Why we have them.** A run that produces thesis data (a scrape, a data version, an index, a
batch of questions, a model run) has to be repeatable by any of us, and each of us has to
understand what came out. A sheet is written and tested before the real run, so the expected
output is known in advance. If what you see doesn't match the sheet, that's a finding, not your
mistake. Stop and report it.

**How to report.** When you finish (or stop), open a *Run report* on GitHub: **Issues → New
issue → Run report**. Paste what the screen showed and say whether the checks passed.

## The sheets

| Sheet | Step | What it does | Who | Time |
| --- | --- | --- | --- | --- |
| [RS-01](RS-01-bm25-rebuild.md) | P1.6 | Rebuild the v0b keyword index from the Drive archive and confirm its fingerprints match | Every member (good first run) | 15 min |
| [RS-02](RS-02-v0c-reparse.md) | P1.2–P1.7 | Build v0c, the corrected M0 corpus, from v0b's saved pages; keyword index, self-test and card | Cedric (any member can repeat it) | 15 min |
| [RS-03](RS-03-v0c-dense.md) | P1.6 | Build and check the v0c meaning index on Colab | Cedric, or any member with Colab | 15 min |
| [RS-04](RS-04-questions-plan.md) | P2.1 | Plan the 55 M0-scale seeds from v0c (no internet) | Cedric (any member can repeat it) | 20 min |
| [RS-05](RS-05-questions-stage-ab.md) | P2.2–P2.3 | Generate the M0-scale questions with the two writers' APIs (₱210–400). GLM's 28 seeds were done with it; RS-05b continues from there | Cedric | 1–1.5 h |
| [RS-05b](RS-05b-questions-v0b-one-writer.md) | P2.1–P2.3 | Make questions `v0b` with GLM 5.2 as the only writer: keep its 28 seeds, write the other 27 again (after RS-05; before RS-06) | Cedric | 45 min |
| [RS-06](RS-06-questions-check.md) | P2.4 | Run the six checks on `v0b` on Colab, and regenerate what fails | Cedric, or any member with Colab and the Z.ai key | 20–30 min a round |
| [RS-07](RS-07-question-sheet.md) | P2.4a | Set up the question sheet and push the blind rating tabs | Cedric | 30 min |
| [RS-08](RS-08-ratings-and-writer-report.md) | P2.4a | Pull the ratings and write the writer report (gate G2a) | Cedric | 15 min |
| [RS-10](RS-10-questions-v0d-rerun.md) | P2.4a step 3 | The M0 rerun: plan 20 new seeds as questions `v0d` and write them with prompt set v2 (₱25); then RS-06 to RS-08 again for `v0d` | Cedric | 30 min |
| [RS-11](RS-11-smoke-run.md) | P3.9 | The smoke run: C0–C5 on 10 M0 questions with each of the three answering models on Colab, then both score files on the laptop (the Colab half of the M0 code gate) | Cedric, or any member with Colab Pro | 1.5–2.5 h (three sessions) |
| [RS-12](RS-12-m0-run.md) | P3.9 (gate G3), M0.1 | Check the answer v2 prompt on 10 questions per model, then the M0 run: C1–C5 × three models on every `v0b` and `v0d` question, and a C2 rerun per model, on Colab | Cedric, or any member with Colab Pro | Part 1 done (2026-11-14); parts 2 and 3 moved to RS-12b |
| [RS-12b](RS-12b-m0-run.md) | M0.1 | The M0 run, in one sheet: a 2-question G4 check, then C0–C5 × three models on every `v0b` and `v0d` question and a C2 rerun per model, all on a G4 at `m0-m0.1d` | Cedric, or any member with Colab Pro | about 10 h (three sessions) |
| [RS-13](RS-13-live-demo.md) | Demo (no step) | Rehearse and run the live demo on Colab: type questions, see each stage; writes nothing | Anyone with Colab Pro; the presenter rehearses it | 45 min first time; 20–30 min setup on the day |
| [RS-14](RS-14-live-demo-page.md) | Demo (no step) | The live demo as a web page on Colab: the route trace and the checked answer for any question typed or clicked; writes nothing (RS-13 stays as the text backup) | Anyone with Colab Pro; the presenter rehearses it | 40 min first time; 20–30 min setup on the day |
| [RS-15](RS-15-m0-scores.md) | M0.2 steps 1 and 4 | Score the M0 run's retrieval, citations and cost on the laptop, and write the retrieval, cost and rule-router readings the within-one-load repeat check and the MS4 loop check (`report m0`) | Any member | 30–40 min |
| [RS-16](RS-16-judge-dry-run.md) | M0.2 step 2 | The judge dry run, people's half: draw 40 blind answers, two members grade them (RG-06), read back their κ and settle | The pipeline lead; two graders | 10 min to draw; about 2 h per grader; 30 min to settle |
| [RS-18](RS-18-aws-setup.md) | M0.2 (before RS-17) | Set up the AWS account once: secure sign-in, region, budget alert, GPU quota request, key pair, a firewall rule for your laptop only, the terms check, an optional test login | The pipeline lead (account owner), one member for the terms check | About 1 h, then a wait for the quota |
| [RS-19](RS-19-demo-samples.md) | Demo (after RS-15 and RS-17) | Draw the demo's built-in samples once from the scored M0 answers, then rehearse them on the demo page: every score per sample, *Run again live*, *No answer key* for a typed question | The pipeline lead (laptop); any member with Colab for the rehearsal | 5 min, then about 20 min on Colab |
| [RS-20](RS-20-demo-aws.md) | Demo (2026-12-03) | The live demo on the AWS machine RS-17 set up: copy the corpus and indexes on, rehearse with the stub and with Gemma (C1 and C5), stop the machine overnight, start it the next day and open the page through an SSH tunnel; Colab as the backup | The pipeline lead | 45 min today; start at 12:00 for a 1:00 demo |
| [RS-21](RS-21-defense-day-demo.md) | Demo (pre-defense, 2027-01-04) | The defense-day demo: draw the samples and rehearse on Colab, then an on-demand AWS machine started the day before and left running; cut-off times for switching to Colab, the laptop's stored samples or the recording; the shutdown | The pipeline lead; a second member runs the backup | About 3 h over the days before; on the day, start 3 h early |
| [RS-17](RS-17-judge-cloud.md) | M0.2 steps 2–3 | The judge (Muse Glimmer 30B) on an AWS GPU: a 64-answer timing sample and a stop rule written in advance, then every M0 answer graded; ends by shutting the machine down | The pipeline lead (AWS account) | About 30 min, then at most 4 h by the stop rule |

Numbers are never reused. When a procedure changes, it gets a new sheet and the old one says
which sheet replaced it. A sheet that continues another one in the same place in the order
takes its number plus a letter (RS-05b continues RS-05), so the list reads in the order the
runs happen. (RS-09 was written on 2026-11-07 and removed unused, so there is none.)

## Format of a sheet

Every sheet has these parts, in this order:

1. **Header:** step ID, what it produces, who runs it, time, the git tag or commit it was written
   for, and what you need before starting.
2. **What this run does:** two or three plain sentences, and where it sits in the pipeline.
3. **Steps:** numbered. Each step has the exact command, then **Expect:** (what the screen should
   show) and, where useful, **Predict first:** (a question to answer before running it).
4. **Checks:** things to confirm by eye, each with what counts as right.
5. **If something doesn't match:** what to stop and report.
6. **Report:** what to put in the Run report.
7. **Answers:** the answers to the predict questions, folded away.
