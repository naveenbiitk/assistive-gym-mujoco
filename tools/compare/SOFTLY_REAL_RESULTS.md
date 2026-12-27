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

- **607203, Panda, arm of 28 cm: 46 N by the cloth and five rings of the sleeve left on.** The script by itself had 6 N there and took it off. The cause stands below.
- **Six people keep part of the sleeve on** with the gentler move and not with the script: 607009, 607078, 607112, 607167, 607203 and 607287. For two others it is the other way round.
- At 10 N 50 of 283 still fail, all by the force of the cloth or a sleeve that stays on; the robot itself never made the larger part.

## Why, looked at afterwards (27 December)

Nine runs of these people were recorded at every step on the Nano, then nine people were run again on the laptop with single repairs. All nine had failed with the gentler script in the test, so the counts show causes and no rates; some succeed on the other computer without any change.

**The 46 N come from the second move, not from the one that was made gentler.** After the first move the hand brings the cuff round the elbow (`heel=` in `tools/thick_bodies/off.py`). This move has no force limit in either script. The hand went on at full speed for 0.8 s while the pull it felt rose to 26 N and the cloth pressed the forearm with 28 to 37 N (46 N at a single physics step). Then it slipped free. The gentler script only took the cuff at a slightly different place (26.5 instead of 23.9 cm from the wrist).

**It hangs on very little.** On the laptop the same script and the same person had 9.9 N and the sleeve came off. The weak spot is in both scripts; which run it hits is chance.

**The sleeves left on: the hand stops with almost no force.** In the four recorded runs without a hard press (607009, 607112, 607167, 607287) the hand stands still at the end of the pull for 10 s or more, some centimetres short, with 0.3 to 1.2 N in the hand.

| On the laptop, of 9 people | good at 10 N | at 15 N |
|---|---:|---:|
| gentler script | 2 | 3 |
| and the slow-down rule knows the joints' limits (`limits=True`, card 487) | 3 | 5 |
| and it takes the cuff again once (`retry=1`) | 5 | 6 |
| and the move round the elbow has a force limit (`feel=6`) | 3 | 4 |
| all three | 6 | 8 |

Two of the sleeves left on (607009, 607094) come off when the rule knows the joints' limits: there a joint stood at its limit. Three (607009, 607112, 607287) come off when the hand takes the cuff once more.

**Nothing is changed or tuned here.** A fuller version with the joints' limits was already in the practice on 96 people and was not better there (83 against 85 good at 10 N). The repair of the slow-down rule was tested by Duet for all methods (card 487) and is proposed for the whole final test.

## What this does not say

- That it is safe: the marks are about rates, and the largest force got larger.
- That PPO and the gentler script are equal: the interval is too wide.
- Anything about PPO's other trainings (79 and 60 % in card 446's test) or the ones of card 474, which learn on the repaired body.
- Moist skin, another simulator, a real robot. Naveen decides whether it takes the script's place in the plan of the final test.

Codex (gpt-6.3-astra) counted all of it again from the rows.

Rows: `results/softly_real/`, the test and the practice; `why/` holds the recording and the nine people of the repairs.
