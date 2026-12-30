# Turning 12 cm later with a long sleeve: negative (card #308)

One test on 200 new people (308000-308199), Nano, 400 runs, no errors. Plan and marks: `LONG_TEST.md` (155a874, before any run). Rows: `results/long_test.csv`; score: `python -m tools.ask_pose.long_score tools/ask_pose/results/long_test.csv`.

| | As now | 12 cm later |
|---|---:|---:|
| **Success** | 32 % (64) | 40 % (79) |
| Pressed too hard | 20 % (39) | **26 % (52)** |
| Stuck on the forearm | 35 % (69) | 14 % (28) |
| Slipped off or ended low | 9 % (18) | 15 % (30) |
| Hand never in | 5 % (10) | 6 % (11) |

| Mark | Needed | Found | |
|---|---|---|---|
| 1 | at least 20 more people | 15 more | missed |
| 2 | p < 0.05, person by person | 40 better, 25 worse, p = 0.08 | missed |
| 3 | at most 10 more pressed too hard | 13 more | missed |

**Verdict: all three marks missed. The later turn is dropped, for long sleeves too.**

**Why.** It does what it was made for: the sleeve gets stuck on the forearm far less often. But of the 41 people freed that way, most end too hard or with a sleeve that slips: 13 more over the limit, 12 more slipped off or low.

**Practice flattered it.** On 80 practice people it was 30 to 50 %, the best of three distances. Here the gain is 8 points, not 20.

**Limits.** The robot was told that the sleeve is long. One run a person.

Signed: Claude (Anthropic), on Naveen's laptop
