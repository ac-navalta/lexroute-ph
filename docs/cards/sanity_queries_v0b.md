# Index sanity check: v0b

The known-item check of runbook step P1.6 (Build specs: *Known-item index check*), written by `lexroute index sanity --version v0b`. No question is hand-written: each sampled unit is searched with its own first words and must rank in its own top 5.

- **Corpus:** `statutes_v0b.jsonl` (2,270 units) and `decisions_v0b.jsonl` (7,920 passages): 10,190 units.
- **Sample:** 4 units per stratum, seed 2026. A unit is eligible with at least 36 words and an opening no unit with another `cite_id` shares.
- **Query:** the unit's first 12 words, as printed.
- **Pass:** the unit's `cite_id` ranks 5 or better among the top 100 units, mapped to `cite_id` with the first occurrence kept.

## Sample

| Stratum | Units | Eligible | Drawn |
| --- | ---: | ---: | ---: |
| CC Book I | 377 | 236 | 4 |
| CC Book II | 298 | 179 | 4 |
| CC Book III | 444 | 259 | 4 |
| CC Book IV | 1,096 | 653 | 4 |
| CC final (no book) | 19 | 12 | 4 |
| CC preliminary (no book) | 36 | 18 | 4 |
| decision facts | 1,308 | 1,287 | 4 |
| decision issues | 217 | 118 | 4 |
| decision other | 2,900 | 2,776 | 4 |
| decision ruling | 3,495 | 3,350 | 4 |
| **All** | 10,190 | 8,888 | 40 |

| # | Unit | Stratum | Words | Query |
| ---: | --- | --- | ---: | --- |
| 1 | `CC-144` | CC Book I | 53 | When a man and a woman live together as husband and wife, |
| 2 | `CC-239` | CC Book I | 47 | The family home shall not be subject to payment of the debts |
| 3 | `CC-313` | CC Book I | 36 | Parental authority cannot be renounced or transferred, except in cases of guardianship |
| 4 | `CC-319` | CC Book I | 48 | The father and the mother shall satisfy the support for the detained |
| 5 | `CC-468` | CC Book II | 71 | If it cannot be determined by the rule given in the preceding |
| 6 | `CC-517` | CC Book II | 52 | All the owners who participate in the benefits arising from the works |
| 7 | `CC-664` | CC Book II | 138 | Every owner may increase the height of the party wall, doing so |
| 8 | `CC-680` | CC Book II | 69 | If the branches of any tree should extend over a neighboring estate, |
| 9 | `CC-785` | CC Book III | 39 | The duration or efficacy of the designation of heirs, devisees or legatees, |
| 10 | `CC-929` | CC Book III | 45 | If the testator, heir, or legatee owns only a part of, or |
| 11 | `CC-940` | CC Book III | 112 | In alternative legacies or devises, the choice is presumed to be left |
| 12 | `CC-982` | CC Book III | 38 | The grandchildren and other descendants shall inherit by right of representation, and |
| 13 | `CC-1163` | CC Book IV | 40 | Every person obliged to give something is also obliged to take care |
| 14 | `CC-1303` | CC Book IV | 37 | Subrogation transfers to the persons subrogated the credit with all the rights |
| 15 | `CC-1393` | CC Book IV | 55 | Ratification may be effected expressly or tacitly. It is understood that there |
| 16 | `CC-2196` | CC Book IV | 57 | The rules under this Title are without prejudice to special provisions on |
| 17 | `CC-2252` | CC final (no book) | 61 | Changes made and new provisions and rules laid down by this Code |
| 18 | `CC-2253` | CC final (no book) | 104 | The Civil Code of 1889 and other previous laws shall govern rights |
| 19 | `CC-2257` | CC final (no book) | 136 | Provisions of this Code which attach a civil sanction or penalty or |
| 20 | `CC-2264` | CC final (no book) | 36 | The status and rights of natural children by legal fiction referred to |
| 21 | `CC-26` | CC preliminary (no book) | 99 | Every person shall respect the dignity, personality, privacy and peace of mind |
| 22 | `CC-30` | CC preliminary (no book) | 43 | When a separate civil action is brought to demand civil liability arising |
| 23 | `CC-35` | CC preliminary (no book) | 142 | When a person, claiming to be injured by a criminal offense, charges |
| 24 | `CC-7` | CC preliminary (no book) | 70 | Laws are repealed only by subsequent ones, and their violation or non-observance |
| 25 | `GR-260539:facts:5` | decision facts | 210 | Engr. Ricardo stated that he tried to reach Hector twice at the |
| 26 | `GR-265921:facts:2` | decision facts | 164 | The RTC found that Gomeco was able to adduce sufficient evidence to |
| 27 | `GR-266039:facts:1` | decision facts | 225 | The two consolidated cases involve the unfortunate experiences of three minors. On |
| 28 | `GR-267379:facts:10` | decision facts | 249 | The CA, however, disagreed with the NLRC's conclusion that Andrei was constructively |
| 29 | `GR-238846:issues:1` | decision issues | 137 | Stripped of unnecessary verbiage, the main queries brought to this Court for |
| 30 | `GR-263904:issues:1` | decision issues | 231 | Petitioners raise the following issues in the present petition before the Court, |
| 31 | `GR-269981:issues:1` | decision issues | 71 | The issues to be resolved in this case are: First, whether the |
| 32 | `GR-272888:issues:4` | decision issues | 115 | Anent the administrative charges, respondents submit that by requiring ECOS's compliance with |
| 33 | `GR-239523:other:59` | decision other | 219 | Camiña is guilty of falsification by a private individual under Article 172(1) |
| 34 | `GR-260170:other:10` | decision other | 217 | 12. Finally, almost two (2) long months after the first letter of |
| 35 | `GR-271304:other:1` | decision other | 220 | This Court resolves the Verified Petition under Rule 65 of the Rules |
| 36 | `GR-272837:other:11` | decision other | 220 | According to respondent Obina, respondent Ramloid directly remits to petitioner the latter’s |
| 37 | `GR-252101:ruling:6` | decision ruling | 238 | While the potential signing bonus is part and parcel of the terms |
| 38 | `GR-259337:ruling:21` | decision ruling | 202 | From these judicial precepts, it is clear that the Court made a |
| 39 | `GR-259337:ruling:38` | decision ruling | 238 | As revealed by the instant case, persons, such as Ricardo, had fled |
| 40 | `GR-265758:ruling:4` | decision ruling | 245 | 3. Cases which have attained finality prior to the promulgation of this |

## BM25 (`index/bm25_v0b`)

- **Index size:** 10,190 entries for 10,190 corpus units: OK.
- **Settings:** k1 = 1.2, b = 0.75; tokens: casefold, runs of letters and digits ([^\W_]+); stopwords: lucene-english-33.
- **Passed:** 40 of 40 (100.0%).
- **Misses:** none.
- **Check:** passed.

| # | Unit | Rank | Top 5 `cite_id`s |
| ---: | --- | ---: | --- |
| 1 | `CC-144` | 1 | CC-144, GR-262653, CC-76, CC-109, GR-249759 |
| 2 | `CC-239` | 2 | CC-245, CC-239, CC-243, CC-235, CC-248 |
| 3 | `CC-313` | 1 | CC-313, CC-354, GR-241893, GR-272461, CC-301 |
| 4 | `CC-319` | 1 | CC-319, CC-264, CC-2166, GR-249759, CC-320 |
| 5 | `CC-468` | 1 | CC-468, CC-1474, CC-643, CC-473, GR-252841 |
| 6 | `CC-517` | 1 | CC-517, CC-490, CC-628, CC-491, GR-260447 |
| 7 | `CC-664` | 1 | CC-664, CC-669, CC-666, CC-663, CC-662 |
| 8 | `CC-680` | 1 | CC-680, GR-254333, CC-483, CC-649, GR-272590 |
| 9 | `CC-785` | 1 | CC-785, CC-1023, CC-832, CC-1082, CC-925 |
| 10 | `CC-929` | 1 | CC-929, CC-931, CC-942, CC-935, CC-955 |
| 11 | `CC-940` | 1 | CC-940, CC-950, CC-955, CC-947, CC-911 |
| 12 | `CC-982` | 1 | CC-982, CC-981, CC-990, CC-1064, CC-989 |
| 13 | `CC-1163` | 1 | CC-1163, CC-2166, GR-275373, CC-1167, CC-22 |
| 14 | `CC-1303` | 1 | CC-1303, GR-265567, CC-1088, GR-271304, CC-2067 |
| 15 | `CC-1393` | 1 | CC-1393, CC-1394, CC-1910, CC-115, CC-2152 |
| 16 | `CC-2196` | 1 | CC-2196, CC-1115, CC-1126, CC-1239, CC-636 |
| 17 | `CC-2252` | 1 | CC-2252, CC-2196, CC-1637, CC-130, GR-266039 |
| 18 | `CC-2253` | 1 | CC-2253, CC-2263, CC-2257, CC-2270, CC-124 |
| 19 | `CC-2257` | 1 | CC-2257, GR-239523, CC-2270, GR-254800, GR-248932 |
| 20 | `CC-2264` | 1 | CC-2264, CC-89, CC-287, CC-895, CC-887 |
| 21 | `CC-26` | 1 | CC-26, GR-275832, CC-358, CC-800, GR-272830 |
| 22 | `CC-30` | 1 | CC-30, GR-238095, GR-257761, CC-2208, CC-2177 |
| 23 | `CC-35` | 1 | CC-35, GR-258563, GR-254972, CC-2167, GR-238383 |
| 24 | `CC-7` | 1 | CC-7, GR-234228, GR-273720, CC-831, CC-937 |
| 25 | `GR-260539:facts:5` | 1 | GR-260539, GR-275013, GR-265058, GR-259337, GR-243317 |
| 26 | `GR-265921:facts:2` | 1 | GR-265921, GR-257827, GR-223961, GR-261962, GR-265758 |
| 27 | `GR-266039:facts:1` | 1 | GR-266039, GR-273446, GR-257827, GR-253395, GR-256093 |
| 28 | `GR-267379:facts:10` | 1 | GR-267379, GR-272830, GR-265600, GR-272859, GR-245269 |
| 29 | `GR-238846:issues:1` | 1 | GR-238846, GR-269981, GR-251180, GR-229065, GR-260170 |
| 30 | `GR-263904:issues:1` | 1 | GR-263904, GR-243317, GR-272888, GR-256021, GR-269362 |
| 31 | `GR-269981:issues:1` | 1 | GR-269981, GR-255564, GR-252787, GR-267675, GR-263038 |
| 32 | `GR-272888:issues:4` | 1 | GR-272888, GR-223961, GR-269249, GR-238383, GR-272837 |
| 33 | `GR-239523:other:59` | 1 | GR-239523, GR-216882, GR-242447, GR-260030, GR-264003 |
| 34 | `GR-260170:other:10` | 1 | GR-260170, GR-239152, GR-245269, GR-265921, GR-248685 |
| 35 | `GR-271304:other:1` | 4 | GR-271427, GR-267675, GR-260983, GR-271304, GR-256709 |
| 36 | `GR-272837:other:11` | 1 | GR-272837, GR-263878, GR-277608, GR-243317, GR-255881 |
| 37 | `GR-252101:ruling:6` | 1 | GR-252101, GR-265567, GR-221065, GR-184661, GR-272837 |
| 38 | `GR-259337:ruling:21` | 1 | GR-259337, GR-262727, CC-1158, GR-258705, GR-272888 |
| 39 | `GR-259337:ruling:38` | 1 | GR-259337, GR-267832, GR-260539, GR-257086, GR-275373 |
| 40 | `GR-265758:ruling:4` | 1 | GR-265758, GR-265395, GR-243317, GR-263014, GR-253218 |

## Dense (`index/dense_v0b`)

- **Index size:** 10,190 entries for 10,190 corpus units: OK.
- **Settings:** BAAI/bge-m3 (revision 5617a9f61b028005a4858fdac845db406aefb181), dim 1024, built on NVIDIA RTX PRO 6000 Blackwell Server Edition.
- **Passed:** 33 of 40 (82.5%).
- **Misses:**
  - `CC-468` (CC Book II): not in the top 100
  - `CC-2196` (CC Book IV): rank 6
  - `GR-238846:issues:1` (decision issues): not in the top 100
  - `GR-269981:issues:1` (decision issues): rank 10
  - `GR-260170:other:10` (decision other): rank 35
  - `GR-271304:other:1` (decision other): rank 32
  - `GR-259337:ruling:21` (decision ruling): not in the top 100
- **Check:** NOT passed.

| # | Unit | Rank | Top 5 `cite_id`s |
| ---: | --- | ---: | --- |
| 1 | `CC-144` | 2 | CC-109, CC-144, CC-165, CC-143, CC-215 |
| 2 | `CC-239` | 1 | CC-239, CC-202, CC-245, CC-232, CC-1706 |
| 3 | `CC-313` | 1 | CC-313, CC-376, CC-327, CC-399, CC-331 |
| 4 | `CC-319` | 1 | CC-319, CC-316, CC-219, CC-314, CC-311 |
| 5 | `CC-468` | >100 | CC-2083, CC-2269, CC-1254, CC-883, CC-943 |
| 6 | `CC-517` | 1 | CC-517, CC-143, CC-735, CC-550, CC-571 |
| 7 | `CC-664` | 1 | CC-664, CC-666, CC-662, CC-667, CC-665 |
| 8 | `CC-680` | 1 | CC-680, CC-679, CC-649, CC-483, CC-681 |
| 9 | `CC-785` | 1 | CC-785, CC-1023, CC-782, CC-1034, CC-871 |
| 10 | `CC-929` | 1 | CC-929, CC-851, CC-926, CC-931, CC-852 |
| 11 | `CC-940` | 1 | CC-940, CC-941, CC-955, CC-950, CC-943 |
| 12 | `CC-982` | 1 | CC-982, CC-981, CC-990, CC-989, CC-975 |
| 13 | `CC-1163` | 1 | CC-1163, CC-19, CC-735, CC-2099, CC-1156 |
| 14 | `CC-1303` | 1 | CC-1303, GR-265567, CC-1304, CC-1301, CC-2248 |
| 15 | `CC-1393` | 1 | CC-1393, CC-1320, CC-1049, CC-1870, CC-1394 |
| 16 | `CC-2196` | 6 | CC-1115, CC-1432, CC-1148, CC-480, CC-2252 |
| 17 | `CC-2252` | 1 | CC-2252, CC-2270, CC-2258, CC-18, CC-2256 |
| 18 | `CC-2253` | 1 | CC-2253, CC-2263, CC-2264, CC-2255, CC-2270 |
| 19 | `CC-2257` | 1 | CC-2257, CC-2267, CC-2229, CC-2270, GR-254800 |
| 20 | `CC-2264` | 1 | CC-2264, CC-287, CC-367, CC-89, CC-276 |
| 21 | `CC-26` | 1 | CC-26, CC-19, CC-306, CC-358, CC-380 |
| 22 | `CC-30` | 2 | GR-238095, CC-30, CC-33, CC-35, CC-31 |
| 23 | `CC-35` | 1 | CC-35, CC-33, GR-238095, CC-2230, GR-264003 |
| 24 | `CC-7` | 1 | CC-7, CC-5, CC-4, CC-2257, CC-831 |
| 25 | `GR-260539:facts:5` | 1 | GR-260539, GR-259337, GR-223961, GR-275373, GR-274959 |
| 26 | `GR-265921:facts:2` | 1 | GR-265921, GR-227602, GR-271304, GR-259337, GR-242366 |
| 27 | `GR-266039:facts:1` | 1 | GR-266039, GR-267860, GR-262376, GR-260708, GR-262846 |
| 28 | `GR-267379:facts:10` | 1 | GR-267379, GR-275424, GR-272300, GR-243507, GR-252101 |
| 29 | `GR-238846:issues:1` | >100 | GR-272830, GR-232323, GR-277514, GR-258710, GR-233512 |
| 30 | `GR-263904:issues:1` | 5 | GR-257827, GR-272888, GR-268486, GR-236333, GR-263904 |
| 31 | `GR-269981:issues:1` | 10 | GR-274498, GR-257827, GR-271304, GR-252787, GR-267541 |
| 32 | `GR-272888:issues:4` | 1 | GR-272888, GR-263904, GR-277730, GR-263878, GR-260170 |
| 33 | `GR-239523:other:59` | 1 | GR-239523, GR-264003, GR-260030, GR-227602, GR-242447 |
| 34 | `GR-260170:other:10` | 35 | CC-1145, CC-1543, GR-265921, GR-261784, CC-1320 |
| 35 | `GR-271304:other:1` | 32 | GR-277514, GR-262500, GR-264409, GR-256709, GR-276986 |
| 36 | `GR-272837:other:11` | 1 | GR-272837, GR-277514, GR-264409, GR-258524, GR-257783 |
| 37 | `GR-252101:ruling:6` | 3 | GR-270817, CC-1940, GR-252101, CC-1320, CC-2210 |
| 38 | `GR-259337:ruling:21` | >100 | GR-264409, GR-258524, GR-257783, GR-264003, GR-243211 |
| 39 | `GR-259337:ruling:38` | 1 | GR-259337, GR-259037, GR-259916, GR-274077, GR-258524 |
| 40 | `GR-265758:ruling:4` | 3 | CC-2255, CC-2267, GR-265758, CC-2261, CC-304 |

## Dense self-retrieval (`index/dense_v0b`)

The dense index's pass bar (Build specs: *Known-item index check*). Each sampled unit's whole indexed text is embedded again and searched; the unit passes when its own `cite_id` ranks first. That shows each row of the index is its own unit's embedding. The *Dense* section searches with the first 12 words instead and is a diagnostic.

- **Index size:** 10,190 entries for 10,190 corpus units: OK.
- **Settings:** BAAI/bge-m3 (revision 5617a9f61b028005a4858fdac845db406aefb181), dim 1024, built on NVIDIA RTX PRO 6000 Blackwell Server Edition; query: the unit's whole indexed text; pass at rank 1.
- **Passed:** 40 of 40 (100.0%).
- **Misses:** none.
- **Check:** passed.

| # | Unit | Rank | Similarity with its own row | Top 5 `cite_id`s |
| ---: | --- | ---: | ---: | --- |
| 1 | `CC-144` | 1 | 1.0000 | CC-144, CC-119, GR-249759, CC-214, CC-142 |
| 2 | `CC-239` | 1 | 1.0000 | CC-239, CC-245, CC-232, CC-238, CC-223 |
| 3 | `CC-313` | 1 | 1.0000 | CC-313, CC-327, CC-332, CC-331, CC-311 |
| 4 | `CC-319` | 1 | 1.0000 | CC-319, CC-316, CC-311, CC-318, CC-313 |
| 5 | `CC-468` | 1 | 1.0000 | CC-468, CC-467, CC-469, CC-426, CC-1086 |
| 6 | `CC-517` | 1 | 1.0000 | CC-517, CC-628, CC-485, CC-1725, CC-515 |
| 7 | `CC-664` | 1 | 1.0000 | CC-664, CC-662, CC-663, CC-665, CC-490 |
| 8 | `CC-680` | 1 | 1.0000 | CC-680, CC-679, CC-483, CC-642, CC-675 |
| 9 | `CC-785` | 1 | 1.0000 | CC-785, CC-954, CC-953, CC-943, CC-784 |
| 10 | `CC-929` | 1 | 1.0000 | CC-929, CC-931, CC-930, CC-932, CC-948 |
| 11 | `CC-940` | 1 | 1.0000 | CC-940, CC-955, CC-943, CC-941, CC-954 |
| 12 | `CC-982` | 1 | 1.0000 | CC-982, CC-981, CC-975, CC-989, CC-980 |
| 13 | `CC-1163` | 1 | 1.0000 | CC-1163, CC-2099, CC-2203, CC-589, CC-2145 |
| 14 | `CC-1303` | 1 | 1.0000 | CC-1303, GR-265567, CC-1300, CC-1304, CC-1302 |
| 15 | `CC-1393` | 1 | 1.0000 | CC-1393, CC-1049, CC-1407, CC-1271, CC-1390 |
| 16 | `CC-2196` | 1 | 1.0000 | CC-2196, CC-2198, CC-1711, CC-2011, CC-2252 |
| 17 | `CC-2252` | 1 | 1.0000 | CC-2252, CC-2256, CC-2257, CC-2258, CC-2267 |
| 18 | `CC-2253` | 1 | 1.0000 | CC-2253, CC-2258, CC-2255, CC-2263, CC-2256 |
| 19 | `CC-2257` | 1 | 1.0000 | CC-2257, CC-2252, CC-2258, CC-2256, CC-2267 |
| 20 | `CC-2264` | 1 | 1.0000 | CC-2264, CC-287, CC-89, CC-2260, CC-264 |
| 21 | `CC-26` | 1 | 1.0000 | CC-26, CC-32, GR-272053, CC-707, CC-704 |
| 22 | `CC-30` | 1 | 1.0000 | CC-30, CC-35, CC-31, CC-33, CC-29 |
| 23 | `CC-35` | 1 | 1.0000 | CC-35, CC-29, CC-33, CC-30, GR-238095 |
| 24 | `CC-7` | 1 | 1.0000 | CC-7, CC-5, CC-2256, GR-234228, CC-2270 |
| 25 | `GR-260539:facts:5` | 1 | 1.0000 | GR-260539, GR-272888, GR-263341, GR-236333, GR-259337 |
| 26 | `GR-265921:facts:2` | 1 | 1.0000 | GR-265921, GR-255113, GR-269085, GR-254543, GR-246250 |
| 27 | `GR-266039:facts:1` | 1 | 1.0000 | GR-266039, GR-267860, GR-268392, GR-267833, GR-271526 |
| 28 | `GR-267379:facts:10` | 1 | 1.0000 | GR-267379, GR-272859, GR-265600, GR-251736, GR-272830 |
| 29 | `GR-238846:issues:1` | 1 | 1.0000 | GR-238846, GR-272888, GR-273438, GR-280165, GR-256709 |
| 30 | `GR-263904:issues:1` | 1 | 1.0000 | GR-263904, GR-263014, GR-253218, GR-278582, GR-238383 |
| 31 | `GR-269981:issues:1` | 1 | 1.0000 | GR-269981, GR-221065, GR-263812, GR-271304, GR-269730 |
| 32 | `GR-272888:issues:4` | 1 | 1.0000 | GR-272888, GR-277730, GR-256513, GR-248842, GR-268658 |
| 33 | `GR-239523:other:59` | 1 | 1.0000 | GR-239523, GR-260030, GR-264003, GR-258968, GR-277067 |
| 34 | `GR-260170:other:10` | 1 | 1.0000 | GR-260170, GR-269921, GR-260640, GR-255214, GR-261784 |
| 35 | `GR-271304:other:1` | 1 | 1.0000 | GR-271304, GR-252841, GR-275978, GR-242366, GR-255564 |
| 36 | `GR-272837:other:11` | 1 | 1.0000 | GR-272837, GR-223845, GR-260539, GR-255881, GR-271701 |
| 37 | `GR-252101:ruling:6` | 1 | 1.0000 | GR-252101, GR-221065, GR-253395, GR-273562, GR-261784 |
| 38 | `GR-259337:ruling:21` | 1 | 1.0000 | GR-259337, GR-256183, GR-257910, GR-270948, GR-268979 |
| 39 | `GR-259337:ruling:38` | 1 | 1.0000 | GR-259337, GR-263341, GR-236548, GR-257910, GR-267675 |
| 40 | `GR-265758:ruling:4` | 1 | 1.0000 | GR-265758, GR-259094, GR-266641, GR-261784, GR-260664 |
