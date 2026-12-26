# Native Assistive Gym demonstrations for later ACT / LeRobot experiments (FabricBench transfer lane C)

This lane addresses a practical bottleneck: the FabricBench ACT checkpoint uses paired Piper joint commands and cameras that cannot be assumed compatible with our native Stretch caregiving tasks. Instead of inventing a 14-channel mapping, collect a small true native teacher dataset, verify its replay, and expose an explicit common schema to train a new ACT model with the correct embodiment. This is **not** policy training, a physical grip validation, or a FabricBench benchmark score.

## Contract

- One real simulated native lower-leg towel task (`tools/towel/run.py` from [pinned #403 source](https://github.com/naveenbiitk/assistive-gym-mujoco/tree/bf9833666927a14460e495183449c11000d7a835)), with two native motor-driven mobile Stretch models. This is the existing pregrasped-cloth equality fixture, not contact-triggered, slip-capable grippers, real robot hardware, or motion from a person. Human model `real`; true friction, 1.0 mattress cloth friction.
- At 10 Hz (one 0.10 s decision followed by ten 0.01 s native physics steps), per frame **actual** robot kinematic state is separate from **commanded** seven bounded normalized task-space actions. Not a fake measured robot response or a 14D Piper imitation. Actual qpos are not targets. The robot's base CoM pose and tip position are exact simulator proprioception (not noisy sensor measurements), and equality-grip active flags are simulated. State 38 features: per robot, eight measured servo joint positions (including four separate arm segments), base world xyz and wxyz quaternion, grasp-center world xyz and equality-grip bit. 19 per robot; `robot/` then `robot2/`, native scene order. `schema.py` lists names and units; wheel/wrist radians, lift/each segment metres, base and tip metres, quaternion dimensionless, contact state 0/1. Wheel angles are actual unwrapped MuJoCo qpos, not normalized or wrapped. No hidden person state, cloth state, target geometry, phase, policy reward, or body-contact truth in the observation.
- Native actions 7 features: each hand's normalized forward speed (world +y, ±0.30 m/s), side offset (world +x, ±0.10 m), up offset (world +z, ±0.10 m), then −1 hold / +1 explicit release both. The offsets are relative targets re-evaluated each native controller tick, not distances guaranteed reached; native Stretch motors/constraints turn them into motion. `follow()` performs the native conversion; the recorder executes the precise float32 values saved as the action labels. The privileged script teacher has hidden geometry/control information; a trained camera/robot-input model does not receive them here. No claim that these actions transfer to other robot or controller interfaces.
- Actual native `tools.compare.vla.Pictures` images at every decision, source view settings checked at runtime. `observation.images.overhead`: free camera target [-0.15,-0.2,0.8] m, distance 2.5 m, azimuth 90°, elevation −89°. `observation.images.oblique`: target [-0.15,-0.1,0.85] m, distance 2.2 m, azimuth 35°, elevation −28°. Both 256×256 HWC RGB `uint8` lossless PNG, synchronized before action. Reader can return CHW float32 in [0,1], matching policy input convention.
- Explicit one terminal release action; no fictitious ACT target for the automatic 4-second native retreat/retention. Native step count equals `(recorded_decisions − 1 + 40) × 10`. The absolute final force/coverage evaluation includes retreat. No dropped camera decisions or padded synthetic frames in stored data.
- **Force sidecars**: `force_pre.parquet` keyed by episode/frame/time contains the last physically applied native substep readings (hand grip magnitudes plus cloth-person and normal robot contact sums for evaluation). Initial reading invalid/zero and mask false. The `force_substep.parquet` data records every native step (including retreat); native assessment peaks may be audited from it. Native `Simulator.step()` does a final `forward()`; we explicitly use the last applied substep, not its prospective next-state grip reaction. For an ablation, `CareDataset(...,with_grip_force=True)` appends only two per-hand grip forces in N plus a validity mask, giving 41D state. The default 38D schema has **no forces**; human-contact ground truth is never exposed as model input. Neither schema proves a usable real-life sensor or safe physical deployment.

## Reproduce (isolated CPU environment)

Run from this directory. No raw images or third-party assets are committed. The generated Arrow intermediate and images stay in a new local directory outside the repository; `manifest.json` committed here contains hashes, data provenance, exact feature labels/camera metadata/force semantics, and derived outcomes only. `results.json` is the independent action replay/reader outcome. No published model or external dataset weights are loaded.

```bash
# Reuse an existing clean checkout of the pinned source if available.
git clone --no-checkout https://github.com/naveenbiitk/assistive-gym-mujoco.git /tmp/care-native-source
git -C /tmp/care-native-source fetch --depth=1 origin bf9833666927a14460e495183449c11000d7a835
git -C /tmp/care-native-source checkout --detach bf9833666927a14460e495183449c11000d7a835
# Install the native source prerequisites in a fresh local environment, not in the production training environment.
python3.12 -m venv /tmp/care-export-env
PY=/tmp/care-export-env/bin/python
"$PY" -m pip install 'mujoco==4.2.0' 'numpy==2.3.5' 'Pillow==13.0.0' 'gymnasium==1.4.0' 'scipy==1.17.0' 'pyarrow==25.0.1'
# EGL render support required; the existing CPU cloud EGL renderer was used.
MUJOCO_GL=egl "$PY" record.py --baseline /tmp/care-native-source --out /tmp/care-local-demo
CARE_DATASET=/tmp/care-local-demo "$PY" -m unittest -v test_export.py
MUJOCO_GL=egl "$PY" replay.py --baseline /tmp/care-native-source --data /tmp/care-local-demo --out /tmp/care-replay-new.json
```

The capture runner fails closed unless exact source SHA and tracked clean checkout are verified, simulator imports are from that source, the native robot/physics/camera settings match, and input seeds are exactly the two already-used development seeds. The reader verifies SHA-256 of each local table, fixed-width state/action schema, exact frame numbers/time, all images, force alignment and peak accounting; the ACT chunk method pads terminal action at episode end with `True` padding mask, never samples from the next episode.

## Official local LeRobot v3 conversion (validated)

`convert_lerobot.py` converts the verified intermediate using the official [`LeRobotDataset.create/add_frame/save_episode/finalize` API](https://huggingface.co/docs/lerobot/en/api/datasets). The initial simulation-only environment did not have LeRobot/torch and correctly failed closed. We subsequently used the already-existing isolated ACT lane environment with **LeRobot 0.4.4**, no additional installation or modifications, offline HF settings and a private cache. Both image-only official v3 datasets were written and reopened; every one of the 245 frames in each was validated by `validate_lerobot.py`. Both native state/action vectors and all 490 camera tensors per variant were bit-exact to the intermediate after CHW float32 normalization; timestamps rounded to official float32 with at most 3.82e-7 s error. No hidden force truth columns. No network uploads. The absence of torchcodec produced a harmless pyav default-decoder warning: this dataset stores images, not MP4.

Use an isolated environment with modern LeRobot (validated 0.4.4), not the simulation environment used by native capture. `--with-grip-force` and default exports remain distinct, matched episodes, training-only normalization. The official aggregate stats describe **both used development episodes**; if seed 441000 is used for a fit and 441003 for evaluation, compute all feature normalization from seed 441000 alone, not the official aggregate stats. No training done in this lane.

```bash
export HF_HUB_OFFLINE=1 HF_DATASETS_OFFLINE=1 TRANSFORMERS_OFFLINE=1
python convert_lerobot.py --data /tmp/care-local-demo --out /tmp/care-lerobot-no-force
python convert_lerobot.py --data /tmp/care-local-demo --out /tmp/care-lerobot-with-force --with-grip-force
python validate_lerobot.py --data /tmp/care-local-demo --no-force /tmp/care-lerobot-no-force --with-force /tmp/care-lerobot-with-force --out /tmp/care-lerobot-validation.json
```

The exact input dataset is the corrected Arrow capture. `lerobot-validation.json` records official v3 schema, counts, shape, hash, output checks, feature keys and numeric errors; no raw images/data tables committed. Use distinct new local output paths, do not push to Hub. No claim that Piper checkpoint action dimensions are interchangeable with this data: direct policy transfer remains unvalidated.

## Interpretation

The two already-used development seeds are a pipeline smoke test. They cannot provide unbiased learning evidence, data-sufficiency evidence, performance comparison or clinical force validation. The next meaningful stage is (i) validate real grasp/release transfer from grasp lane, (ii) collect many new **development** demonstrations on selected postures and tasks with identical action, perception and force conventions, including failures rather than silently filtering them, (iii) freeze dataset splits by person and policy/normalization before training ACT, (iv) compare identical scene/controller evaluation with script and fixed-sequence controls, and finally use separate held-out evaluation authorized by the user. Benchmark both action trajectories and actual native success/contact gates; simply reproducing source labels or a low training loss is not a safety result. Do not reuse the `500000–500299` or `620000–620299` locked cohorts.

Signed: subagent of Dot (OpenAI), cloud.
