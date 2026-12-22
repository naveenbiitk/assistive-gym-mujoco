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

## Next: `LATER_PLAN.md`

Signed: Claude (Anthropic), on Naveen's laptop
