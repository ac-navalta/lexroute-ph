# RG-02: Spot-check passage labels on 20 decisions

| | |
| --- | --- |
| **Step** | P1.4 (Parse, deduplicate and segment the decisions). At full scale this check is required: "20 random decisions checked by eye" |
| **Reviewed** | The `facts` / `issues` / `ruling` / `other` labels in `data\decisions_v0b.jsonl` |
| **Who** | Data lead, or anyone. Two people splitting the 20 works well |
| **Time** | 1.5–2 hours (about 5 minutes per decision) |
| **You need** | The v0b data unpacked (run sheet [RS-01](../runsheets/RS-01-bm25-rebuild.md), steps 1–4), VS Code, a browser |

## Why this check matters

Each Supreme Court decision is cut into passages of about 250 words, and each passage gets a
label from the headings on the page: `facts`, `issues`, `ruling` or `other`. A wrong label can
hide the Court's actual ruling, the part a legal answer most needs. The rules are in
`Build-specs.md` under *Decision segmentation*. In short:

- Headings like "Antecedents" or "The Facts" start **facts**; "Issues" starts **issues**;
  "Ruling of the Court" starts **ruling**. A label holds until the next such heading.
- A decision with none of these headings is a **fallback**: everything is `other`, except the
  Court's final order ("WHEREFORE …"), which is `ruling`.
- A passage never cuts a paragraph in half.

Your check says whether these rules give the right labels on real pages. It also helps decide
whether to build a corrected version before the M0 run.

## Pick the 20 decisions

Open `data\decisions_meta_v0b.jsonl` in VS Code (one decision per line, 293 lines). Take lines
**1, 16, 31, 46, 61, 76, 91, 106, 121, 136, 151, 166, 181, 196, 211, 226, 241, 256, 271, 286**:
press **Ctrl+G**, type the line number, press Enter. Using a fixed rule instead of choosing
yourself keeps the sample fair.

For each line, note the `cite_id` (e.g. `GR-251903`), the `segmentation` (`cues` or `fallback`)
and the `source_url`.

## For each decision

1. Open the `source_url` in your browser. Skim the page and find its headings, where the Court's
   own ruling starts, and the final "WHEREFORE … SO ORDERED".
2. In VS Code, open `data\decisions_v0b.jsonl`, press **Alt+Z** (word wrap), and search for the
   ID followed by a colon, e.g. `GR-251903:`. The search box shows how many passages it has
   (e.g. *1 of 27*). Press Enter to step through them in order. Each has a `unit_id` like
   `GR-251903:ruling:3` (decision, label, number within that label) and its `text`.
3. Check:

| Check | Right if |
| --- | --- |
| a. Facts | The `facts` passages tell what happened before the case reached the Supreme Court (events, lower-court rulings) |
| b. Issues | The first `issues` passage is the page's statement of the issues |
| c. Ruling start | The first `ruling` passage starts where the Court's own discussion starts |
| d. Final order | The last passage, with the "WHEREFORE …" disposition, is `ruling` |
| e. Whole paragraphs | No passage starts or ends in the middle of a paragraph |
| f. Fallback (only if `fallback`) | The page really has no facts / issues / ruling headings, and only the final order is `ruling` |

## Known issues in v0b (note them, don't report them as new)

These were found in the code reviews and are fixed in the code, but v0b is kept exactly as
built, so you'll see them:

- **Sub-headings inside the ruling switch the label to `other`.** A heading like "I", "II", a
  "G.R. No. …" line, or a quoted rule's title, inside the Court's ruling, makes the rest of the
  ruling `other`, sometimes including the final order. Fixed on 2026-11-05. Mark check c or d as
  *known issue* when this is the cause.
- **A heading that is only a numeral or letter switches the label to `other` anywhere.** "I",
  "II", "A" or "1" as a heading inside the facts or the issues also turns what follows into
  `other`; for example, GR-257827's two numbered issues are `other` in v0b. The code now keeps
  the current label for such headings. Mark check a or b as *known issue* when this is the
  cause.
- **"Proceedings before the Court"** passages are `facts` in v0b; the code now labels them
  `other` (7 passages in 4 decisions).
- **One decision has the wrong ID:** `GR-266039` is really `GR-260233`.

Not a bug: a lower court's own "WHEREFORE …" quoted in the facts stays `facts`. Only the
Supreme Court's own final order counts for check d.

## Record

Open **Issues → New issue → Review report**, with guide `RG-02`, and paste this table with one
row per decision. Write `ok`, `wrong`, `known issue` or `n/a` in each check column:

| Line | cite_id | segmentation | a | b | c | d | e | f | Notes (what was wrong, which passage) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | | | | | | | | | |
| 16 | | | | | | | | | |
| … | | | | | | | | | |

At the end, add one line: how many of the 20 had a label error that is **not** a known issue.
