# Index sanity check: v0c

The known-item check of runbook step P1.6 (Build specs: *Known-item index check*), written by `lexroute index sanity --version v0c`. No question is hand-written: each sampled unit is searched with its own first words and must rank in its own top 5.

- **Corpus:** `statutes_v0c.jsonl` (2,270 units) and `decisions_v0c.jsonl` (7,900 passages): 10,170 units.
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
| decision facts | 1,303 | 1,282 | 4 |
| decision issues | 221 | 123 | 4 |
| decision other | 2,269 | 2,148 | 4 |
| decision ruling | 4,107 | 3,933 | 4 |
| **All** | 10,170 | 8,843 | 40 |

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
| 25 | `GR-260447:facts:5` | decision facts | 213 | The SSC held that LSC had the obligation to remit Perrin et |
| 26 | `GR-265758:facts:6` | decision facts | 238 | The RTC did not find that the killing of Ildefonso was attended |
| 27 | `GR-266016:facts:12` | decision facts | 231 | In Banco De Oro v. Republic, G.R. No. 198756, August 16, 2016, |
| 28 | `GR-267379:facts:4` | decision facts | 191 | Andrei asserted that, at the time of her engagement, she was not |
| 29 | `GR-238846:issues:1` | decision issues | 137 | Stripped of unnecessary verbiage, the main queries brought to this Court for |
| 30 | `GR-262831:issues:1` | decision issues | 66 | This Court resolves the following issues: 1. Did the RTC err in |
| 31 | `GR-268116:issues:1` | decision issues | 43 | I. Is the Petition dismissible for being directly filed to this Court? |
| 32 | `GR-272461:issues:1` | decision issues | 65 | This Court resolves the following issues: First, whether the instant Petition should |
| 33 | `GR-243317:other:12` | decision other | 211 | 5. DENY the claim of Perfect Dimension and Engr. Guevara for moral |
| 34 | `GR-260742:other:1` | decision other | 235 | The Philippines has historically aligned itself with the international policy of addressing |
| 35 | `GR-260742:other:26` | decision other | 228 | Thus, in line with the subject policy, the CSC issued CSC Memorandum |
| 36 | `GR-265395:other:9` | decision other | 226 | By the same token, they implore the Court to declare as valid |
| 37 | `GR-249407:ruling:15` | decision ruling | 237 | The Court emphasized that "the grant of appellate jurisdiction to the Court |
| 38 | `GR-262500:ruling:1` | decision ruling | 154 | The Petition is partly meritorious. Timeliness of the Petition; Exceptions Preliminarily, the |
| 39 | `GR-268254:ruling:11` | decision ruling | 237 | In the recent case of Republic v. Spouses Llamas, this Court explained |
| 40 | `GR-276986:ruling:5` | decision ruling | 244 | To guard against the possibility of collusion between parties, the Family Code |

## BM25 (`index/bm25_v0c`)

- **Index size:** 10,170 entries for 10,170 corpus units: OK.
- **Settings:** k1 = 1.2, b = 0.75; tokens: casefold, runs of letters and digits ([^\W_]+); stopwords: lucene-english-33.
- **Passed:** 40 of 40 (100.0%).
- **Misses:** none.
- **Check:** passed.

| # | Unit | Rank | Top 5 `cite_id`s |
| ---: | --- | ---: | --- |
| 1 | `CC-144` | 1 | CC-144, GR-262653, CC-76, CC-109, GR-249759 |
| 2 | `CC-239` | 2 | CC-245, CC-239, CC-243, CC-235, CC-248 |
| 3 | `CC-313` | 1 | CC-313, CC-354, GR-241893, GR-272461, GR-262831 |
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
| 17 | `CC-2252` | 1 | CC-2252, CC-2196, CC-1637, CC-130, GR-260233 |
| 18 | `CC-2253` | 1 | CC-2253, CC-2263, CC-2257, CC-2270, CC-124 |
| 19 | `CC-2257` | 1 | CC-2257, GR-239523, CC-2270, GR-254800, GR-248932 |
| 20 | `CC-2264` | 1 | CC-2264, CC-89, CC-287, CC-895, CC-887 |
| 21 | `CC-26` | 1 | CC-26, GR-275832, CC-358, CC-800, GR-272830 |
| 22 | `CC-30` | 1 | CC-30, GR-238095, GR-257761, CC-2208, CC-2177 |
| 23 | `CC-35` | 1 | CC-35, GR-258563, GR-254972, CC-2167, GR-238383 |
| 24 | `CC-7` | 1 | CC-7, GR-234228, GR-273720, CC-831, CC-937 |
| 25 | `GR-260447:facts:5` | 1 | GR-260447, GR-242366, GR-264881, GR-223845, GR-257827 |
| 26 | `GR-265758:facts:6` | 1 | GR-265758, GR-258978, GR-223961, GR-258710, GR-249858 |
| 27 | `GR-266016:facts:12` | 1 | GR-266016, GR-269981, GR-234228, GR-273446, GR-261264 |
| 28 | `GR-267379:facts:4` | 1 | GR-267379, GR-269730, GR-259037, GR-277177, GR-281201 |
| 29 | `GR-238846:issues:1` | 1 | GR-238846, GR-269981, GR-251180, GR-229065, GR-260170 |
| 30 | `GR-262831:issues:1` | 2 | GR-272308, GR-262831, GR-272461, GR-257827, GR-265808 |
| 31 | `GR-268116:issues:1` | 1 | GR-268116, GR-279692, GR-277730, GR-260170, GR-267541 |
| 32 | `GR-272461:issues:1` | 1 | GR-272461, GR-280515, GR-273438, GR-265808, GR-252787 |
| 33 | `GR-243317:other:12` | 1 | GR-243317, GR-267541, GR-242366, GR-234228, GR-257086 |
| 34 | `GR-260742:other:1` | 1 | GR-260742, GR-277177, GR-252787, GR-278582, GR-238846 |
| 35 | `GR-260742:other:26` | 1 | GR-260742, GR-251903, GR-257086, GR-272461, GR-275125 |
| 36 | `GR-265395:other:9` | 1 | GR-265395, GR-254972, GR-248569, GR-277177, GR-229065 |
| 37 | `GR-249407:ruling:15` | 2 | GR-271701, GR-249407, GR-259337, GR-272300, GR-276735 |
| 38 | `GR-262500:ruling:1` | 1 | GR-262500, GR-270817, GR-256634, GR-260071, GR-253218 |
| 39 | `GR-268254:ruling:11` | 1 | GR-268254, GR-255113, GR-253395, GR-257827, GR-262846 |
| 40 | `GR-276986:ruling:5` | 1 | GR-276986, GR-267675, CC-101, GR-255706, CC-100 |

## Dense (`index/dense_v0c`)

- **Index size:** 10,170 entries for 10,170 corpus units: OK.
- **Settings:** BAAI/bge-m3 (revision 5617a9f61b028005a4858fdac845db406aefb181), dim 1024, built on NVIDIA RTX PRO 6000 Blackwell Server Edition.
- **Passed:** 35 of 40 (87.5%).
- **Misses:**
  - `CC-468` (CC Book II): not in the top 100
  - `CC-2196` (CC Book IV): rank 6
  - `GR-238846:issues:1` (decision issues): rank 85
  - `GR-262831:issues:1` (decision issues): rank 6
  - `GR-265395:other:9` (decision other): rank 24
- **Check:** a diagnostic, not this index's pass bar (see *Dense self-retrieval*).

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
| 25 | `GR-260447:facts:5` | 1 | GR-260447, GR-240143, GR-251119, GR-253395, GR-246027 |
| 26 | `GR-265758:facts:6` | 1 | GR-265758, GR-249858, GR-267998, GR-269730, GR-236333 |
| 27 | `GR-266016:facts:12` | 1 | GR-266016, GR-234512, GR-273446, GR-260030, GR-263341 |
| 28 | `GR-267379:facts:4` | 1 | GR-267379, GR-240385, GR-252606, GR-265114, GR-228741 |
| 29 | `GR-238846:issues:1` | 85 | GR-272830, GR-232323, GR-258710, GR-233512, GR-276682 |
| 30 | `GR-262831:issues:1` | 6 | GR-274980, GR-254543, GR-260664, GR-252787, GR-269730 |
| 31 | `GR-268116:issues:1` | 1 | GR-268116, GR-275469, GR-279692, GR-272461, GR-277608 |
| 32 | `GR-272461:issues:1` | 1 | GR-272461, GR-260640, GR-275469, GR-260030, GR-279692 |
| 33 | `GR-243317:other:12` | 1 | GR-243317, GR-254800, GR-260030, GR-233512, GR-258710 |
| 34 | `GR-260742:other:1` | 1 | GR-260742, GR-223961, GR-268392, CC-216, GR-260539 |
| 35 | `GR-260742:other:26` | 1 | GR-260742, GR-227602, GR-243211, GR-251903, GR-258524 |
| 36 | `GR-265395:other:9` | 24 | GR-258524, GR-257783, GR-264003, GR-270817, CC-1457 |
| 37 | `GR-249407:ruling:15` | 2 | GR-271701, GR-249407, GR-260640, GR-267315, GR-272507 |
| 38 | `GR-262500:ruling:1` | 2 | GR-270817, GR-262500, GR-263904, GR-279019, GR-280515 |
| 39 | `GR-268254:ruling:11` | 1 | GR-268254, GR-262831, GR-276986, GR-234512, GR-262653 |
| 40 | `GR-276986:ruling:5` | 3 | GR-267675, CC-2268, GR-276986, CC-218, CC-220 |

## Dense self-retrieval (`index/dense_v0c`)

The dense index's pass bar (Build specs: *Known-item index check*). Each sampled unit's whole indexed text is embedded again and searched; the unit passes when its own `cite_id` ranks first. That shows each row of the index is its own unit's embedding. The *Dense* section searches with the first 12 words instead and is a diagnostic.

- **Index size:** 10,170 entries for 10,170 corpus units: OK.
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
| 25 | `GR-260447:facts:5` | 1 | 1.0000 | GR-260447, GR-265600, GR-272080, GR-272859, GR-251903 |
| 26 | `GR-265758:facts:6` | 1 | 1.0000 | GR-265758, GR-258978, GR-271154, GR-223961, GR-276986 |
| 27 | `GR-266016:facts:12` | 1 | 1.0000 | GR-266016, GR-226945, GR-272300, GR-278819, GR-263794 |
| 28 | `GR-267379:facts:4` | 1 | 1.0000 | GR-267379, GR-265600, GR-259988, GR-272859, GR-251736 |
| 29 | `GR-238846:issues:1` | 1 | 1.0000 | GR-238846, GR-272888, GR-273438, GR-280165, GR-256709 |
| 30 | `GR-262831:issues:1` | 1 | 1.0000 | GR-262831, GR-265808, CC-124, GR-272006, CC-75 |
| 31 | `GR-268116:issues:1` | 1 | 1.0000 | GR-268116, GR-269981, GR-255214, GR-260170, GR-256634 |
| 32 | `GR-272461:issues:1` | 1 | 1.0000 | GR-272461, GR-275469, GR-269730, GR-260640, GR-268116 |
| 33 | `GR-243317:other:12` | 1 | 1.0000 | GR-243317, GR-270817, GR-266494, GR-275424, GR-267541 |
| 34 | `GR-260742:other:1` | 1 | 1.0000 | GR-260742, GR-265434, GR-259094, GR-278582, GR-259337 |
| 35 | `GR-260742:other:26` | 1 | 1.0000 | GR-260742, GR-265434, GR-250804, GR-254972, GR-259094 |
| 36 | `GR-265395:other:9` | 1 | 1.0000 | GR-265395, GR-276456, GR-277419, GR-277177, GR-260219 |
| 37 | `GR-249407:ruling:15` | 1 | 1.0000 | GR-249407, GR-266016, GR-226945, GR-263794, GR-271701 |
| 38 | `GR-262500:ruling:1` | 1 | 1.0000 | GR-262500, GR-280515, GR-265395, GR-253395, GR-279019 |
| 39 | `GR-268254:ruling:11` | 1 | 1.0000 | GR-268254, GR-274498, GR-269921, GR-272308, GR-239152 |
| 40 | `GR-276986:ruling:5` | 1 | 1.0000 | GR-276986, GR-268109, GR-272006, GR-255706, GR-267675 |
