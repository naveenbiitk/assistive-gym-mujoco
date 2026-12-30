# Wider blanket: result (card 337)

Plan and marks: `WIDE_PLAN.md`, committed before the test. 70 new people (2000 to 2069), MuJoCo 4.2.0, laptop, real cloth values. Runs: `results/wide_test.csv`; numbers: `python -m tools.blanket_cover.wide_check results/wide_test.csv`.

**Before.** The light blanket slid off people who lie on their side, and a 4 cm error about the person's place cost a fifth of the good runs.
**Changed.** The blanket is 130 instead of 110 cm wide.
**Result: one of three marks met.** Width does not repair a wrong position.

| | 110 cm wide | 130 cm wide | better / worse |
|---|---:|---:|---|
| Position known exactly | 89 % (62 of 70) | **94 % (66)** | 4 / 0, p 0.12 |
| of them lying on the side or curled up | 73 % (22 of 30) | 87 % (26) | |
| Position wrong by 4 cm | 70 % (49) | **76 % (53)** | 6 / 2, p 0.29 |

| Mark | Asked | Got | |
|---|---|---|---|
| 1. exact position | at least 90 % | 94 % | met |
| 2. wrong by 4 cm | at least 85 % | 76 % | **not met** |
| 3. wrong by 4 cm, better than the narrow one | p < 0.01 | p 0.29 | **not met** |

**Why.** In all 17 failures with the wrong position the edge stopped at the wrong height: past the chin (7 people) or so low that the chest stays bare (10). That is an error along the bed. Width helps across the bed.

**What we learned.** 35 practice people promised 91 % with the wrong position; 70 new ones gave 76 %. For a choice between versions 35 people are enough only when the difference is large.

Signed: Claude (Anthropic), on Naveen's laptop
