# Check report: questions v0b (P2.4)

Written by `lexroute questions check --version v0b --checker own` on 2026-11-10T17:49:23Z. Corpus v0c. 55 of 55 seeds have a status. This version has one writer, so the LLM checks that count are glm-5.2's own (`--checker own`): no other model checked its seeds.

## Status

| Writer | Seeds | PASS | REGENERATE | RELABEL | DROP | Not checked |
| --- | --- | --- | --- | --- | --- | --- |
| glm-5.2 | 55 | 39 | 0 | 0 | 16 | 0 |
| all | 55 | 39 | 0 | 0 | 16 | 0 |

## Pass rate per check (latest try)

| Check | glm-5.2 | all |
| --- | --- | --- |
| banned_terms | 96% (53/55) | 96% (53/55) |
| language | 96% (53/55) | 96% (53/55) |
| band_match | 87% (48/55) | 87% (48/55) |
| near_duplicate | 100% (55/55) | 100% (55/55) |
| answerable | 96% (48/50) | 96% (48/50) |
| necessity | 76% (25/33) | 76% (25/33) |

## Filipino bands: target × measured

| Target | low | mid | high | none |
| --- | --- | --- | --- | --- |
| low | 19 | 0 | 0 | 0 |
| mid | 2 | 14 | 3 | 0 |
| high | 0 | 2 | 15 | 0 |

## L3 seeds by decision segmentation (D3)

| Segmentation | Seeds | PASS |
| --- | --- | --- |
| cues | 14 | 5 |
| fallback | 2 | 2 |

## Near-duplicates (bge-m3 cosine ≥ 0.90)

None.

## Relabelled and dropped

- dropped: only the decision GR-255214 covered every point (necessity failed)
- dropped: only the decision GR-267084 covered every point (necessity failed)
- dropped: only the decision GR-259051 covered every point (necessity failed)
- dropped: still failing on try 3 (banned_terms)
- dropped: only the decision GR-265567 covered every point (necessity failed)
- dropped: still failing on try 3 (band_match)
- dropped: still failing on try 3 (banned_terms)
- dropped: only the decision GR-272308 covered every point (necessity failed)
- dropped: still failing on try 3 (band_match)
- relabelled L2 -> L1 on CC-546 (necessity failed)
- dropped: still failing on try 3 (band_match)
- dropped: still failing on try 3 (answerable)
- dropped: still failing on try 3 (band_match)
- dropped: still failing on try 3 (band_match, answerable)
- dropped: still failing on try 3 (language, band_match)
- dropped: only the decision GR-269598 covered every point (necessity failed)
- dropped: only the decision GR-272590 covered every point (necessity failed)

## Highest overlap with the source (top 10% per language, look at each)

| Seed | EN | FIL | English question | Filipino question |
| --- | --- | --- | --- | --- |
| S0015 | 0.25 | 0.19 | The interest rate on my business loan is 25% and I think it's way too high. How do I go about asking a court to lower it? | Paano po ba makakapag-file sa court para pababain yung interest sa loan ko? 25% per year kasi yung nasa promissory note ko, sobrang taas at unfair naman. |
| S0051 | 0.25 | 0.14 | My husband passed away and his will left part of his property to religious offerings for his soul, but he didn't say how to spend it. What happens to that portion of the property now? | Sa will ng asawa ko po, may part ng property na for religious offerings for his soul, pero hindi niya sinabi kung paano gagastusin. Ano pong mangyayari sa part na 'yon? |
| S0045 | 0.21 | 0.00 | I want to build a shed but my neighbor's windows stick out from their wall. How do I measure the required gap between my shed and their house - do I start from the wall or from the windows? | Paano po sukatin ang dapat na agwat ng gagawin kong shed sa bahay ng kapitbahay ko? Lumalabas kasi ang bintana nila sa dingding, di ko alam kung mula doon ba o sa mismong dingding dapat simulan. |
| S0001 | 0.20 | 0.04 | Can my brother's wife really claim the same share of his estate as each of his two kids? | Pwede bang ipilit ng asawa ng brother ko na equal share siya sa bawat anak nila sa estate? Namatay kasi siya last month at yun ang sinasabi niya. |
| S0019 | 0.20 | 0.05 | A surveyor said part of my property used to be a dried-up river where I want to build a warehouse. Can I go ahead and build there, or does the government have the right to take it back? | Attorney, may titled lot ako na binili years ago tapos sabi ng surveyor may part daw na dating river na natuyo na. Pwede ko bang patayuan ng warehouse yung part na yun or pwede kunin ng government yun kasi dating ilog? |
| S0026 | 0.20 | 0.03 | My tito died last week and his son once filed a dismissed criminal case against him. What exactly counts as being unworthy to inherit from someone who passed away? | Attorney, namatay tito ko last week. May anak siya na nagfile ng kaso against sa kanya dati pero na-dismiss. Ano ba talaga ang considered na unworthy to inherit sa estate ng namatay? |
| S0055 | 0.20 | 0.06 | My husband passed away last month and left a signed document dividing his property, witnessed by three friends. What steps do I take to get the court to officially recognize it so I can claim my share? | Pano po ba mag-file sa court para ma-recognize yung document na iniwan ng late husband ko na may division ng properties? Ano pong steps na kailangan i-take para ma-approve siya? |
| S0023 | 0.15 | 0.10 | What exactly counts as the interest the judge ordered me to pay for being late on my shop rent? | Ano ba exactly ang ibig sabihin ng interest na pinabayaran ng judge? Wala kasi sa first decision kaya gusto ko malaman kung ano ba talaga ang counted dito under the law. |
| S0054 | 0.14 | 0.07 | Can my tita still leave us land in her will even if it turns out the land was actually her late husband's and was never transferred to her name? | Pwede pa rin ba ipamana ng tita ko yung lupa sa amin through her will kahit hindi naman pala sa kanya yung title at sa late husband niya yun? |
| S0036 | 0.03 | 0.13 | What happens if I sue my ex-tenant for trashing my apartment but can't prove the exact cost since I lost the old receipts? Can I also get extra money and lawyer fees since they did it out of spite? | Anong mangyayari if i-sue ko yung former tenant na siniraan yung apartment ko, kaso walang receipts para ma-prove yung exact loss? Pwede rin ba akong humingi ng extra damages at attorney's fees kung out of spite ginawa niya? |
| S0052 | 0.05 | 0.07 | What happens if I refuse to pay the interest and extra charges my partner is adding on top of what I still owe to our joint fund? | Anong mangyayari kung ayaw ko bayaran yung interest at extra charges na hinihingi ng partner ko, kasi ginamit ko na yung pera sa repairs ng own apartments ko? |

## Out-of-scope questions and their top BM25 hits (a reviewer confirms nothing governs them)

- **S0024** (voter registration): I just turned 18 last month and want to vote in the next election. How do I register to vote for the first time and what do I need to bring?
  - GR-270897:ruling:9 (27.18)
  - GR-257086:ruling:16 (26.87)
  - GR-273100:ruling:4 (25.47)
  - GR-275373:ruling:19 (24.73)
  - GR-265758:ruling:33 (24.63)
- **S0030** (passport renewal): My passport got soaked in the rain and the pages are all wrinkled but my photo and details are still readable—does this count as a damaged passport or just normal wear and tear?
  - GR-257086:ruling:2 (19.54)
  - CC-1665 (19.41)
  - CC-592 (18.20)
  - CC-573 (17.21)
  - GR-272590:ruling:4 (16.22)
- **S0046** (barangay clearance): What happens if I try to get a barangay clearance for my job application without showing any valid ID?
  - GR-267315:ruling:7 (24.30)
  - GR-275139:ruling:10 (22.35)
  - GR-260219:facts:6 (21.04)
  - GR-272830:ruling:3 (20.29)
  - GR-275139:ruling:11 (19.59)
- **S0049** (national ID registration): Does the paper slip they gave me after registration count as my national ID, or do I need to wait for the actual card to give to my employer?
  - GR-257086:ruling:16 (31.03)
  - GR-270897:ruling:9 (29.50)
  - GR-259051:ruling:3 (28.97)
  - GR-278240:ruling:5 (26.34)
  - GR-267315:ruling:8 (24.98)
- **S0053** (driver's licence renewal): My driver's license expired over a year ago while I was working abroad. Do I have to retake the written and practical exams at the LTO, or can I just renew it normally?
  - GR-227190:ruling:3 (22.78)
  - GR-258643:other:12 (22.46)
  - GR-272590:other:2 (22.05)
  - GR-278240:ruling:7 (21.25)
  - GR-257662:ruling:4 (19.89)
