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
Create a clean, print-ready diagram for an undergraduate thesis figure titled
"Kanban Methodology of the Study" (the title goes in the caption, not in the
image). It must read well in black-and-white print at full text width on a
portrait A4 page (about 16 cm wide), so every label must stay legible at that
size.

PURPOSE
An overview only. Every shape carries a short descriptive title (1–5 words),
with no explanatory sentences; the thesis text explains each part. The eight
step titles below must appear exactly as written, because the text uses them
as paragraph headings. Do not number them; their order on the page shows the
sequence.

LAYOUT (three horizontal bands, top to bottom)

Band 1 — The board (largest band)
  A Kanban board with five columns, left to right:
    Backlog | Ready | In progress | Review | Done
  - Put two or three blank cards in some columns to suggest tasks.
  - A small tag on the "In progress" column: "WIP limit" (no number).
  - A thin arrow runs left to right beneath the columns, showing the flow.
  - Attach the first six step titles to the board:
      "Build the backlog"     → at the Backlog column
      "Prioritize by risk"    → on the arrow from Backlog to Ready
      "Pull work within the limit" → on the arrow from Ready to In progress
      "Build and test"        → at the In progress column
      "Review"                → at the Review column, with a small curved
                                 arrow back to In progress labelled "fails"
      "Done"                  → at the Done column
  - To the left of Backlog, a small box "Specific objectives" with an arrow
    into Backlog.

Band 2 — The rhythm (middle band)
  Step title: "Check in daily and meet every two weeks"
  Show two loops side by side or nested:
    - a small loop labelled "Daily check-in"
    - a larger loop labelled "Planning every two weeks", with two short
      labels on it: "Replenish" and "Reflect and improve"
  A dotted line connects the planning loop up to the Ready column (it is
  where tasks are chosen).
  Beside the loops, two small policy tags: "Definition of done" and
  "Freeze policy".

Band 3 — The milestones (bottom band)
  Step title: "Review each milestone"
  A left-to-right timeline of four boxes:
    M1 Feasibility → M2 Full data → M3 Tuning and router →
    M4 Final evaluation
  - A small diamond labelled "Review" after each milestone box.
  - A bold vertical marker labelled "Freeze" between M3 and M4.
  - Make M4 visually distinct (filled), since the system is frozen there.
  - A faint bracket from the board band down to the timeline, labelled
    "tasks roll up into milestones".

STYLE
- One dark accent colour (e.g., navy) plus greys; one warm secondary colour
  only for the "WIP limit" tag, the "fails" arrow and the "Freeze" marker.
- Plain sans-serif font; step titles in bold, other labels regular.
- Generous white space; no icons, people, shadows, gradients or 3D.
- Match the style of Figure 1 if it already exists.
- Export as PNG at 300 dpi and as SVG.
```
