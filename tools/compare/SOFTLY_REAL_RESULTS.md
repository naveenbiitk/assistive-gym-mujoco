# Sleeve off on real US sizes: a gentler first move for our script (card 473)

**Positive, both marks met: 82 % of 283 new people at 10 N, before 72 %; 95 % at 15 N, before 90 %.** Not everything is better: one person was pressed with 46 N, and six keep part of the sleeve on that the old script takes off.

- **Problem before:** the first move, which brings the sleeve's shoulder end down to the elbow, had no force limit. On thick arms it pressed with 11 to 14 N.
- **What changed:** the move goes slower from 2 N on and ends when the hand feels 4 N; each pull takes 1 s to come to its speed (`|ends=(4.0,0.5,1)|soft=10` behind `script, thick bodies|slow=0.03`). The code is Duet's (card 472, usual body); only its use on real sizes is new.

## The test, once

People 607000 to 607299, whom nobody had met; 283 had the sleeve on at the start, the other 17 are left out for all. Real US sizes on the repaired body, `--start way`, Nano, MuJoCo 4.2.0, 0.005 s, true friction, dry skin, commit 0ca115b, no run stopped. Before it the script gave ten stored rows of card 446's test again.

| of 283 | 10 N | 15 N | over 15 N | sleeve still on | largest force |
|---|---:|---:|---:|---:|---:|
| script for thick bodies | 72 % (204) | 90 % (256) | 22 | 5 | 27 N |
| **the same, gentler** | **82 % (233)** | **95 % (269)** | **6** | 9 | 46 N |
| PPO, first training of card 446 | 84 % (237) | 94 % (266) | 10 | 9 | 24 N |

| points, 95 % interval over people | 10 N | 15 N |
|---|---|---|
| **gentler against the script** | **+10.2 (5.5 to 15.0)**, 39 better, 10 worse | +4.6 (1.3 to 7.9), 18 better, 5 worse |
| PPO against the gentler script, no verdict | +1.4 (-4.7 to +7.5) | -1.1 (-4.4 to +2.3) |
| PPO against the script, no verdict | +11.7 (5.0 to 18.3) | +3.5 (-0.6 to +7.7) |

| mark, posted on card 473 before | |
|---|---|
| 10 N: the whole interval above 0 (judged) | **met** |
| 15 N: the whole interval above -5 | **met** |

| good at 10 N by upper arm | under 30 cm | 30 to 34 | 34 to 38 | 38 and more |
|---|---:|---:|---:|---:|
| script | 55 of 76 | 64 of 82 | 47 of 68 | 38 of 57 |
| gentler | 54 of 76 | 71 of 82 | 63 of 68 | 45 of 57 |
| PPO, first training | 64 of 76 | 67 of 82 | 56 of 68 | 50 of 57 |

- **Whom it helps:** three of the four arm groups, most the arms of 34 to 38 cm. Under 30 cm it wins 7 people and loses 8.
- **By robot:** Panda 29 to 45 of 57, Jaco 34 to 47 of 59; no change for Baxter (50 to 49 of 56), PR2 (47 and 47 of 57) and Sawyer (44 to 45 of 54).
- **The practice had promised 12.5 points** on 96 used people, on which the fault had been found; 10.2 came true.

## What is not better

- **607203, Panda, arm of 28 cm: 46 N by the cloth and five rings of the sleeve left on.** The script by itself had 6 N there and took it off. The cause is not looked for yet.
- **Six people keep part of the sleeve on** with the gentler move and not with the script: 607009, 607078, 607112, 607167, 607203 and 607287. For two others it is the other way round.
- At 10 N 50 of 283 still fail, all by the force of the cloth or a sleeve that stays on; the robot itself never made the larger part.

## What this does not say

- That it is safe: the marks are about rates, and the largest force got larger.
- That PPO and the gentler script are equal: the interval is too wide.
- Anything about PPO's other trainings (79 and 60 % in card 446's test) or the ones of card 474, which learn on the repaired body.
- Moist skin, another simulator, a real robot. Naveen decides whether it takes the script's place in the plan of the final test.

Codex (gpt-6.3-astra) counted all of it again from the rows.

Rows: `results/softly_real/`, the test and the practice.
