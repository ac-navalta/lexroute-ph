# RG-02: Spot-check passage labels on 20 decisions

| | |
| --- | --- |
| **Step** | P1.4 (Parse, deduplicate and segment the decisions). At full scale this check is required: "20 random decisions checked by eye" |
| **Reviewed** | The `facts` / `issues` / `ruling` / `other` labels in `data\decisions_v0c.jsonl`, the M0 corpus |
| **Who** | Data lead, or anyone. Two people splitting the 20 works well |
| **Time** | 1.5–2 hours (about 5 minutes per decision) |
| **You need** | The v0c data (run sheet [RS-02](../runsheets/RS-02-v0c-reparse.md), or `data\*_v0c.*` copied from whoever ran it), VS Code, a browser |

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

Your check says whether these rules give the right labels on real pages. v0c already has the
fixes the code reviews found, so anything wrong you find now is new.

## Pick the 20 decisions

Open `data\decisions_meta_v0c.jsonl` in VS Code (one decision per line, 293 lines). Take lines
**1, 16, 31, 46, 61, 76, 91, 106, 121, 136, 151, 166, 181, 196, 211, 226, 241, 256, 271, 286**:
press **Ctrl+G**, type the line number, press Enter. Using a fixed rule instead of choosing
yourself keeps the sample fair.

For each line, note the `cite_id` (e.g. `GR-251903`), the `segmentation` (`cues` or `fallback`)
and the `source_url`.

## For each decision

1. Open the `source_url` in your browser. Skim the page and find its headings, where the Court's
   own ruling starts, and the final "WHEREFORE … SO ORDERED".
2. In VS Code, open `data\decisions_v0c.jsonl`, press **Alt+Z** (word wrap), and search for the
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

## Known issues and what is not a bug

The label bugs found in the code reviews are fixed in v0c: sub-headings inside the Court's
ruling, bare numeral headings, and "Proceedings before the Court". There are no open known
issues. These two are by design:

- A lower court's own "WHEREFORE …" quoted in the facts stays `facts`. Only the Supreme Court's
  own final order counts for check d.
- A `fallback` decision is all `other` except its final order. That's the rule when the page
  has no facts / issues / ruling headings (check f), not an error.

If you find an error, open the same decision in `data\decisions_v0b.jsonl` too, if you have
it. Note whether the error was already there in v0b or is new in v0c.

## Record

Open **Issues → New issue → Review report**, with guide `RG-02`, and paste this table with one
row per decision. Write `ok`, `wrong` or `n/a` in each check column:

| Line | cite_id | segmentation | a | b | c | d | e | f | Notes (what was wrong, which passage) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | | | | | | | | | |
| 16 | | | | | | | | | |
| … | | | | | | | | | |

At the end, add one line: how many of the 20 had at least one `wrong`.
