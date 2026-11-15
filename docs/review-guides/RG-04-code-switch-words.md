# RG-04: Check the code-switch counter by hand

| | |
| --- | --- |
| **Step** | After gate G2a, before full-scale P2.1 (Runbook P2.4a, *the code-switch hand check*) |
| **Reviewed** | `data/cs_words_v0b.csv` and `data/cs_words_v0d.csv`: the accepted Filipino questions of both M0 versions (39 + 19 = 58), one word per row, with the counter's tag |
| **Who** | Two members, each alone, each on their own copy |
| **Time** | About 2 hours each (58 questions of 25–40 words: roughly 1,700 words at 4–5 seconds a word) |
| **You need** | The file from Drive, and Excel, Google Sheets or VS Code. No coding to tag; one command to score |

## Why this check matters

One piece of code decides how much English a Filipino question has. That number sets the
question's band (low, mid, high), is one of the router's features, and is what hypothesis H5
is about. Until now it was tested only on a handful of chosen words (*i-evict*, *nang*,
*security*). If it mislabels words often, the bands are wrong and nobody would see it. This
check measures how often it agrees with a person. The thesis reports the result as the
counter's accuracy.

## Make the file (once, by Cedric or any member with the data)

```powershell
uv run lexroute questions words --version v0b --n 50
```

```powershell
uv run lexroute questions words --version v0d --n 50
```

**Expect** one line each, then two lines saying how to score:

```
wrote data\cs_words_v0b.csv: <about 1,100> words of 39 Filipino questions (seed 2026)
wrote data\cs_words_v0d.csv: <about 600> words of 19 Filipino questions (seed 2026)
```

Each version has fewer than 50 accepted seeds, so every accepted Filipino question is
taken (39 and 19). At full scale the same command draws 50 at random with the project seed.

Give each tagger their own copy of both files: `cs_words_v0b_CN.csv`, `cs_words_v0d_CN.csv`,
and the same with the second tagger's initials.

## What you look at

| Column | What it is | You |
| --- | --- | --- |
| `seed_id`, `position` | Which question, and the word's place in it | Read only |
| `word` | One word of the Filipino question | Read only |
| `counter`, `rule` | The counter's tag and the rule that gave it | **Hide these two columns before you start**, and unhide them only after scoring |
| `hand` | Empty | Fill in |

To read a word in its sentence, read down the rows of one `seed_id` in order.

## The check: tag each word

Write one of these in `hand`:

- **`EN`**: an English word, as a Filipino speaker would say it is English: *deposit*,
  *landlord*, *payment*, *as*, *out*. An English word with a Tagalog affix is English:
  *i-deduct*, *nag-file*, *na-kick*, *magfile*.
- **`TL`**: a Tagalog (Filipino) word, including particles and linkers (*ba*, *na*, *ng*,
  *po*), and words borrowed long ago and spelled the Filipino way: *kontrata*, *bangko*,
  *multa*, *pwede*.
- **Leave it empty** for a number, a name (*Meralco*, *Maria*), or a word you truly cannot
  place. Empty rows are not counted.

Rules of thumb:

- Judge the word, not the sentence: *bank* in a Tagalog sentence is still `EN`.
- Spelling decides borrowed words: *kontrata* is `TL`, *contract* is `EN`.
- *Okay* and *ok* are `EN`.
- Don't look at the counter's tag, and don't discuss words with the other tagger until
  both have finished.

## Score it

```powershell
uv run lexroute questions words --version v0d --score data\cs_words_v0d_CN.csv
```

**Expect** three lines, then every word and band where you and the counter differ:

```
words tagged by hand: <n> in 19 questions
counter agrees with the hand tag on <k> of <n> words (<share>%; 95% interval <a>% to <b>%); kappa <κ>
same band from the hand tags as from the counter: <m> of 19 questions
  band differs: S0064 (hand mid, counter high)
  word differs: S0071 #7 'as': hand TL, counter EN (English)
```

## Known issues (don't report these as new)

From CONVENTIONS, *Code-switch counting*:

- A Tagalog word that is also an English word and is not on the homograph list counts as
  English.
- Nativised spellings (*kontrata*, *aplay*) count as Tagalog.
- *Okay* and *ok* count as English.
- The counter reads the period inside *G.R.* as a sentence end.

If most of your differences are one of these, say which.

## Record

**Issues → New issue → Review report**, with:

- your file name and the three score lines, copied whole;
- the "word differs" lines, grouped by what kind of word they are;
- whether any band differs, and for which questions.

Claude then compares the two taggers' files with each other (the same command on a file
whose `counter` column holds the other tagger's tags) and writes both numbers into the M0
report: how far two people agree, and how far the counter agrees with each.
