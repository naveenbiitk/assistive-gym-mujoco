# Card 189 partial diagnosis

The upstream seed-0 final policy evaluated in MuJoCo on seeds 100000–100099 achieved 5% success, 2.94 scratches per episode and mean return −58.79. Card 73 measured 34%, 23.34 and 100.36 for this policy in its own simulator. Both evaluations used deterministic actions and the policy's original observation normalization. The transfer loss precedes any retraining. Reset, observation and dynamics differences remain possible explanations.

Across the six native deterministic card 73 CSVs, 226 of 300 MuJoCo episodes and 38 of 300 upstream episodes had zero scratches. Restricting each simulator to episodes whose peak force on the person was 5–20 N, the means were 0.94 scratches (160 episodes) and 30.19 (227 episodes), respectively. This descriptive grouping does not match episodes on target contact or force at the target.

The ASUS worktree started at fd6c4f5. The focused reward and upstream-reference suites passed (14 tests). All six models and their six normalization files matched the card 73 SHA-256 manifest. The cross-evaluation used the Nano's original card 73 worktree and environments. The laptop editable training-extra installation was interrupted.

The run was stopped at the owner's request. The CSV named upstream-s0-in-mujoco is complete. The upstream trace and saved actions/reset observations are intermediate outputs from the per-step replay. No paired simulator result, causal conclusion or training recovery has been established.

## Reproduction

The cross-evaluation command in the original 10ab239 checkout was:

```sh
~/venvs/assistive-mj/bin/python ~/wt/card73-run2/tools/card73_run.py eval \
  --config ~/wt/card73-run2/configs/card73_ppo_scratchitch_jaco_mujoco.yaml \
  --model ~/class_demo/assistive-gym/runs/2026-12-10-card73-ppo/main/upstream-s0/model.zip \
  --out upstream-s0-in-mujoco.csv --episodes 100
```

For the component trace, run replay.py in a fresh output directory with the original upstream venv and arguments upstream, card73-run2 checkout path and upstream-s0 model path. Then run it there with the original MuJoCo venv and first argument mujoco. It checks the component sum against the actual step reward.
