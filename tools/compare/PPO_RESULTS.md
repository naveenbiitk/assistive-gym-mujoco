# Learning by trial and error, sleeve on (cards 400, 422, 428)

**In short.** A network that learned by itself (PPO), with the rule that slows down any part of the robot close to the person, puts the sleeve on for 94 % of 900 new people with at most 10 N. The script with the same rule reaches 89 %, a planned posture of the robot's arm 93 %.
**The test that was fixed beforehand is not passed:** the judged version is clearly better than PPO without the rule, but not proven better than the planned posture.

MuJoCo 4.2.0, true friction, tube body with the usual thin arms, five robots, six postures and sizes. Every method gets the same senses: the arm 2 cm wrong, the sleeve, the force of the cloth.

## What it is

- **Before.** PPO alone pressed 54 of 900 people with more than 10 N, 46 of them with the robot's own arm.
- **Changed.** Nothing in the network. A part of the robot closer than 8 cm comes closer only slowly and not closer than a limit (`tools/dressing_path/damper.py`).
- **The network.** Three layers, 62 numbers in, three out: where the hand goes, up to 6 cm ahead, ten times a second. 996,352 steps, 2.4 hours on one mini PC (the repeats; the first training was slower). Nobody showed it anything. Files with their SHA-256: `tools/compare/policies/`.

## The test, once, 900 new people (559000 to 559899), laptop

| method | good, 10 N | good, 15 N | over 10 N | robot itself over 10 N | sleeve not up |
|---|---|---|---|---|---|
| PPO + rule, 3 cm (not judged) | **94.4 % (850)** | **95.1 % (856)** | 9 | 2 | 42 |
| **PPO + rule, 1.5 cm (judged)** | 93.7 % (843) | 94.1 % (847) | 21 | 15 | 38 |
| planned posture (card 413) | 92.7 % (834) | 93.0 % (837) | 16 | 4 | 59 |
| PPO alone | 90.3 % (813) | 91.1 % (820) | 54 | 46 | 37 |
| script + rule, 3 cm (card 428) | 89.3 % (804) | 90.0 % (810) | 23 | 7 | 83 |
| script | 85.9 % (773) | 86.2 % (776) | 78 | 65 | 74 |

One person (559487) has no start for any method: not good for all, and in none of the last three columns.
"Script" is the simpler script chosen on card 389, `script|on=0|sway=0`: without the longer pull at the end and without swaying.

**Marks, fixed on card 422 before anybody was opened:** at 10 N the judged method has to be better than PPO alone and better than the planned posture, each with p < 0.05 (sign test on the same people).

| judged method against | better | worse | p | |
|---|---|---|---|---|
| PPO alone | 30 | 0 | < 0.0001 | met |
| planned posture | 44 | 35 | 0.37 | **not met** |

**Beside it, not judged** (six methods make 15 pairs, so a single p near 0.05 says little here):

| | better | worse | p |
|---|---|---|---|
| PPO + rule 3 cm against script + rule | 64 | 18 | < 0.0001 |
| PPO + rule 3 cm against PPO alone | 40 | 3 | < 0.0001 |
| PPO + rule 3 cm against planned posture, 10 N | 42 | 26 | 0.07 |
| the same, 15 N | 42 | 23 | 0.02 |
| PPO + rule 3 cm against PPO + rule 1.5 cm | 14 | 7 | 0.19 |
| script + rule against script | 33 | 2 | < 0.0001 |

- **The two PPO rows differ in more than the distance:** with 3 cm the rule also holds the robot's hand back, in the judged version only the links behind it.
- **For the final comparison** PPO goes in with 3 cm: the same rule as the script, one number less, and no difference to the judged version is proven. This row was picked after seeing the test, so its 94 % is a first look. Whether it beats the planned posture has to be shown there, on fresh people.
- **They fail on different people.** Only 24 people are missed by both PPO + rule 3 cm (50) and the planned posture (66). PPO is weak on raised arms (87 against 96 %), the planned posture when the elbow bends during the pull (86 against 98 %). Putting the two together was tried on card 422 and did not help: 3 better, 3 worse of 300.

## Three trainings: is one of them just lucky?

300 practice people (441000 to 441149, 446150 to 446299), Nano, only the start of the random numbers differs.

| training | alone, 10 / 15 N | with the rule, 3 cm, 10 / 15 N | better / worse with the rule, 10 N | over 10 N |
|---|---|---|---|---|
| first (used above) | 273 / 276 | 277 / 280 | 9 / 5 | 17, then 4 |
| repeat 1 | 268 / 270 | 278 / 281 | 14 / 4 | 23, then 5 |
| repeat 2 | 262 / 267 | 268 / 275 | 12 / 6 | 26, then 12 |

- Alone 87 to 91 %, with the rule 89 to 93 %. The script without the rule has 86 % (258) on the same people.
- **The test above used the first training, the best of the three when alone.** An average training is about 1 point lower with the rule (91 % against 92 % on these 300).
- **In the first training the state was chosen, too:** it ran to 2 million steps, and of the four states at 0.5, 1, 1.5 and 2 million the best at 10 N on these 300 people was kept (261, 276, 274, 275 good, with the older senses). In the repeats nothing was chosen. The 900 people of the test had no part in it.
- SAC, the second method the card asked for, was not run.

## What this does not say

- **Thin arms only.** Our usual arms are thinner than those of 95 % of US adults. A training on real sizes runs on card 417.
- The rule gets the person's shape in the place where the robot is told the person is; on a real robot that shape has to come from a camera.
- In training the network felt the force of the robot's own arm too, in use only the cloth, as every other method. How far the sleeve is up is read from the real arm, for every method alike.
- One simulator, one sleeve, no real robot.

Again: `python tools/friction/friction.py cone=1,impratio=100 tools.compare.run --task "sleeve on" --people 559000-559899 --methods "rl=tools/compare/policies/sleeve_on_ppo0.npz|slow=0.03;script|on=0|sway=0|slow=0.03" --out rows.csv`. Rows: `tools/compare/results/ppo/`.

Checked by Codex (gpt-6.3-astra) from the rows and the code: holds with limits; the last three columns were one too high and are repaired.

Signed: Claude (Anthropic), on Naveen's laptop
