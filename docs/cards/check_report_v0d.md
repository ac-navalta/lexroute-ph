# Check report: questions v0d (P2.4)

Written by `lexroute questions check --version v0d --checker own` on 2026-11-12T17:17:52Z. Corpus v0c. 20 of 20 seeds have a status. This version has one writer, so the LLM checks that count are glm-5.2's own (`--checker own`): no other model checked its seeds.

## Status

| Writer | Seeds | PASS | REGENERATE | RELABEL | DROP | Not checked |
| --- | --- | --- | --- | --- | --- | --- |
| glm-5.2 | 20 | 19 | 0 | 0 | 1 | 0 |
| all | 20 | 19 | 0 | 0 | 1 | 0 |

## Pass rate per check (latest try)

| Check | glm-5.2 | all |
| --- | --- | --- |
| banned_terms | 100% (20/20) | 100% (20/20) |
| language | 100% (20/20) | 100% (20/20) |
| band_match | 95% (19/20) | 95% (19/20) |
| near_duplicate | 100% (20/20) | 100% (20/20) |
| answerable | 100% (20/20) | 100% (20/20) |
| necessity | 100% (13/13) | 100% (13/13) |

## Filipino bands: target × measured

| Target | low | mid | high | none |
| --- | --- | --- | --- | --- |
| low | 7 | 0 | 0 | 0 |
| mid | 1 | 6 | 0 | 0 |
| high | 0 | 0 | 6 | 0 |

## L3 seeds by decision segmentation (D3)

| Segmentation | Seeds | PASS |
| --- | --- | --- |
| cues | 6 | 6 |
| fallback | 0 | 0 |

## Near-duplicates (bge-m3 cosine ≥ 0.90)

None.

## Relabelled and dropped

- dropped: still failing on try 3 (band_match)

## Highest overlap with the source (top 10% per language, look at each)

| Seed | EN | FIL | English question | Filipino question |
| --- | --- | --- | --- | --- |
| S0075 | 0.21 | 0.08 | The government filed a complaint to take my farm with trees and growing crops. What happens to my payment since land prices increased after the filing—will it be based on today's value or back then? | Yung government nag-file ng case para kunin yung part ng farm ko na may mango trees at palay. Anong mangyayari sa payment ko kasi nagtaas na yung land prices ngayon — yung price ba ngayon or nung nag-file sila? |
| S0068 | 0.19 | 0.07 | What happens now that I've defaulted on my loan? Can the lender legally collect the 13% yearly interest rate and the penalty fee from my contract? | Na-default na ako sa utang ko. May 13% taunang tubo at multa sa kontrata kapag hindi nakabayad. Ano'ng mangyayari, pwede bang singilin sa akin pareho ang dalawa? |
| S0071 | 0.19 | 0.11 | I stood as guarantor for another merchant's bank loan, and the bank already took his warehouse as payment for the debt. Since the bank was later kicked out of that property, can they still come after me to pay? | Nag-guarantor ako sa bank loan ng kapwa kong merchant at kinuha ng bank yung warehouse niya as payment, pero na-kick out sila kasi iba pala may-ari. Pwede pa rin ba nila akong hingan ng payment? |
| S0064 | 0.12 | 0.12 | I co-own a lot with my sister, and I gave her permission to occupy part of it. Since she has been staying there for more than a year, can I still ask her to leave? | Pwede ko pa bang pawiin si ate sa part ng lot namin na pinayagan ko siyang occupy, kahit more than one year na siyang stay doon? |
