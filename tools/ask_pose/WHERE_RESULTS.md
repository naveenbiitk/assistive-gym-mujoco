# Why do long sleeves fail? Three checks on practice people (card #308)

The realistic robot of card #312. Success: sleeve at least 60 % up the upper arm at the end, force never above the contact limit. Practice people only, so nothing here is a test result.

## 1. Where the sleeve gets stuck (160 people, Nano)

| | Usual | Narrow | Heavy | Long |
|---|---:|---:|---:|---:|
| **Success** | 62 % (99) | 59 % (94) | 55 % (88) | **38 % (60)** |
| Pressed too hard | 17 % (27) | 18 % (28) | 23 % (37) | 23 % (37) |
| Stuck on the forearm | 9 % (15) | 16 % (26) | 9 % (14) | **24 % (38)** |
| Hand never in | 2 % (3) | 4 % (6) | 8 % (12) | 9 % (15) |
| Slipped off or too low | 10 % (16) | 4 % (6) | 6 % (9) | 6 % (10) |

Long sleeves that get stuck come off the forearm around step 141 of 200, so the plan does not simply run out of time. 25 of the 65 people with the elbow bent by 90 degrees or more get stuck, 13 of the 95 others.

## 2. A straighter elbow: does not repair it (same people, `ELBOW_PLAN.md`)

| Elbow bent by at most | Long sleeve | better / worse | Usual sleeve | better / worse |
|---|---:|---:|---:|---:|
| as it is | 38 % (60) | | 62 % (99) | |
| 75 degrees | 44 % (70) | 29 / 19 | 62 % (100) | 18 / 17 |
| 60 degrees | 33 % (53) | 22 / 29 | 75 % (120) | 37 / 16 |

The rule asked for 16 more people with the long sleeve; the best is 10 more. **Dropped for long sleeves.** Fewer sleeves get stuck, but more hands never get in (15 to 33 at 60 degrees). Seen, not asked for: with the usual sleeve 60 degrees looks better (p = 0.006). The two-agent run of card #314 has straighter elbows among its motions.

## 3. Turning later at the elbow: better with two sleeves, worse with the heavy one (80 people, laptop, `CORNER_PLAN.md`)

| Turn at the elbow | Long | better / worse | Usual | better / worse | Heavy | better / worse |
|---|---:|---:|---:|---:|---:|---:|
| 6 cm earlier | 28 % (22) | 0 / 6 | 58 % (46) | 7 / 12 | 52 % (42) | 2 / 9 |
| 3 cm earlier | 31 % (25) | 1 / 4 | 64 % (51) | 5 / 5 | 58 % (46) | 2 / 5 |
| as now | 35 % (28) | | 64 % (51) | | 61 % (49) | |
| 3 cm later | 42 % (34) | 9 / 3 | 69 % (55) | 10 / 6 | 56 % (45) | 4 / 8 |
| **6 cm later** | **50 % (40)** | 15 / 3 | **76 % (61)** | 13 / 3 | 48 % (38) | 3 / 14 |
| 4 cm higher | 32 % (26) | 5 / 7 | 56 % (45) | 7 / 13 | 41 % (33) | 2 / 18 |

The rule allowed at most 3 fewer with the heavy sleeve; 6 cm later has 11 fewer. **Not taken as one path for every sleeve.** The heavy sleeve slips off or stays too low more often (13 instead of 4).

## 4. The later turn with all eight sleeves: dropped as a general path (60 other people, Nano, `LATER_PLAN.md`)

| Sleeve | As now | 6 cm later | better / worse |
|---|---:|---:|---:|
| Usual | 72 % (43) | 68 % (41) | 6 / 8 |
| Narrow | 68 % (41) | 77 % (46) | 7 / 2 |
| Wide | 72 % (43) | 60 % (36) | 2 / 9 |
| **Long** | 28 % (17) | **43 % (26)** | 13 / 4 |
| Slippery | 63 % (38) | 60 % (36) | 7 / 9 |
| Rough | 75 % (45) | 68 % (41) | 2 / 6 |
| Stiff | 75 % (45) | 67 % (40) | 3 / 8 |
| Heavy | 57 % (34) | 50 % (30) | 4 / 8 |
| **Seven without heavy** | 65 % (272 of 420) | 63 % (266) | people: 16 gain, 21 lose, p = 0.5 |

The rule asked for a gain over the seven sleeves. There is none, and three of them (wide, rough, stiff) lose 4 to 7 people. **Dropped.** The gain with the usual sleeve in part 3 was luck of picking the best of six.

**What did repeat:** the long sleeve, 35 to 50 % on the first 80 people (15 better, 3 worse) and 28 to 43 % on these 60 others (13 / 4).

## 5. Long sleeves only, 12 cm later: passed in practice, failed its test (`LONG_PLAN.md`, `LONG_TEST.md`, `LONG_RESULTS.md`)

Signed: Claude (Anthropic), on Naveen's laptop
