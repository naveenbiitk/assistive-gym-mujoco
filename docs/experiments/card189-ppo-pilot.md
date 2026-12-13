# ScratchItchJaco PPO improvement pilot

Dot Cloud CPU, MuJoCo 3.17.0 / Stable-Baselines3 2.9.2, base fd6c4f5 plus the cloud trace commit. No change to the simulator, task reward, 200-step horizon, or 25-scratch success threshold.

## Design

- **Original-action PPO:** the unmodified task through the common pilot trainer.
- **Scripted:** a task-space approach and oscillating scratch stroke, using the MuJoCo Jacobian and simulator state. No learning.
- **Assisted PPO:** three bounded task-space adjustments learned on top of the same controller. It has privileged state and new observations, so it is not a drop-in observation-only policy.
- Both PPO variants use two seeds at matched steps per round, n_steps=400, batch_size=100, five epochs, 64×64 MLP, and Adam learning rate 3e-4. This is not a replication of the 5M-step #73 trainer or its normalization.
- Controller choice used only development seeds 100100–100111. Round 1 evaluated seeds 100200–100229; Round 2 evaluated fresh seeds 100300–100349. The per-round paired comparisons are valid; successive rounds change both controller and budget, so don't infer a training curve by comparing them.
- Preserve the force outcome as well as success. Episode peak means/maximums here are simulated total force on the person, not clinical limits.

## Reproduction

Install `.[mujoco,train]` into a fresh venv. Run `tools/card189_ppo_pilot.py` from a path that can import the installed repo. The output directory must exist and each output path must be new. Use separate files, e.g.:

```sh
python tools/card189_ppo_pilot.py --mode assist --period 12 --amplitude .027 \
  --gain .95 --triangle --fixed-press --steps 16000 --train-seed 2 \
  --eval-start 100300 --eval-count 50 --out result/round2-assist-s2.csv
```

Replace mode with `original` for baseline (controller flags have no effect), or `teacher` and omit training flags for the zero-residual control. Round 1 used period 30, amplitude .024, default gain .42 and fixed press, PPO seeds 0/1, 8000 steps. Round 2 used PPO seeds 2/3. The report command requires teacher CSV first and validates that episode keys and success criteria match. Raw CSVs, summaries and checkpoints are packaged separately.

## Results

| Round | Method | Train seed | Success | Mean scratches | Mean episode peak force |
|---|---|---:|---:|---:|---:|
| 1 | Original-action PPO | 0 | 0/30 | 0.13 | 9.82 N |
| 1 | Original-action PPO | 1 | 0/30 | 0.03 | 3.16 N |
| 1 | Scripted | n/a | 0/30 | 5.50 | 10.84 N |
| 1 | Assisted PPO | 0 | 0/30 | 5.67 | 10.14 N |
| 1 | Assisted PPO | 1 | 0/30 | 5.80 | 10.31 N |
| 2 | Original-action PPO | 2 | 0/50 | 0.16 | 12.22 N |
| 2 | Original-action PPO | 3 | 0/50 | 0.00 | 6.37 N |
| 2 | Scripted | n/a | 9/50 | 10.78 | 12.71 N |
| 2 | Assisted PPO | 2 | 9/50 | 11.60 | 12.19 N |
| 2 | Assisted PPO | 3 | 10/50 | 11.48 | 12.86 N |

In Round 2, the scripted controller accounts for most of the success increase over the matched short-budget original-action baseline. Relative to the teacher on paired seeds, seed 2 gained two successes and lost two; seed 3 gained two and lost one. This is not evidence of a reliable added PPO success advantage. Better scratch counts or return don't substitute for the threshold outcome.

For the checkpoint readback, replace `--steps 16000 --train-seed 2` with `--model result/round2-assist-s2.model.zip`, and change the eval range to 100400 through 100499.

## Independent checkpoint readback

| Method | Train seed | Success | Mean scratches | Mean completed-episode peak | Unstable |
|---|---:|---:|---:|---:|---:|
| Original-action PPO | 2 | 0/100 | 0.03 | 11.32 N | 0 |
| Original-action PPO | 3 | 0/100 | 0.01 | 6.06 N | 0 |
| Scripted | n/a | 9/100 | 10.45 | 12.03 N | 1 |
| Assisted PPO | 2 | 8/100 | 10.69 | 12.32 N | 0 |
| Assisted PPO | 3 | 10/100 | 10.81 | 12.29 N | 1 |

The first readback encountered MuJoCo instability before the CSV could be completed. The evaluator was corrected and the same seeds/checkpoints were rerun: each unstable episode stays in the denominator, earns zero scratch credit, and contributes no partial force or return measurement. There was no retuning or retraining. Maximum completed episode peaks were 37.31 N, 24.16 N, 30.98 N, 34.37 N and 26.52 N respectively, in row order. Teacher and residual seed 3 each had an unstable rollout; the metrics are not a safety validation.

The controlled assistance improved the held-out success rate over the short-budget joint-action PPO baseline; the residual learner did not reliably beat its scripted controller. No claim is made about the root cause of #73, generalization to other robot/task pairs, or real-world use. A next experiment would train on simulated resets closer to the task target early in training, remove the extra help over time, and test on the unchanged original reset distribution against both the teacher and original-action PPO. Keep fresh evaluation seeds and count instabilities as failures.

Verification: 12 focused tests passed (gate semantics, contact handling, raw reward preservation, deterministic zero residual, paired report validation and instability accounting). All four saved round-2 checkpoints were independently reloaded in Dot Cloud.
