# Actual FabricBench ACT visual transfer to Assistive Gym (offline)

**Outcome: failed the frozen feasibility gate. No closed-loop rollout and no learned-policy GIF.** This is the first direct use of actual licensed FabricBench ACT representation on native Assistive Gym two-Stretch towel images, **not** a claim that the complete Piper ACT policy transfers.

## What ran

The signed pre-test protocol is `PLAN.md` (local preregistration commit `ffbcffb8344e5a1610e8044348f18686cfb50bc9`, code commit `002979910afc189a7de31f635cda41613e1de9eb`). Exact native corrected Arrow capture is the sibling card #485 care_export lane. Its two teacher trajectories are already-used development seeds 441000 (supine) and 441003 (left side-lying). The model received **native pre-action state and RGB**, not pre-rendered GIFs, privileged person/cloth geometry, teacher actions, future states or force data. Capture uses two native mobile Stretch robots and ideal equality-based grasp (not a physical slip-capable gripper); teacher actions are privileged scripted labels. Both teacher captures succeeded in physics, but those are not learned-policy outcomes.

- Train 441000: 116 pre-action rows, 115 motion labels, 1 terminal release.
- Evaluate 441003: 129 pre-action rows, 128 motion labels, 1 terminal release. Same-index timestamps (10Hz), exact hashes verified.
- Original pinned ACT weights loaded via official LeRobot, strict CPU mode; exact equality verified for all 100 backbone tensors against checkpoint. Frozen ResNet18 produces 512×8×8 feature maps for native 256×256 RGB, global average pooling yields 512 features for each view (overhead and oblique). Actual 490 images encoded, no synthetic input or original Piper action head.
- Native state 38 values, 36 nonconstant in training; 1,024 raw vision features, 1,022 nonconstant. Linear ridge head produces the seven native action/terminal values. Train-only standardization, fixed alpha, no test-specific adjustment; comparison with state-only ridge and constant teacher mean.
- Model policy and native observation/action conventions differ: native 7 action values express two forward speed components and four lateral/vertical offsets normalized to [-1,1], plus one signed release event (+1 release, -1 hold); they are not Piper joint targets. No output sent to any robot, physics controller or person.

## Measured results

| Offline policy | Training motion MAE, 115 frames | Eval motion MAE, 128 frames | Eval raw out-of-bound rows /129 | Correct final release |
|---|---:|---:|---:|---|
| Constant teacher mean | 0.1220 | **0.1178** | 0 | No |
| State-only new ridge head | 0.0341 | 3.4842 | 129 | No |
| Frozen ACT backbone + state + new ridge head | **0.0128** | 1.0829 | 126 | No |

Metrics are in the native normalized action units. The baseline mean is weak/open-loop and never releases; it is not a task-success baseline. Visual features reduce MAE relative to the very poor state-only extrapolation by 68.9%, but combined prediction is **9.19× worse** than the mean baseline and far outside the fixed 0.10 gate. This does not establish that vision is beneficial on the caregiving task. A good fit to one sequence does not generalize to a different initial pose.

Other evaluation diagnostics for the visual head:

- 248/774 raw continuous coordinates outside [-1,1], minimum -2.653, maximum 0.532. No clipping.
- Sign mismatch on 81.35% of motion coordinates whose target magnitude is at least 0.05.
- Per-axis physical-scaled mean error: robot0 forward 0.1801 m/s, lateral 0.0832 m, vertical 0.2073 m; robot1 forward 0.1775 m/s, lateral 0.0328 m, vertical 0.2073 m.
- No release was predicted on 441003, including final release. On the training scene visual head predicted the final release, consistent with overfitting, not generalization.
- 39.46 s on cloud CPU, 2 torch threads; peak RSS 1,029,448 KiB (~0.98 GiB). One experiment, one train scene, one evaluation scene; correlated frames do not provide independent person-level trials.

Frozen gate: only relative improvement vs state-only passes. Improvement vs mean, absolute error, bounds, and terminal release all fail. **Stopped before rollout.** There is no learned-policy success rate, physical contact-force result or model-result GIF; showing native teacher GIFs as a model result would be incorrect.

## Next useful experiments (not run)

Collect subject/pose/cloth-state diversity before learning. Use physically meaningful fixed normalization for native joint state (rather than tiny one-trajectory statistics), bounded native-action outputs, and a separately modeled release decision with actual positive demonstrations and explicit grip/control constraints. Predeclare fresh development seeds and compare state-only, same architecture with an untrained visual backbone, and frozen pretrained ACT backbone to isolate whether pretraining itself helps. Increase training demonstrations and add safe supervised closed-loop data collection with independent force/retention checks before any model-generated rollout. Do not retune on 441003. Preserve a separate untouched person cohort. Keep 10/15 N person-force evaluation separate from learning observations and never substitute Piper joint actions for native Stretch action commands.

## Reproduce

Use the original ACT preflight README environment and pinned artifact, plus the corrected native capture recorded by care_export (see its README and manifest; raw Arrow images are local-only). Set paths accordingly:

```bash
T=/path/to/assistive-gym-mujoco/docs/experiments/2026-12-26-fabricbench-preflight/act/native_transfer
PYTHONDONTWRITEBYTECODE=1 env/bin/python -m unittest discover -s "$T" -v
HF_HUB_OFFLINE=1 CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 \
  env/bin/python "$T/transfer.py" --dataset /path/to/fabric485-demo-local-corrected \
  --model-dir download/model --output native-transfer-results.json
```

`results.json` contains actual metrics, checkpoint/capture/feature hashes, native field names/units, and gate disposition. `transfer.py` has no simulator or robot dispatch entry point. Three unit tests exercise preprocessing statistics, ridge intercept, and output bound/release guard behavior. No raw source weights, RGB images, or full trajectory data committed.

Signed: Dot (OpenAI), cloud.
