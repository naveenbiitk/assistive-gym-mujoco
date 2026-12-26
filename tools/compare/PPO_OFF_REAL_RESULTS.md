# Learning by trial and error, sleeve off, real US body sizes (hub card 446)

**In short.** In simulation, of 282 new people with real US body sizes who had the sleeve on (300 were tried), PPO takes it off for 80 and 79 % (two trainings) at no more than 10 N, our script for thick bodies for 74 %. The marks fixed before are met: PPO is not behind the script. The two trainings together are 5.9 points ahead at 10 N, but the interval only just leaves out zero (+0.3 to +11.4). At 15 N no difference is shown (96 and 91 %, script 93 %).

MuJoCo 4.2.0, physics step 0.005 s, true friction, five robots, four arm postures, the robot told the person 2 cm wrong, largest force read at every physics step. Body: real US sizes, chest repaired by card 453 (`real, measured chest`). The new script `way` puts the sleeve on first (`--start way`), the same for every method.

## The test, once, 300 new people (602000 to 602299), Nano

The sleeve was on at the start for 282 of 300; the other 18 are left out for every method, as fixed before (11 of them have arms of 41 cm and more).

| of 282 | good, 10 N | good, 15 N | sleeve still on | off, 10 to 15 N | off, over 15 N | largest force |
|---|---:|---:|---:|---:|---:|---:|
| script for thick bodies + rule | 74 % (208) | 93 % (263) | 3 | 55 | 16 | 24.6 N |
| **PPO, training 1** + rule | **80 % (226)** | **96 % (270)** | 8 | 44 | 4 | 20.6 N |
| **PPO, training 2** + rule | **79 % (223)** | **91 % (258)** | 21 | 35 | 3 | 21.3 N |

"Rule": any part of the robot close to the person slows down (card 428). A sleeve that is still on counts in that column only, whatever the force; over 15 N in all: 17, 4 and 7 people.

**Marks, fixed on card 446 before anybody was opened, at 10 N:**

| | result | |
|---|---|---|
| 1 (judged). both trainings together at most 5 points behind the script (whole 95 % interval above −5) | +5.9 points, +0.3 to +11.4 | **met** |
| 2. training 1 alone, the same | +6.4 points, −0.3 to +13.0 (55 better, 37 worse, p = 0.08) | met |
| 3. the sleeve is on at the start for at least 90 % | 94 % (282 of 300) | met |

Intervals: 95 %, paired over people (t). p: exact sign test on the same people.

- **Training 2 alone:** +5.3 points, −0.9 to +11.5 (47 better, 32 worse, p = 0.11). So neither training alone is shown to be better than the script.
- **At 15 N, no mark:** both together +0.4 points, −3.1 to +3.8.
- **By the upper arm, good at 10 N, script / training 1 / training 2:** under 34 cm 112 / 134 / 129 of 164; 34 to 38 cm 71 / 65 / 67 of 83; 38 cm and more 25 / 27 / 27 of 35. The lead comes from the arms under 34 cm (both together +11.9 points, +4.7 to +19.1); this was looked at afterwards.
- **They fail on different people:** 274 of 282 are good for at least one of the three.
- **PPO is quicker:** half of its runs are over within about 6 s of simulated time, the script's within 44 s, by the same counter. The typical highest force is the same (6.6 and 6.7 N, script 7.0 N).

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

- That PPO is better than our script: at 10 N the lead of both together only just leaves out zero, neither training alone shows it, and at 15 N there is none.
- Both networks learned on the body before the repair, with the old start. A third training with the same recipe is still to come; it meets the same 300 people and is reported whatever it does.
- Moist skin, trembling or weak arms, another machine, one sleeve, no real robot.

Again: `ASSISTIVE_BODY=real ASSISTIVE_FRICTION=true python -m tools.compare.run --step 0.005 --task "sleeve off" --sizes real --start way --people 602000-602299 --methods "script, thick bodies|slow=0.03;rl=tools/compare/policies/sleeve_off_real_sizes_ppo0.npz|slow=0.03;rl=tools/compare/policies/sleeve_off_real_sizes_ppo1.npz|slow=0.03" --out rows.csv`. Rows: `tools/compare/results/ppo_off_real/`.

Recounted by Codex (gpt-6.3-astra) from the rows: holds, with one wrong number (11 instead of 12 thick arms) and the differences above to be named; both done.

Signed: Claude (Anthropic), on Naveen's laptop
