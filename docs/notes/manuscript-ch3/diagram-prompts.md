# Prompts for Claude Design: the two Chapter 3 figures

Paste one prompt per design. Both figures show an overview only: each shape
has a short descriptive title, and the numbered key steps in the text explain
the details. The step numbers on the figures must match the numbered lists in
the chapter.

---

## Figure 1 · Research Design and Methodology of the Study

```
Create a clean, print-ready flow diagram for an undergraduate thesis
(Chapter 3, "Research Design and Methodology of the Study"). It must work in
black-and-white print and on a portrait A4 page at full text width (about
16 cm wide), so all labels must be readable at that size.

Purpose: an overview only. Each shape gets a short descriptive title
(2–6 words). No sentences, formulas or lists inside shapes; the chapter
text explains each step.

Content: nine numbered steps grouped into four labelled phases, flowing
left to right:

  Phase A "Preparation"
    1 Prepare the legal sources
    2 Generate and check the questions
    3 Divide the question set
       (show three small tags under step 3: "Training", "Development",
        "Test")
  Phase B "Development"
    4 Build and tune the system
    5 Freeze the system and the plan
  Phase C "Experiment"
    6 Run the experiment once
  Phase D "Analysis"
    7 Evaluate the results
    8 Test the expected results
    9 Answer the objectives

Connections:
  - Solid arrows 1→2→3→4→5→6→7→8→9.
  - "Training" and "Development" feed step 4.
  - "Test" goes straight to step 6 by a dashed line that bypasses phase B,
    labelled "set aside until the final run".
  - Make step 5 visually distinct (filled or heavier border) and mark it
    as the freeze point.

Style: one accent colour plus greys; plain sans-serif font; numbered
circles on each step; generous white space; no icons, shadows or
gradients; no title text inside the image (the caption goes above the
figure in the document). Export as PNG at 300 dpi and SVG.
```

---

## Figure 2 · Kanban Methodology of the Study

```
Create a clean, print-ready diagram of a Kanban software development
process for an undergraduate thesis (Chapter 3, "Kanban Methodology of the
Study"). It must work in black-and-white print and on a portrait A4 page at
full text width (about 16 cm wide), with every label readable at that size.

Purpose: an overview only. Each shape gets a short descriptive title
(1–5 words). No explanatory sentences; the chapter text explains each step.
The step numbers below must appear as small numbered circles on the
diagram.

Content, top to bottom:

  1. A Kanban board of five columns, left to right:
       Backlog → Ready → In progress → Review → Done
     with two or three blank cards in some columns to suggest work items.
     Show a small "WIP limit" tag on the "In progress" column. Do not put
     a number on it.
     Place numbered circles: (1) "Build the backlog" at Backlog,
     (2) "Prioritize by risk" between Backlog and Ready,
     (3) "Pull work" between Ready and In progress,
     (4) "Build and test" at In progress,
     (5) "Review" at Review, with a small curved arrow back to In progress,
     (6) "Done" at Done.

  2. Under the board, a circular arrow labelled
     (7) "Check in daily, meet every two weeks", with two loops: a small
     inner loop labelled "Daily check-in" and a larger outer loop labelled
     "Planning every two weeks" with two short labels on it:
     "Replenish" and "Reflect and improve".

  3. Two small policy tags beside the loop:
     "Definition of done" and "Freeze policy".

  4. Along the bottom, a timeline of four milestones:
       M1 Feasibility → M2 Full data → M3 Tuning and router →
       M4 Final evaluation
     with a vertical marker labelled "Freeze" between M3 and M4, and a
     numbered circle (8) "Milestone review" after each milestone.

Style: match Figure 1 (same accent colour, greys, sans-serif font,
numbered circles); generous white space; no icons, shadows or gradients;
no title text inside the image. Export as PNG at 300 dpi and SVG.
```
