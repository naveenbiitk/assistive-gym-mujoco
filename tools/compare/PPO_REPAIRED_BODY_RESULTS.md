# Sleeve on, real US body sizes: PPO trained on the repaired body (hub card 417)

**In short.** On 300 people with real US body sizes the three new PPO trainings put the sleeve on for 84, 88 and 85 % at no more than 10 N, our script for 69 %, the PPO trainings from before the body was repaired for 79, 71 and 79 %. At 15 N it is 93, 92 and 92 %, the script 77 %.

Simulation, MuJoCo 4.2.0, physics step 0.005 s, true friction, laptop. Body: real US sizes with the chest repaired by card 453 (`real, measured chest`). Five robots, six postures and heights, the arm told 2 cm wrong, everything with the slow-down rule (3 cm). No marks: for real sizes only differences with intervals are given, because the usual body decides the main questions (Naveen, 24 December). What is compared was fixed on card 417 before any of the new networks met these people.

- **Problem before.** The PPO networks for real sizes had learned on a body whose thick arms were pressed into its own chest (card 453).
- **What changed.** Only the body in the training. Same recipe from zero, about 1 million steps (the state at 996,352), seeds 0, 1 and 2. No training or step was chosen by its result.

## 300 people (599000 to 599299), once

| | good at 10 N | at 15 N | sleeve not up | up, 10 to 15 N | up, over 15 N | largest force |
|---|---:|---:|---:|---:|---:|---:|
| script of the plan, `way\|turns=2\|straighter=1` | 68.7 % (206) | 77.0 % (231) | 65 | 25 | 4 | 53 N |
| script `way` | 67.0 % (201) | 76.7 % (230) | 66 | 29 | 4 | 53 N |
| PPO, body before the repair, three trainings | 78.7, 71.3, 78.7 % (236, 214, 236) | 89.3, 85.3, 90.3 % (268, 256, 271) | 24, 29, 16 | 32, 42, 35 | 8, 15, 13 | 26, 73, 47 N |
| **PPO, repaired body, three trainings** | **84.3, 87.7, 85.3 %** (253, 263, 256) | **92.7, 92.0, 92.0 %** (278, 276, 276) | 17, 19, 16 | 25, 13, 20 | 5, 5, 8 | 52, 45, 86 N |

The two scripts and the first old training are from the test of card 445 on the same people, machine and body.

**The comparisons fixed before,** three trainings together (mean per person), points, 95 % interval over people:

| new PPO against | at 10 N | at 15 N |
|---|---:|---:|
| script of the plan | +17.1 (+12.1 to +22.1) | +15.2 (+10.6 to +19.9) |
| PPO from before the repair | +9.6 (+6.6 to +12.5) | +3.9 (+1.8 to +6.0) |
| plain copying of `way` (card 444) | +22.2 (+17.5 to +27.0) | +21.0 (+16.4 to +25.6) |
| Diffusion Policy from `way` (card 393) | +22.2 (+17.9 to +26.5) | +13.7 (+9.7 to +17.6) |

The first training alone, the one that stands in the draft plan of the final test, is ahead of the script by 15.7 points at 10 N (+10.0 to +21.3) and 15.7 at 15 N (+10.8 to +20.6). At 10 N 64 people are done well only by it and 17 only by the script, at 15 N 55 and 8.

## By the upper arm (looked at afterwards), good at 10 / 15 N, trainings together

| upper arm | people | script of the plan | PPO before the repair | **PPO, repaired body** |
|---|---:|---:|---:|---:|
| under 30 cm | 82 | 90 / 91 % | 83 / 89 % | 89 / 93 % |
| 30 to 34 cm | 86 | 73 / 79 % | 85 / 90 % | 89 / 92 % |
| 34 to 38 cm | 72 | 67 / 82 % | 78 / 92 % | 90 / 93 % |
| 38 cm and more | 60 | 35 / 48 % | 52 / 81 % | **71 / 90 %** |

At 10 N the gain over the script grows with the arm; under 30 cm there is none (89.4 against 90.2 %). The thickest arms gain most and stay the weakest group.

## What this does not say

- **The two do not use the same knowledge.** Both are told how thick the upper arm is, but the script uses it only to choose its start and its path, PPO at every step. PPO also gets which robot it is, the time, how everything moved last and what it did last. So part of the gain may be this knowledge and not the learning.
- **Large forces still happen, as often as with the script.** Over 15 N, whether the sleeve is up or not: 8, 7 and 15 of 300 people with the new PPO, 9 with the script (14, 26 and 17 with the old PPO). Four people get more than 15 N from each of the three new networks although the sleeve is up:

  | person | robot | new PPO, three trainings | script of the plan |
  |---|---|---:|---:|
  | 599085 | Baxter | 46, 45, 86 N, the robot itself presses | 13 N, sleeve up |
  | 599170 | Baxter | 52, 19, 28 N, the first by the robot itself | 53 N, the robot itself, sleeve not up |
  | 599096 | Jaco | 20, 19, 18 N, the robot itself | 19 N, the robot itself |
  | 599280 | Baxter | 17, 16, 21 N, the cloth | 26 N, the cloth |

  Why was not looked into. The simulated arm does not give way.
- The people are not fully fresh: the scripts and the first old training had met them (card 445), and their rates were known when the comparisons were written. The new networks had not met them.
- The intervals (t, 299 degrees of freedom) are about other people, not about other trainings; there are three of each kind. They are not widened for the number of comparisons, but none of the lower ends is near 0 except that against the old trainings at 15 N.
- Dry skin only (friction 0.39), one sleeve, simulation only.
- "Not up": the middle of the sleeve ends below 60 % of the upper arm, whatever the force. With the good ones at 10 N the three columns add up to 300.

Practice before (100 people used, 446000 to 446099): 83, 89, 86 % at 10 N, 91, 94, 92 % at 15 N.

Again: `ASSISTIVE_BODY=real ASSISTIVE_FRICTION=true python -m tools.compare.run --step 0.005 --sizes real --task "sleeve on" --people 599000-599299 --methods "rl=tools/compare/policies/sleeve_on_repaired_body_ppo0.npz|slow=0.03" --out rows.csv`, and so on for 1 and 2. Networks: SHA-256 in `policies/SHA256SUMS_repaired_body`. Rows: `tools/compare/results/ppo_repaired/`; those of the scripts and the first old training: `results/by_way/straighter/test_real_repaired_body.csv`; the copies: `results/copying_real/`.

Recounted by Codex (gpt-6.3-astra) from the rows: holds, with the changes it asked for.

Signed: Claude (Anthropic), on Naveen's laptop
