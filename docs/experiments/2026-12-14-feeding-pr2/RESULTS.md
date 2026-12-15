# FeedingPR2 Cloud results

![FeedingPR2 using geometric control, delivering eight food pieces](feeding-pr2.gif)

Selected successful held-out episode (seed 130002), shown at 2× simulation speed with a brief end hold. The matched run delivered 8/8 pieces. The GIF is illustrative; the benchmark below includes failures. See the [full 200-step trace](feeding-pr2-demo.csv).

Across both matched held-out blocks, the geometric controller succeeded in 146/200 versus 79/200 for the uploaded PPO checkpoint. Mean episode peak contact force was 5.10 N versus 13.71 N. This is a simulator-state controller, not a learned policy.

## Primary: 100 new matched evaluation scenes

| Policy | Successes | Food eaten | Return | Episode peak, mean / p95 (N) | Paired success Δ (95% CI), pp |
|---|---:|---:|---:|---:|---:|
| Supplied PPO | 34/100 | 3.11 | 29.77 | 14.00 / 31.28 | +0 [+0, +0] |
| PPO + hold after six (chosen on dev) | 34/100 | 2.98 | 28.06 | 13.33 / 31.28 | +0 [+0, +0] |
| Geometric Jacobian control (no learning) | 77/100 | 6.17 | 87.98 | 4.93 / 14.79 | +43 [+31, +54] |
| PPO + contact cost, seed 723 | 45/100 | 3.73 | 43.01 | 13.30 / 28.33 | +11 [+1, +21] |
| PPO + contact cost, seed 724 | 45/100 | 3.82 | 44.12 | 12.83 / 24.44 | +11 [+1, +21] |
| PPO original reward, seed 723 | 34/100 | 2.91 | 25.27 | 13.15 / 26.24 | +0 [-8, +8] |
| PPO original reward, seed 724 | 43/100 | 3.63 | 39.68 | 13.76 / 27.93 | +9 [+1, +17] |

## Independent 100-scene replication of geometric control

On seeds 131000–131099, geometric control succeeded in 69/100 versus 45/100 for supplied PPO. Mean episode peaks were 5.26 N versus 13.41 N. Paired wins/losses: 41/17. Paired delta +24 pp (95% CI +10 to +38 pp).


The paired bootstrap intervals are descriptive and not corrected for multiple comparisons. The two continuation seeds share their starting checkpoint. All evaluations check finite values. The contact quantities are sampled simulator outputs, not physical safety limits.

## Screening: 36 development episodes

| Variant | Successes | Mean peak (N) | p95 peak (N) |
|---|---:|---:|---:|
| base | 10/36 | 11.05 | 27.53 |
| fast_far_slow_near | 10/36 | 13.64 | 28.60 |
| fast_near | 13/36 | 13.22 | 31.48 |
| slow_far | 9/36 | 12.17 | 24.63 |
| slow_near | 11/36 | 11.75 | 25.37 |
| stop | 10/36 | 10.51 | 27.53 |

Selected by the prewritten success/force rule: stop.
The direct geometric controller scored 24/36 on this dev block. Exploratory lift and small target-dither variants scored 23/36 and 24/36; neither was adopted. The direct controller was frozen before reading fresh results.

## PPO training time

Each continuation completed 64,800 interactions. CPU wall times below are elapsed per process on a shared cloud machine; candidates ran concurrently.

| Continuation | Extra interactions | Wall time |
|---|---:|---:|
| cost-723 | 64,800 | 615 s |
| cost-724 | 64,800 | 597 s |
| plain-723 | 64,800 | 612 s |
| plain-724 | 64,800 | 607 s |

At a preselected 21,600-step snapshot, PPO control scored 11/36 and 16/36 and PPO with the added contact cost scored 17/36 and 15/36 on development scenes. The table above compares final checkpoints only; the interim snapshot did not pick a winning checkpoint.

## Archive replay

On the archived 100 episode seeds, the supplied weights reproduced 42/100 on Dot Cloud versus the archived 42/100. 100/100 reset hashes matched, and 100/100 success labels matched. Replay is not treated as bitwise deterministic across stacks. Decision comparisons above use the same runtime and fresh matched seeds.

Runtime: Python 3.12.16, CPU PyTorch 2.15.0, Stable-Baselines3 2.9.2, MuJoCo 3.17.0. Source checkpoint SHA-256 546486c5f86bc1f3a3f0830b64340c0111d9f1bd3f74c314a962a2353088fbc9; VecNormalize SHA-256 f7857c196bdd41d5721883bef434f5a7ac46b30ec9eef85172fd962fa023753e.
