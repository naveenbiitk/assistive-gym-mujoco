# #189: scratch reward diagnostic

Baseline: card #73; port checkout fd6c4f5. This branch adds instrumentation only.

## Hypotheses and interpretation (before the simulator probe)

1. Contact definition: with the exact same MuJoCo trajectory, compare the port's midpoint against the contact point on the human geom. If contact eligibility, accumulated target force, or scratch awards differ, point semantics are consequential on those trajectories. If no gates or awards differ in contact-rich traces, prioritize other differences. A trace without target-relevant contacts cannot falsify this.
2. Reset, actions, and motion: compare starting target and tool pose, observation ordering, then reward components and contact candidates under externally recorded actions. Same seed alone does not align physical starts. If divergence starts before contact, changing the scratch gate cannot explain that early divergence. Card #84's aligned-reset and touch traces are a better follow-up than independent same-seed resets.
3. Policy transfer: reproduce one same-engine baseline before crossing all six models, using each model's own frozen VecNormalize statistics. Compare raw rewards and scratch counts. If original policies work in the port, the port permits the task under transferred policies; if not, this by itself cannot identify observation mapping, dynamics, or reward as the cause.
4. No dynamics change or PPO sweep until the comparison identifies a relevant difference. The shadow gate never feeds back into learning.

Run the MuJoCo trace from the clone, with the checkout installed via the mujoco extra:

```sh
python tools/card189_trace.py --engine mujoco --seeds 100000 100001 100002 --out /tmp/card189-mujoco.jsonl
```

Pass the same (T, 7) NumPy file via `--actions` to both engines to replay an external segmented stream. To run the original engine, invoke this script by absolute path from outside the clone in the original card #73 PyBullet venv, with `--engine upstream`. It requires original fb799c3, the legacy Gym adapter, and the same patched PyBullet; the bundled legacy implementation is not treated as that baseline.

The JSONL includes reset observations and target, chronological contact candidates with eligibility, actual reward components, and a separate human-side counterfactual. Upstream preferences are recovered as the residual of the returned reward. The output path must be new.

## Verified in Dot Cloud

MuJoCo 3.17.0 on CPU. Reused card #73's exact port commit (shared by the public fork and the private repository). No simulator or reward behavior was changed.

| Probe | Episodes | Control steps with a tool/human contact | Midpoint / human-side scratch awards | Midpoint / human-side successes |
|---|---:|---:|---:|---:|
| Common random stream | 20 | 0 | 0 / 0 | 0 / 0 |
| Scripted approach/slide, seeds 100000–100019 | 20 | 2,756 | 128 / 128 | 0 / 0 |
| Scripted approach/slide, seeds 100020–100099 | 80 | 11,217 | 363 / 363 | 1 / 1 |

The scripted probe changed candidate selection on 10 of 20,000 steps and individual scratch gates on 38 steps. It did not change whether the total target force was below 10 N. Three episodes differed in scratch count, but total awards and success counts did not change. This bounds the observed effect on these scripted trajectories, not the effect of changing the reward during PPO or on other trajectories.

Replaying the two available original-policy action arrays saved at private commit `9b01a00` yielded no target contacts in MuJoCo. The saved upstream trace had 184 target-contact steps and 38 scratches for seed 100000 (200 rows); its seed 100001 trace was interrupted after 184 rows, with 162 target-contact steps and 51 scratches. Compare those against the corresponding MuJoCo prefixes, not against a full PyBullet evaluation for seed 100001. At reset the base-frame target observation differed by 11.3 and 29.8 cm; the base-frame tool position differed by 2.5 and 6.2 cm. Reward distance already differed at the first step. Same actions plus a numeric seed did not align the reset, so this does not isolate contact dynamics. The first upstream-policy cross-evaluation was a prior laptop result (34/100 native vs 5/100 transferred); the cloud did not repeat it.

**Next discriminating test:** record and align the original engine's full initial state (target on limb, human draws, robot pose, and base frame), then replay before attributing the divergence to dynamics. Use the trace's contact order and gate results on comparable segments. Do not change contact physics or retrain based on this diagnostic alone.

Verification: 8 focused tests passed; the existing PPO comparison CLI completed its three-episode random smoke test. The exact upstream environment and policy checkpoints were not run in the cloud. No SSH to the laptop or Nano was used for these cloud tests.

Use `--aim` for the MuJoCo-only scripted probe. Each action is logged so it can be replayed explicitly; it is not policy evaluation.
