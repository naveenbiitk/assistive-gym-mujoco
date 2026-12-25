# Sleeve on for people with real body sizes: learning by trial and error (card 417)

**In short.** On 300 new people as thick as US adults, a network that learned by itself on such bodies (PPO), with the rule that slows down any part of the robot close to the person, puts the sleeve on for 79 % with at most 10 N. Our script with the same rule reaches 61 %.
**The test that was fixed beforehand is passed only in one of its two marks, so not passed as a whole:** the network is clearly better than the script, but not proven better than the network that learned on thin arms only (75 %).

**A second test at a physics step that holds (0.005 instead of 0.01 s), 300 other new people, passed in all marks:** PPO 82 %, script with the rule 32 %, planned posture 37 % at 10 N. With the force read at every physics step instead of every 0.1 s, PPO has 78 %, the others the same (see *The finer step*). The network keeps its rate; script and planned posture, tuned at 0.01 s, lose half of theirs. So this says that the network copes with the finer step, not that learning beats every script: a script tuned at 0.005 s does not exist yet (card 434). See *The finer step*.

MuJoCo 4.2.0, true friction, real body shape, five robots, six postures and heights. Body sizes (`--sizes real`): arms and waist from the CDC's tables, one percentile for the whole person, legs estimated and necks from another source (`tools/thick_bodies/sizes.py`). Every method gets the arm 2 cm wrong, the sleeve and the force of the cloth. **One difference:** the network from real sizes is told how thick the upper arm is at every step; the script uses it only to choose its start and its path, and the network from thin arms does not get it.

## What it is

- **Before.** Our usual arms are thinner than those of 95 % of US adults. On real ones the script's sleeve does not get up on 111 of 300 people; mostly nobody is pressed, it stays below.
- **Changed.** The training of `PPO_RESULTS.md` again from zero, on bodies from the tables (upper arm mostly 25 to 43 cm round), with the slow-down rule on from the start and the thickness of the arm as a 63rd number. 996,352 steps, 3.4 hours on one mini PC. Each start is used six times, because finding one takes up to 90 s beside a thick person.

## The test, once, 300 new people (590000 to 590299), laptop

| method, all but the last with the rule at 3 cm | good, 10 N | good, 15 N | over 10 N | robot itself over 10 N | sleeve not up |
|---|---|---|---|---|---|
| **PPO from real sizes (judged)** | **79.0 % (237)** | **84.3 % (253)** | 29 | 5 | 44 |
| PPO from thin arms | 74.7 % (224) | 79.0 % (237) | 30 | 6 | 57 |
| script | 61.3 % (184) | 62.3 % (187) | 21 | 7 | 111 |
| planned posture (card 413, without the rule) | 67.0 % (201) | 67.7 % (203) | 25 | 7 | 92 |

**Marks, fixed on card 417 before anybody was opened, at 10 N, sign test on the same people:**

| PPO from real sizes against | better | worse | p | |
|---|---|---|---|---|
| script + rule | 70 | 17 | < 0.0001 | met |
| PPO from thin arms + rule | 33 | 20 | 0.10 | **not met** |

By the upper arm's size, good at 10 N:

| | under 30 cm (79) | 30 to 34 (94) | 34 to 38 (77) | 38 and more (50) |
|---|---|---|---|---|
| **PPO from real sizes** | 69 | 77 | **60** | **31** |
| PPO from thin arms | 74 | 81 | 51 | 18 |
| script | 65 | 65 | 43 | 11 |
| planned posture | 71 | 68 | 44 | 18 |

**Beside it, not judged:**
- At 15 N the network from real sizes is better than the one from thin arms: 28 against 12, p = 0.02.
- PPO from thin arms, which never saw a thick arm, is better than the script here: 59 against 19, p < 0.0001.
- The network from real sizes gains on arms of 34 cm and more (91 against 69 of 127) and loses a little on thinner ones (146 against 155 of 173). This was seen after the test and proves nothing by itself.

## Practice was kinder

On 200 used people (446000 to 446199, Nano) the same network had 88 % (176), PPO from thin arms 76 % (151), the script 68 % (135), the simple controller tuned for real sizes 35 % (35 of 100). On new people the network has 9 points less. The loss comes from small people (35 of 35, then 40 of 50) and from the two changed postures (54 of 65, then 67 of 100); the usual posture and the elbow that bends during the pull did not lose. Chance can make a part of it, and the training saw few different bodies: each start was used six times and each body twelve times. Practice ran on another machine than the test; whether that plays a part is being checked with 100 of the test's people on the Nano.

## The finer step: 0.005 s

At 0.01 s the sleeve is not computed finely enough on thick arms; from 0.005 to 0.0025 s nothing changes any more (card 423). So one more test at 0.005 s, on 300 other new people (593000 to 593299), once, laptop. Marks fixed on card 417 before: at 10 N better than the script with the rule, better than the planned posture (each p < 0.05), and good for at least 70 %. **All three are met.**

| real sizes, 0.005 s, 300 new people | good, 10 N | good, 15 N | over 10 N | sleeve not up | arm under 30 cm (74) | 30 to 34 (104) | 34 to 38 (71) | 38 and more (50) |
|---|---|---|---|---|---|---|---|---|
| **PPO from real sizes + rule (judged)** | **82.3 % (247)** | **85.0 % (255)** | 18 | 40 | 70 | 89 | 56 | 32 |
| PPO from thin arms + rule | 69.7 % (209) | 77.0 % (231) | 37 | 67 | 72 | 86 | 41 | 10 |
| planned posture | 37.3 % (112) | 37.7 % (113) | 20 | 185 | 46 | 45 | 19 | 2 |
| simple controller, tuned for real sizes, + rule | 32.7 % (98) | 36.0 % (108) | 129 | 186 | 48 | 40 | 9 | 1 |
| script + rule | 32.0 % (96) | 32.0 % (96) | 15 | 203 | 43 | 38 | 13 | 2 |

PPO from real sizes against script: 157 better, 6 worse; planned posture: 143, 8; PPO from thin arms: 46, 8 (p < 0.0001 each). One person (593237) had no starting posture and counts as a miss for all.

**The same people at both steps** (100 used people each, Nano), good at 10 N / 15 N:

| | 0.01 s | 0.005 s |
|---|---|---|
| Real sizes: PPO from real sizes + rule | 87 / 90 | 80 / 89 |
| planned posture | 68 / 70 | 36 / 36 |
| script + rule | 66 / 66 | 31 / 31 |
| **Usual thin arms:** PPO from thin arms + rule | 92 / 93 | 92 / 94 |
| planned posture | 91 / 91 | 67 / 67 |
| script (0.01 s: without the rule) | 85 / 85 | 68 / 68 |

**So the finer step matters on our usual body as well.** Script and planned posture are hardly ever too hard there; the sleeve stays below the shoulder (32 and 33 of 100).

**The largest force** in all these rows is read every 0.1 s, so a short peak between two readings is not seen. The same 900 runs of the second test, computed once more and read at every physics step (the runs are the same to the last millimetre, files `every_step_593*.csv`):

| real sizes, 0.005 s, 300 people | 10 N, read every 0.1 s | 10 N, read at every step | 15 N, read every 0.1 s | 15 N, read at every step |
|---|---|---|---|---|
| PPO from real sizes + rule | 82.3 % (247) | **77.7 % (233)** | 85.0 % (255) | **84.7 % (254)** |
| planned posture | 37.3 % (112) | 37.0 % (111) | 37.7 % (113) | 37.7 % (113) |
| script + rule | 32.0 % (96) | 32.0 % (96) | 32.0 % (96) | 32.0 % (96) |

So 14 good runs of PPO press harder than 10 N for a moment, one harder than 15 N. All three marks hold with the finer reading too: PPO better than the script (144 people against 7) and than the planned posture (131 against 9), and over 70 %. The numbers read at every step are the ones to quote; the final test reads that way for all methods.

## When the arm's place is told wrong

Every method is told the arm's place 2 cm wrong as a rule. Here 0, 2, 4 and 6 cm, in a direction drawn for each person, the same people each time: 100 used people (446000 to 446099), real sizes, 0.005 s, force read at every physics step, Nano. Practice, not a test.

| good at 10 N / 15 N, % | 0 cm | 2 cm | 4 cm | 6 cm |
|---|---|---|---|---|
| **PPO from real sizes + rule** | **84 / 85** | **79 / 86** | **63 / 77** | **35 / 48** |
| planned posture | 34 / 35 | 35 / 35 | 27 / 30 | 15 / 16 |
| script + rule | 31 / 31 | 31 / 31 | 24 / 27 | 14 / 15 |

- **2 cm costs PPO nothing that can be shown** (10 N: 6 people lost, 1 gained, p = 0.13). **4 cm costs 21 people at 10 N** (none gained, p < 0.0001) and 8 at 15 N; 6 cm costs more than half.
- PPO stays ahead of the script and the planned posture at every error (p < 0.001 each), but over 15 N it presses 7, 6, 11 and 22 of 100; the script 1, 1, 1 and 9.
- So whoever measures the arm on a real robot has to do it to about 2 cm. The network was trained with errors of 2 cm only; whether training with larger ones helps is not known.

## What this does not say

- That learning beats scripts in general. The script and the planned posture were made at the coarse step.

- One training. Two repeats from other random starts are queued.
- On our usual thin arms this network is weaker than the ones trained there: 87 % (260 of 300 used people) against 92, 93 and 89 %.
- On arms of 38 cm and more it still fails for 19 of 50.
- One simulator, one sleeve, no real robot.

Again: `python tools/friction/friction.py cone=1,impratio=100 tools.compare.run --task "sleeve on" --sizes real --people 590000-590299 --methods "rl=tools/compare/policies/sleeve_on_real_sizes_ppo0.npz|slow=0.03;script|on=0|sway=0|slow=0.03;rl=tools/compare/policies/sleeve_on_ppo0.npz|slow=0.03;posture=plan" --out rows.csv`. Rows: `tools/compare/results/ppo_real/`.

Checked by Codex (gpt-6.3-astra): the first test from the rows and the code, holds with limits, no wrong count, two sentences were too strong and are repaired; the test at 0.005 s from the rows, all marks met, no wrong count, "PPO beats scripts" must not be claimed.

Signed: Claude (Anthropic), on Naveen's laptop
