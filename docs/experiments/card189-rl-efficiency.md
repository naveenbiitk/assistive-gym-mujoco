# Assistive Gym: cloud RL efficiency and environment matrix

Dot Cloud CPU, MuJoCo 3.17.0, Stable-Baselines3 2.9.2. No laptop/Nano or remote write. Simulation only.

## Registry and smoke

Smoke means a single seeded reset and one zero-action step passed finite-value and observation-space checks (seed 189). It is not a full episode, training result, or validation of benchmark parity. Individual action/observation spaces, environment IDs, entry points, and timings are in environment-matrix.csv.

| Task | Jaco | PR2 | Baxter | Sawyer | Stretch | Panda | Human only | Success signal |
|---|---|---|---|---|---|---|---|---|
| ScratchItch | Pass; RL pilot | Pass | Pass | Pass | Pass | Pass | | ≥25 scratches |
| Feeding | Pass | Pass | Pass | Pass | Pass | Pass | | ≥75% food eaten |
| Drinking | Pass | Pass | Pass | Pass | Pass | Pass | | ≥75% water drunk |
| Feeding with controllable human | Pass | Pass | Pass | Pass | Pass | Pass | | ≥75% food eaten |
| Drinking with controllable human | Pass | Pass | Pass | Pass | Pass | Pass | | ≥75% water drunk |
| BedBathing | Pass | Pass | Pass | Pass | Pass | Pass | | ≥30% of points wiped |
| ArmManipulation | Pass | Pass | Pass | Pass | Not registered | Pass | | Sum of elbow–stomach and wrist–waist distances ≤0.7 m |
| Dressing | Pass | Pass | Pass | Pass | Pass | Pass | | ≥0.4 m sleeve progress |
| HumanTesting | | | | | | | Pass | Human-control diagnostic |

47 robot-task variants and one human-only diagnostic are registered. All 48 passed this smoke test. RL evaluation here is **ScratchItchJaco only**. Independent training rates are not available for the other cells. The PyBullet reference is separate and was not smoke-tested in this pass.

## What to borrow from published benchmarks

| Method | Benchmark evidence | Fit for this port |
|---|---|---|
| SAC | [Haarnoja et al., ICML 2018](https://proceedings.mlr.press/v80/haarnoja18b.html), off-policy continuous control | First replay baseline; measure successes per simulator step and per CPU minute, rather than assume sample efficiency. |
| TD3 | [Fujimoto et al., ICML 2018](https://proceedings.mlr.press/v80/fujimoto18a.html), continuous-control benchmarks | Next low-complexity off-policy control, with identical observations, actions and replay budget. |
| TQC | [Kuznetsov et al., ICML 2020](https://proceedings.mlr.press/v119/kuznetsov20a.html), MuJoCo continuous control | Try if critic overestimation is measurable; added critic computation makes it a second-line choice. |
| HER | [Andrychowicz et al., NeurIPS 2017](https://papers.nips.cc/paper_files/paper/2017/hash/453fadbd8a1a3af50a9df4df899537b5-Abstract.html), sparse goal-conditioned robotics | Better first fit for reach/arm subgoals. Scratch success depends on the history of moving contacts, not just reaching a different final point. |
| Demonstrations and staged control | [ManiSkill2 benchmark](https://arxiv.org/abs/2302.04659), manipulation and demonstration data | Use successful low-force simulated demonstrations to initialize the residual or replay. Do not infer transfer between tasks or real-world suitability. |
| Assistive reference | [Assistive Gym paper](https://arxiv.org/abs/1910.04700) | Keep task-specific thresholds; don't compare raw rewards across care tasks. Evaluate force and stability alongside success. |

These are method-selection references, not comparable success-rate baselines for ScratchItchJaco.

## Executed comparison

Same assisted action/observation definition for PPO, curriculum PPO and SAC; same raw environment reward and success threshold. Two train seeds (4, 5), same 50 new normal-reset evaluation seeds 100500–100549. SAC uses replay (one gradient step per four interactions after a 400-step warmup). PPO uses 400-step batches, five epochs. Curriculum fades a 65-step scripted prefix to zero, counts simulated prefix steps toward the cap, clears scratch credit, and never uses the prefix in evaluation.

| Method | Seed 4 | Seed 5 | Actual training simulator steps per run | Training wall time per run | Mean episode peak human force, seed 4 / 5 |
|---|---:|---:|---:|---:|---:|
| Scripted controller only | 2/50 | Same policy | 0 | n/a | 12.89 N |
| Assisted PPO | 3/50 | 2/50 | 8,000 | 21.7–23.7 s | 13.12 / 12.87 N |
| Curriculum PPO | 3/50 | 2/50 | 7,794 (6,800 learned + 994 prefix) | 20.1–21.5 s | 13.61 / 13.27 N |
| Assisted SAC | 4/50 | 2/50 | 8,000 | 34.1–34.9 s | 13.20 / 12.98 N |

No instability in these 350 evaluation episodes. Curriculum matched PPO's success at 2.6% fewer total simulator steps, with higher measured forces (largest episode peaks 42.4 and 42.1 N, versus PPO 31.5 and 32.7 N). SAC gained one success over PPO in only one seed and took approximately 1.5× as much training wall time under concurrent CPU execution. Neither result proves a replicated efficiency improvement. These are not #73-length runs.

## Next experiment and promotion rule

Keep assisted PPO as the compute-efficient baseline and SAC as the off-policy comparator. Next use a small batch of successful simulated scripted data to seed SAC replay, charging demonstration generation interactions against the budget. Retain the zero-residual controller as a control. Before promoting, replicate a gain over the controller and matched baseline on fresh seeds, report paired wins/losses, simulated peak force and instability, and compare wall time. Smoke-check Panda or Sawyer before broadening training. Cooperative human-control variants need a verified action/observation wrapper before reuse of single-agent baselines.

Run `python tools/assistive_env_matrix.py --smoke --out smoke.csv` and `python tools/card189_rl_efficiency.py --mode sac --seed 4 --out run/sac-s4` from the installed checkout. Other modes are teacher, ppo and curriculum. 14 focused tests passed. Data bundle includes the environment matrix, the protocol, per-episode results, training summaries, checkpoints, and patch.
