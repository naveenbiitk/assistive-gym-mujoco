# Sleeve on, real US body sizes: plain copying and Diffusion Policy (hub cards 444 and 393)

**In short.** On 300 people with real US body sizes, networks that copy our script `way` put the sleeve on a little less often than the script itself: 62, 63 and 66 % (plain copying) and 64, 62 and 65 % (Diffusion Policy) at no more than 10 N, the script 67 %. Both are about 15 points behind PPO (79 %), which learned by trial and error. At 15 N Diffusion Policy is ahead of plain copying (77 to 81 % against 70 to 73 %).

Simulation, MuJoCo 4.2.0, physics step 0.005 s, true friction, laptop. Body: real US sizes with the chest repaired by card 453 (`real, measured chest`). Five robots, six postures and heights, the arm told 2 cm wrong, all networks with the slow-down rule (3 cm). No marks: for real sizes only differences with intervals are given, because the usual body decides the main questions (Naveen, 24 December). What is compared was fixed on card 444 before any of the six networks met these people.

## 300 people (599000 to 599299), once

| | good at 10 N | at 15 N | sleeve not up | up, 10 to 15 N | up, over 15 N |
|---|---:|---:|---:|---:|---:|
| script `way` (the teacher) | 67.0 % (201) | 76.7 % (230) | 66 | 29 | 4 |
| script of the plan, `way\|turns=2\|straighter=1` | 68.7 % (206) | 77.0 % (231) | 65 | 25 | 4 |
| PPO, first training (body before the repair) | 78.7 % (236) | 89.3 % (268) | 24 | 32 | 8 |
| **plain copying,** three trainings | **62.3, 62.7, 65.7 %** (187, 188, 197) | 70.3, 70.0, 73.3 % (211, 210, 220) | 84, 84, 77 | 24, 22, 23 | 5, 6, 3 |
| **Diffusion Policy,** three trainings | **63.7, 62.0, 65.0 %** (191, 186, 195) | 77.3, 77.7, 80.7 % (232, 233, 242) | 57, 58, 52 | 41, 47, 47 | 11, 9, 6 |

The first three rows are from the test of card 445 on the same people, machine and body. Before the test `way` met 8 of them again, with the same outcome and the same forces for all eight.

**The comparisons fixed before,** three trainings together (mean per person), points, 95 % interval over people:

| | at 10 N | at 15 N |
|---|---:|---:|
| plain copying against `way` | -3.4 (-6.2 to -0.7) | -5.4 (-8.3 to -2.5) |
| Diffusion Policy against `way` | -3.4 (-6.8 to -0.1) | +1.9 (-1.0 to +4.8) |
| Diffusion Policy against plain copying | 0.0 (-3.0 to +3.0) | +7.3 (+4.3 to +10.4) |
| plain copying against PPO | -15.1 (-20.5 to -9.7) | -18.1 (-23.1 to -13.1) |
| Diffusion Policy against PPO | -15.1 (-20.4 to -9.8) | -10.8 (-15.4 to -6.2) |

These are ten looks at the same 300 people, and the intervals are not widened for that. The two at 10 N against `way` only just leave out 0 and would not hold if they were; the ones against PPO, and Diffusion Policy against copying at 15 N, are clear.

## By the upper arm (looked at afterwards), good at 10 / 15 N, trainings together

| upper arm | people | `way` | plain copying | Diffusion Policy | PPO |
|---|---:|---:|---:|---:|---:|
| under 30 cm | 82 | 90 / 91 % | 87 / 87 % | 88 / 91 % | 83 / 90 % |
| 30 to 34 cm | 86 | 73 / 79 % | 72 / 76 % | 72 / 83 % | 86 / 90 % |
| 34 to 38 cm | 72 | 62 / 79 % | 59 / 70 % | 62 / 81 % | 82 / 94 % |
| 38 cm and more | 60 | 32 / 50 % | 26 / 43 % | 19 / 53 % | 58 / 82 % |

The script and both ways of copying it do worse the thicker the arm is. At 10 N PPO is ahead of both copies in every group from 30 cm on, and not under 30 cm.

## What this does not say

- Not that copying is worse than learning by trial and error in general. The methods differ in more than the way of learning: copying had 3,000 runs of one script, of which only the good ones counted, PPO about 1 million moments with a reward; Diffusion Policy has another network than the other two; and of PPO only one training stands here. Why the copies are weak on thick arms was not looked into.
- It is not a fully fresh test: `way`, the script of the plan and PPO had met these people before (card 445), and their rates were known when the comparisons were written. The six networks had not met them.
- PPO here learned on the body **before** the repair. Three new trainings on the repaired body are better on the same people, 84, 88 and 85 % (`PPO_REPAIRED_BODY_RESULTS.md`), so the distance to PPO is larger than here.
- The networks learned from `way`, not from the script that now stands in the plan of the final test; at 10 N seven people come out differently with the two, six better and one worse with the script of the plan.
- The intervals are about other people, not about other trainings: there are three of each kind. Our Diffusion Policy is a small network of our own (card 393), not the one of the paper by Chi and others.
- "Not up": the middle of the sleeve ends below 60 % of the upper arm, whatever the force. With the good ones at 10 N the three columns add up to 300.

Recounted by Codex (gpt-6.3-astra) from the rows: holds, with the wording changed as it asked.

Practice before (100 people used, 446000 to 446099): `way` 65 / 74 %, plain copying 65, 61, 61 / 71, 67, 68 %, Diffusion Policy 63, 63, 65 / 80, 73, 81 %.

Again: `ASSISTIVE_BODY=real ASSISTIVE_FRICTION=true python -m tools.compare.run --step 0.005 --sizes real --task "sleeve on" --people 599000-599299 --methods "copy=tools/compare/policies/sleeve_on_real_sizes_copied0.npz|slow=0.03;diffusion=tools/compare/policies/sleeve_on_real_sizes_diffusion0.npz|slow=0.03" --out rows.csv`, and so on for 1 and 2. Networks: SHA-256 in `policies/SHA256SUMS_real_sizes_copying`. Rows: `tools/compare/results/copying_real/`; those of the scripts and PPO: test of card 445.

Signed: Claude (Anthropic), on Naveen's laptop
