# RG-03: Rate the M0-scale questions, blind

| | |
| --- | --- |
| **Step** | P2.4a (Writer and band check), step 2: two blind raters per seed |
| **Reviewed** | Your own `rate_<initials>` tab in the question sheet (`rate_CN`, `rate_LC` or `rate_EE`), set up by run sheet [RS-07](../runsheets/RS-07-question-sheet.md) |
| **Who** | Each of the three members, alone |
| **Time** | First round (`v0b`): about an hour, about 37 seeds at 1–2 minutes each. Rerun (`v0c`, 20 seeds): about 13–14 seeds each, 20–30 minutes. Either way, a second, short round (a few seeds) if your ratings are needed to settle a disagreement |
| **You need** | A browser and the sheet link. No code |

**Two rounds.** The first round rated `v0b` (2026-11-11). The writer missed the equivalence bar, so its prompts were revised and 20 new seeds were written (questions `v0c`). The rerun is rated the same way, in a new sheet with its own `rate_` tabs. The rules below are unchanged; the equivalence section now has real examples from the first round.

## Why this check matters

An AI model wrote the questions, and the thesis uses a writer only if its questions read like a real Filipino would ask them. (The plan was two writers, half each. The second could not be paid for in time, so one model, GLM 5.2, wrote all of this batch; decided 2026-11-10. It also ran the automatic checks on its own questions, which makes your rating the only independent check.) Your ratings decide two of the five bars (Design, *How the models are chosen*, MS2):

- **No more than 15% rejected as unnatural**, in English and in Filipino separately.
- **At least 85% of pairs equivalent**: the English and Filipino ask the same thing.

That's why the rating is **blind**. Your tab doesn't show the writer, the level, the target band or any check result, and the seed IDs are numbered in a random order, so nothing tells you what to expect from a question. Please keep it blind:

- Open **only your own `rate_` tab**: not the `questions` tab, not anyone else's tab.
- Don't discuss questions with the others until all three have finished.

## What you look at

Your tab has one row per seed:

| Column | What it is | You |
| --- | --- | --- |
| `seed_id` | The seed's ID, e.g. `S0031` | Read only |
| `en_text` | The English question | Read only |
| `fil_text` | The Filipino question | Read only (don't fix it here) |
| `naturalness_en` | pass / fix / reject (dropdown) | Fill in |
| `naturalness_fil` | pass / fix / reject (dropdown) | Fill in |
| `equivalent` | yes / no (dropdown) | Fill in |
| `minutes` | How long this row took you, e.g. `1.5` | Fill in |
| `notes` | Anything worth saying, especially for fix and reject | Optional |

Rows may be added at the end later. That happens when two raters disagreed and the seed needs your vote to settle it. Rate them the same way.

## The checks

### Naturalness: would a real person ask this, this way?

Rate the English and the Filipino separately. Imagine someone typing it into a legal help chat on their phone.

- **pass:** yes, as it is.
- **fix:** nearly; one small change would make it natural (a word, the word order, a spelling). Say what in `notes`.
- **reject:** no. Nobody would ask it like this: it sounds like a textbook or a translation, it uses legal jargon, or it doesn't make sense.

Examples (made up for this guide, marked FAKE):

| Question | Rating | Why |
| --- | --- | --- |
| "My landlord kept my whole deposit because of a crack that was already there when I moved in. Can he do that?" (FAKE) | pass | Plain, first person, one real worry |
| "Can my landlord keep the deposit for a crack which was existing prior to my occupancy?" (FAKE) | fix | "existing prior to my occupancy" is stiff; "that was already there when I moved in" |
| "Is the lessor entitled to retain the security deposit pursuant to the lease?" (FAKE) | reject | Legal terms (*lessor*, *pursuant*): a lawyer's sentence, not a tenant's |
| "Pwede ba nilang i-deduct sa deposit ko yung repair ng pader kahit luma na talaga yung crack?" (FAKE) | pass | Natural Taglish, the way people chat |
| "Maaari bang panatilihin ng nagpapaupa ang aking deposito dahil sa bitak?" (FAKE) | fix or reject | Correct, but formal and stiff, like a translation. Fix if one change rescues it, reject if the whole sentence would need rewriting |
| "Ang deposito ko po ay kinuha, ano ang aking karapatan sa ilalim ng batas?" (FAKE) | reject | "Sa ilalim ng batas" is legal framing a layperson rarely types |

**Taglish is not an error.** Mixing English words into Tagalog (*i-deduct*, *deposit*, *landlord*) is how many Filipinos write, and some questions are meant to have a lot of it. Judge only whether it sounds like a real person, not how much English it has.

### Equivalence: do the two versions ask the same thing?

- **yes:** the same situation and the same question, even if the wording, details or politeness differ.
- **no:** they ask different things, or one adds or drops a fact that changes the answer.

The Filipino was written separately, not translated, so they won't match word for word. That's expected.

**Ask:** would a lawyer give the same answer to both? Background that doesn't change the answer (*he died last month*, *I was working abroad*) can be in one version and missing from the other: that's still **yes**. Then write `background only:` and what's missing in `notes` (e.g. `background only: FIL has no "died last month"`), so the report can count these pairs.

| English | Filipino | Equivalent? |
| --- | --- | --- |
| "Can my landlord make me leave right away?" (FAKE) | "Pwede ba akong paalisin agad ng may-ari ng bahay?" (FAKE) | yes |
| "Can my landlord make me leave right away?" (FAKE) | "Pwede ba akong paalisin kahit may kontrata pa ako ng isang taon?" (FAKE) | no: the one-year contract is a new fact that changes the answer |

Real pairs from the first round (`v0b`), as settled by the rule:

| English | Filipino | Equivalent? |
| --- | --- | --- |
| S0001: "Can my brother's wife really claim the same share of his estate as each of his two kids?" | "Pwede bang ipilit ng asawa ng brother ko na equal share siya sa bawat anak nila sa estate? Namatay kasi siya last month at yun ang sinasabi niya." | **yes**: only the Filipino says he died last month, but "his estate" already means he died, and the answer is the same |
| S0004: "Can the buyer hold all of us responsible for a trademark ruling that only one of my co-owners went through before we even formed our group?" | "Pwede ba kaming idamay ng mamimili sa kaso ng kasama ko na nangyari noong hindi pa kami magkakasama?" | **no**: the Filipino drops the trademark ruling, which is what the question is about |
| S0034: "The actual owner won a court case and wants my restaurant space back. Can I refuse to leave until I get paid for fixing the water pipe and installing new display counters and lighting?" | "Pwede po bang 'wag muna ko umalis sa eatery ko hanggang mabayaran yung pipe na inayos ko at yung mga counter at lighting na ginastos ko?" | **no**: the Filipino drops the court case and that the owner wants the place back, which decide whether you can stay |

In the first round, both raters marked S0001 *no*; the rule says *yes*. The first-round ratings stay as they were, and the writer's miss holds either way: even if every background-only pair had been *yes*, equivalence would be 77%, under the 85% bar. The `background only:` notes let the rerun's report give equivalence both ways, so the two rounds can still be compared.

### Minutes

Note roughly how long each row took, decimals allowed (`1`, `1.5`, `3`). This sizes the human hours of the full-scale review, so honest numbers matter more than fast ones.

## Known issues (don't report these as new)

- **Out-of-scope questions** (about passports, driver's licences, voter registration, barangay clearance, national ID) are meant to be outside civil law. Rate them like any other question.
- **Similar topics.** Several questions are about deposits, leases, inheritance or neighbours. That comes from the Code books chosen (IV, III and II). Rate each on its own.
- **Spelling variants** (*yung*/*'yung*/*iyong*, *pwede*/*puwede*, with or without *po*) are all natural. Don't mark them fix unless the spelling makes it hard to read.
- **The code's band label isn't shown, on purpose.** How much English a question has is checked by code, not by you.
- **Persona words** (tenant, buyer, neighbour, a relative of someone who died) are lay words chosen per article, so a question may mention one.
- **A question can sound slightly generic** ("Is that allowed?"). That's fine if a real person would ask it.

## Record

Fill in your tab. Then open **Issues → New issue → Review report** on GitHub and write:

- your tab name, and the number of rows you rated;
- your total minutes (the sum of the `minutes` column);
- anything that felt off across many questions: a pattern, not single rows (those go in `notes`).

Cedric then pulls the ratings in with run sheet [RS-08](../runsheets/RS-08-ratings-and-writer-report.md).
