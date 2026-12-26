# Learning by trial and error, sleeve off, real US body sizes (hub card 446)

**In short.** In simulation, of 282 new people with real US body sizes who had the sleeve on (300 were tried), three PPO trainings take it off for 80, 79 and **60 %** at no more than 10 N, our script for thick bodies for 74 %. **On average the three are 0.6 points behind the script; the interval allows 6.2 points behind to 5.1 ahead.** The marks were judged with the first two trainings and met; the third, with the same recipe, takes the lead away: with all three, "at most 5 points behind" would not be shown. At 15 N: 96, 91 and 82 %, script 93 %. The three trainings gave quite different results.

MuJoCo 4.2.0, physics step 0.005 s, true friction, five robots, four arm postures, the robot told the person 2 cm wrong, largest force read at every physics step. Body: real US sizes, chest repaired by card 453 (`real, measured chest`). The new script `way` puts the sleeve on first (`--start way`), the same for every method.

## The test, once, 300 new people (602000 to 602299), Nano

The sleeve was on at the start for 282 of 300; the other 18 are left out for every method, as fixed before (11 of them have arms of 41 cm and more).

| of 282 | good, 10 N | good, 15 N | sleeve still on | off, 10 to 15 N | off, over 15 N | largest force |
|---|---:|---:|---:|---:|---:|---:|
| script for thick bodies + rule | 74 % (208) | 93 % (263) | 3 | 55 | 16 | 24.6 N |
| **PPO, training 1** + rule | **80 % (226)** | **96 % (270)** | 8 | 44 | 4 | 20.6 N |
| **PPO, training 2** + rule | **79 % (223)** | **91 % (258)** | 21 | 35 | 3 | 21.3 N |
| **PPO, training 3** + rule | **60 % (170)** | **82 % (232)** | 33 | 62 | 17 | 21.0 N |

"Rule": any part of the robot close to the person slows down (card 428). A sleeve that is still on counts in that column only, whatever the force; over 15 N in all: 17, 4, 7 and 21 people. Training 3 was finished later and met the same 300 people on the same machine, once; before it the script and training 1 did 10 of them again and gave the stored rows (`~/research/data/card446/same_as_before2.csv` on the Nano).

**Marks, fixed on card 446 before anybody was opened, for the two trainings there were, at 10 N:**

| | result | |
|---|---|---|
| 1 (judged). both trainings together at most 5 points behind the script (whole 95 % interval above −5) | +5.9 points, +0.3 to +11.4 | **met** |
| 2. training 1 alone, the same | +6.4 points, −0.3 to +13.0 (55 better, 37 worse, p = 0.08) | met |
| 3. the sleeve is on at the start for at least 90 % | 94 % (282 of 300) | met |

Intervals: 95 %, paired over people (t). p: exact sign test on the same people.

**All three trainings against the script** (no mark; the third was announced before the test as "reported whatever it does"):

| | at 10 N | at 15 N |
|---|---:|---:|
| training 1 | +6.4 (-0.3 to +13.0) | +2.5 (-1.1 to +6.1) |
| training 2 | +5.3 (-0.9 to +11.5) | -1.8 (-6.1 to +2.6) |
| **training 3** | **-13.5 (-21.2 to -5.8)** | **-11.0 (-16.3 to -5.7)** |
| **three together** | **-0.6 (-6.2 to +5.1)** | **-3.4 (-6.9 to +0.1)** |

- **Training 3:** more sleeves stay on (33) and more runs press over 10 N (79). At 10 N it is last or shares the last place with every posture and in every group of arm sizes. In its own training 91 % of the last runs were good (its log, `progress.jsonl` on `onboard`; the first two had 87 and 88 %), so that number did not warn us.
- The intervals are about other people. With three trainings nothing certain can be said about a fourth.

- **The first two together at 15 N, no mark:** +0.4 points, −3.1 to +3.8. No training alone is shown to be better than the script.
- **By the upper arm, good at 10 N, script / trainings 1, 2, 3:** under 34 cm 112 / 134, 129, 109 of 164; 34 to 38 cm 71 / 65, 67, 45 of 83; 38 cm and more 25 / 27, 27, 16 of 35. Looked at afterwards.
- **They fail on different people:** 279 of 282 are good for at least one of the four.
- **PPO is quicker:** half of its runs are over within about 6 s of simulated time, the script's within 44 s, by the same counter. The typical highest force of trainings 1 and 2 is that of the script (6.6 and 6.7 N, script 7.0 N), of training 3 it is higher (8.3 N).

## What changed since the first test

| | first test (597000 to 597299, body before the repair) | this one |
|---|---|---|
| sleeve on at the start | 188 of 300; 1 of 50 arms over 38 cm | 282 of 300 |
| script / PPO training 1 at 10 N | 86 / 82 % of 188 | 74 / 80 % of 282 |
| judged mark | missed (−3.7 points, −11.2 to +3.7) | met |

The two tests are on other people, another body and another start; their rates are not to be compared. In the first one most thick arms were left out.

## Differences between the methods

Same starts, same people told 2 cm wrong, same rule, same count. Not the same:

- **What they are told:** PPO is told how thick the arm is and feels the force of the cloth; the script looks at the shape of the cloth in more detail and at the place of the chest.
- **Grip:** PPO's fingers close on an edge within 8.5 cm of the hand, the script's within 5 cm of its finger tips.
- **Time:** PPO has 300 steps (30 s) in all, the script took up to 803.

## What this does not say

- That PPO is better than our script: the first two were ahead at 10 N, the third far behind; on average the three have no lead.
- What PPO can do on this body: all three networks learned on the body before the repair, with the old start. In sleeve on, learning on the repaired body helped (card 417); for sleeve off that is still to be tried.
- Moist skin, trembling or weak arms, another machine, one sleeve, no real robot.

Again: `ASSISTIVE_BODY=real ASSISTIVE_FRICTION=true python -m tools.compare.run --step 0.005 --task "sleeve off" --sizes real --start way --people 602000-602299 --methods "script, thick bodies|slow=0.03;rl=tools/compare/policies/sleeve_off_real_sizes_ppo0.npz|slow=0.03;rl=tools/compare/policies/sleeve_off_real_sizes_ppo1.npz|slow=0.03;rl=tools/compare/policies/sleeve_off_real_sizes_ppo2.npz|slow=0.03" --out rows.csv`. Rows: `tools/compare/results/ppo_off_real/`.

Recounted by Codex (gpt-6.3-astra) from the rows, first with two trainings, then with all three.

Signed: Claude (Anthropic), on Naveen's laptop
