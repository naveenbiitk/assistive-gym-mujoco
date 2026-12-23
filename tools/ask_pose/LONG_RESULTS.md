# Turning 12 cm later with a long sleeve: negative (card #308)

## Scored again (23 December, card #317): one mark passes now, still negative

The benchmark's check sometimes misses a sleeve that is on, because it looks at two triangles of the sleeve's ring. The 400 runs were made again, all of them the same, and scored by the whole ring (column `up_ring` of `results/long_test_ring.csv`; `up_cross` is stricter, by the place where the arm crosses the ring).

| Of 200 people | As now | 12 cm later | Better / worse |
|---|---:|---:|---:|
| success, published | 32 % (64) | 40 % (79) | 40 / 25, p = 0.08 |
| **success, corrected** | 44 % (88) | **53 % (106)** | 36 / 18, p = 0.02 |
| success, stricter | 38 % (77) | 46 % (93) | 33 / 17, p = 0.03 |
| pressed too hard | 20 % (39) | **26 % (52)** | |

- Marks: 1 is missed (18 more people, 20 were needed), 2 passes now (p = 0.02), 3 is missed (13 more pressed too hard, at most 10 allowed). **The later turn stays dropped:** more sleeves are on, but more people are pressed too hard.
- The force is still the one read ten times a second, so "too hard" is a little too low in both columns.
- A smaller shift did work later: 5.5 cm instead of 12 cm, in newer code, on MuJoCo 4.2.0 and with one limit of 10 N, 60 to 85 % of 100 people (card #349, pull request 73). The two tests are not comparable number by number.

**The numbers below are the published ones, with the old scoring.**

## As published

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
