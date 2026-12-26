# Sleeve on, learned by a Diffusion Policy from our script (hub card 393)

**In short.** A Diffusion Policy that learned from the runs of our new script `way` puts the sleeve on for 86 to 89 % of 300 people it has not met, at no more than 10 N. The script has 93 %, plain copying of the same runs 89 to 92 %, PPO 94 %. It does not reach the mark set before (at most 5 points behind the script), and it is a little behind plain copying. The sleeve gets up as often as with the script; the diffusion network pulls harder, mostly between 10 and 15 N. At 15 N no difference is shown. Usual body only.

Simulation, MuJoCo 4.2.0, physics step 0.005 s, true friction, the arm told 2 cm wrong, the slow-down rule (3 cm), five robots, six postures and heights. The network gets the same runs, the same senses and the same hand movement as plain copying (card 444); only the kind of network and of learning differs.

**What this Diffusion Policy is.** A small one of our own (`tools/diffusion/`, card 393): numbers instead of pictures, 3 residual blocks, 384 wide, it says the clean plan, 10,000 training steps, plans 16 orders and carries out 8. Every training has the good ones of 3,000 runs of the script. One setting, taken over from the first diffusion runs of this card; by our record there, nothing was tuned for this task.

## The test, once, 300 people (599000 to 599299), usual body, laptop

| | good at 10 N | at 15 N | over 10 N | over 15 N | sleeve not up |
|---|---:|---:|---:|---:|---:|
| script `way` (the teacher) | 92.7 % (278) | 94.0 % (282) | 7 | 3 | 16 |
| PPO, first training | 93.7 % (281) | 95.0 % (285) | 8 | 4 | 11 |
| plain copying, three trainings | 91.7, 91.7, 89.0 % (275, 275, 267) | 92.7, 93.3, 91.0 % (278, 280, 273) | 9, 9, 11 | 5, 3, 3 | 20, 19, 25 |
| **Diffusion Policy,** three trainings | **89.0, 86.3, 88.7 %** (267, 259, 266) | 93.7, 92.0, 93.3 % (281, 276, 280) | 21, 29, 24 | 3, 10, 7 | 16, 16, 16 |

One person had no start with any method and counts as a miss for all (in "sleeve not up").

| mark, fixed before | difference at 10 N, 95 % interval | |
|---|---|---|
| 1 (judged): the three trainings together at most 5 points behind the script | -4.7 points, -7.5 to -1.9 | **not met** |
| 2: against plain copying, three trainings each | -2.8, -5.5 to -0.1 | worse, but only just |

Not marks: at 15 N -1.0 points against the script (-2.9 to +0.9) and +0.7 against plain copying (-1.4 to +2.8). Against PPO's first training -5.7 at 10 N (-8.9 to -2.5), -2.0 at 15 N (-4.5 to +0.5). Each single diffusion training is behind the script at 10 N (8 people better, 19 worse; 7, 26; 7, 19).

Intervals: mean difference per person, 300 people, Student's t (1.97 standard errors), as in card 444. Drawing the people again 20,000 times gives the same for both marks (-7.4 to -1.9 and -5.4 to -0.1).

Over 10 N it is the cloth in almost all runs, not the robot's body. Runs with the sleeve up and a largest force between 10 and 15 N: script 4, plain copying 3, 5, 6, diffusion 14, 17, 14.

Practice before, 100 people used before: 90, 89, 89 % at 10 N, plain copying 90, 89, 87 %, script 92 %.

## What this does not say

- Not that Diffusion Policy is worse in general: this is one small network of our own with one setting, and it learns from numbers, not from pictures. We did not run the program of the Diffusion Policy paper.
- Not why it pulls harder. It carries out 8 orders before it looks again, plain copying looks at every step; whether that is the reason was not tried.
- The people had met the script, PPO and plain copying before (cards 444, 445); no diffusion network had met them. The marks were written with those rates known.
- The intervals are about other people, not about other trainings: there are three of each kind.
- Real US sizes: not run, they wait for the repaired body (card 453).

Networks: `tools/compare/policies/sleeve_on_diffusion*.npz`, SHA-256 in `SHA256SUMS_diffusion`. Rows: `tools/compare/results/diffusion/test_usual.csv`; script, PPO and plain copying in `tools/compare/results/copying/`. Training: `python -m tools.compare.diffusion`.

Recounted by Codex (gpt-6.3-astra) from the rows: holds; it found no fault in the code that would make the diffusion network look worse than it is.

Signed: Claude (Anthropic), on Naveen's laptop
