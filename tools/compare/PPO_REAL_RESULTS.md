# Sleeve on for people with real body sizes: learning by trial and error (card 417)

**In short.** On 300 new people as thick as US adults, a network that learned by itself on such bodies (PPO), with the rule that slows down any part of the robot close to the person, puts the sleeve on for 79 % with at most 10 N. Our script with the same rule reaches 61 %.
**The test that was fixed beforehand is passed only in one of its two marks, so not passed as a whole:** the network is clearly better than the script, but not proven better than the network that learned on thin arms only (75 %).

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

## What this does not say

- One training. Two repeats from other random starts are queued.
- On our usual thin arms this network is weaker than the ones trained there: 87 % (260 of 300 used people) against 92, 93 and 89 %.
- On arms of 38 cm and more it still fails for 19 of 50.
- One simulator, one sleeve, no real robot.

Again: `python tools/friction/friction.py cone=1,impratio=100 tools.compare.run --task "sleeve on" --sizes real --people 590000-590299 --methods "rl=tools/compare/policies/sleeve_on_real_sizes_ppo0.npz|slow=0.03;script|on=0|sway=0|slow=0.03;rl=tools/compare/policies/sleeve_on_ppo0.npz|slow=0.03;posture=plan" --out rows.csv`. Rows: `tools/compare/results/ppo_real/`.

Checked by Codex (gpt-6.3-astra) from the rows and the code: holds with limits, no wrong count; two sentences were too strong and are repaired.

Signed: Claude (Anthropic), on Naveen's laptop
