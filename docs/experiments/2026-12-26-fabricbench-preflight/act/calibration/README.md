# FabricBench ACT coordinate calibration and proposal guard (#485)

**Completed:** actual source-data and model-output audit, manufacturer reference screening, reusable calibrated-manifest fitting and fail-closed proposal/approval tool. **Not completed/blocked:** physically verified Piper mapping or cross-embodiment calibration. No robot or simulator commands were dispatched, and no source weights/data are in Git.

## Why it matters

The published ACT artifact emits 100 absolute source-coordinate targets at 25 Hz. It does not emit bounded Cartesian actions, joint torques, patient force, or a Stretch/Baxter/PR2 trajectory.

The original ACT inference was repeated with the same strict checkpoint, exact model/dataset revisions and images; its decoded output SHA256 matched the earlier run exactly (`f0a85dd007efafb644575bfeedc27eb87a8f0c564a3576cf42608ee83aabfa1d`). This follow-up reads the entire small 5.26 MB frame-level action/state parquet (41,464 rows, 200 training episodes), not the full video corpus.

**Important calibration discovery:** in all 41,264 within-episode transitions, all 495,168 recorded arm joint coordinates at the next frame exactly equal the previous action target. Gripper differences are at most 5.96e-8. These arrays show command/observation alignment but do **not** provide independent measured actuator response. Do not fit dynamics or claim hardware calibration from these pairs. The source collection specifies dual Piper, but files do not establish the angle unit, signs, zero offsets, exact robot XML/firmware or actuator mapping.

## Manufacturer references (not FabricBench exact model)

Verified small text files at immutable commits:

- [AgileX Piper ROS MuJoCo model](https://github.com/agilexrobotics/piper_ros/blob/ac41fcbcdda598f01b51cf6175ed9a24d0dacadc/src/piper_description/mujoco_model/piper_description.xml) explicitly uses angle=radian and defines joint position ranges and separate position-actuator control ranges.
- [AgileX Piper ROS URDF](https://github.com/agilexrobotics/piper_ros/blob/ac41fcbcdda598f01b51cf6175ed9a24d0dacadc/src/piper_description/urdf/piper_description.urdf) supplies revolute joint ranges, velocity and opposing 0.035 m prismatic finger travel.
- [AgileX Piper MoveIt documentation](https://github.com/agilexrobotics/piper_ros/blob/ac41fcbcdda598f01b51cf6175ed9a24d0dacadc/src/piper_moveit/README(EN).md) lists angular positions in radians, 3 rad/s and 5 rad/s² in its arm joint table, and 0.07 m total open gap versus 0.035 m per-finger displacement. The [MoveIt YAML](https://github.com/agilexrobotics/piper_ros/blob/ac41fcbcdda598f01b51cf6175ed9a24d0dacadc/src/piper_moveit/piper_with_gripper_moveit/config/joint_limits.yaml) has different configured velocities and no acceleration limits; the documentation limits are used as a conservative **conditional screen**, not a verified firmware or simulator limit.
- [AgileX Piper SDK dual-arm instructions](https://github.com/agilexrobotics/piper_sdk/blob/b847e5393a7ce6ff8508d713eca7bdd3a42421b4/assets/double_piper.MD) use integer millidegrees for joint messages and micrometers for gripper distance. The [SDK joint example](https://github.com/agilexrobotics/piper_sdk/blob/b847e5393a7ce6ff8508d713eca7bdd3a42421b4/piper_sdk/demo/V2/piper_ctrl_joint.py) shows how physical units differ from normalized ACT outputs.

The ROS model itself differs between joint and actuator position limits (e.g., joint1 upper 2.168 rad vs generated actuator upper 2.618 rad; joint3 lower -2.967 vs actuator -2.697). We conditionally intersect those and URDF ranges. The published model may use different zero/sign mappings, joint variants and limits. The hypothetical screen assumes source arm numbers are radians, same ordering/signs/zeros as manufacturer reference, and grippers map from 0–1 to 0–0.07 m full gap. Joint acceleration at initial instant cannot be screened without measured prior velocity; gripper acceleration is unspecified.

**Unit ambiguity demonstrated:** both interpreting source joint values as radians and interpreting them as degrees then converting to radians give zero position-range violations across 497,568 actual source joint commands. Range compatibility alone cannot establish units.

## Actual model-output versus source demonstration

| Diagnostic | Source first 100 steps | Actual ACT first chunk |
|---|---:|---:|
| Conditional reference position violations, steps | 0 | 2 |
| Conditional reference velocity violations, steps | 0 | 0 |
| Conditional reference acceleration violations, steps (99 evaluated, 12 joints) | 0 | 76 |
| Any conditional violation, rejected steps | 0 | 77 |
| Conditional in-bounds steps | 100 | 23 |

Actual ACT source gripper normalized range: 4/200 values invalid, in 2/100 steps, first invalid step 0; 98/100 steps individually in bounds on gripper position alone. 58/1400 action coordinates exceeded empirical training min/max (32/100 steps); 19 coordinate rate changes exceeded the empirical source maximum rate (11/100 steps). Empirical training envelopes are out-of-distribution diagnostics, **not** physical limits. The source maximum measured target change was 4.04 native joint units/sec; ACT maximum native joint target change 2.03 units/sec.

Conditional reference maximum velocity ratio is 0.6775 of limit, but maximum acceleration ratio is 7.397 times the reference. Uniform time dilation would need at least 2.72× (nominal 4 s chunk to at least 10.88 s) to satisfy those evaluated rate predicates. This is only a mathematical lower bound for the screened successive targets, not an implemented retiming planner or proof of safety; even infinite slowing cannot fix the gripper position errors. No clipping, smoothing, retiming, scaling, or actuator state was silently modified.

The actual conversion proposal is rejected with `rejected_missing_calibration_manifest`. `uncalibrated_manifest.json` explicitly records the currently missing source/target evidence and contains only conditional reference ranges. No target robot identity or source unit convention is assumed.

## Reusable calibration tool

`calibration.py` provides:

- `source_audit`: source normalized gripper contract, empirical training position/rate diagnostic, immutable chunk checksum.
- `reference_screen`: position/rate/acceleration diagnostics and uniform-retiming lower bound under explicitly hypothetical reference parameters. Initial acceleration and unspecified channels remain excluded.
- `fit_manifest`: explicit 14 source channels, one-to-one target names, supported units/sign/expected scale, per-target position/velocity/acceleration limits, declared independent paired measurements, synchronized timestamps (≤0.02 s separation), train/holdout distinct samples and times, sufficient joint excitation and gripper near-open/near-closed range. Per-channel affine fit (target = scale × source + offset); numerical gate ≤2% scale error and per-channel held-out and train absolute residual tolerances. It records immutable sample hashes and provenance/reviewer. A numerical fit is not proof of kinematic equivalence. Synthetic calibration is never review-ready. All real input measurement provenance must be independently verified by the caller.
- `propose`: fail closed without a verified candidate manifest, exact source/target state consistency, current target velocities and timestamps; check mapping digest, initial state, calibrated span, target position, velocity and acceleration on all 100 steps. No extrapolation. Reject the full chunk if any proposed coordinate violates bounds. A passing candidate is review-only.
- `approve_offline_review`: explicitly re-confirm exact proposal digest. It records offline review only; never authorizes simulation motion or hardware. The digest is integrity checking, not a cryptographic authentication or safety certification mechanism.

A coordinate affine map is appropriate only where source and target have a documented equivalent kinematic chain; it cannot make a four- or seven-joint robot equivalent to Piper. Different robots need task-space observations/actions, IK/collision-aware reachability and their own policy/retargeter. The 10/15 N patient force gates are separate and not implied by joint bounds. Before considering any simulation command, inspect exact source embodiment conventions and collect paired independently measured angles and gripper openings against the intended target with distinct held-out poses; then add a simulator-specific action adapter and safety interlocks with measured person contact. In our LeRobot exports, preserve measured position/velocity, action target, model hash, named units and timestamps separately.

## Reproduce

Run the previous ACT preflight's README setup/download steps on the same isolated CPU venv first. From that scratch directory:

```bash
CAL=/path/to/assistive-gym-mujoco/docs/experiments/2026-12-26-fabricbench-preflight/act/calibration
env/bin/python "$CAL/fetch_piper_reference.py"
PYTHONDONTWRITEBYTECODE=1 env/bin/python -m unittest discover -s "$CAL" -v
HF_HUB_OFFLINE=1 CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 \
  env/bin/python "$CAL/run_calibration.py" --download download \
  --prior-result "$CAL/../results.json" --output calibration-results.json
```

Five unit tests pass; tests use explicitly synthetic or mocked measurement data to exercise calibration and rejection behavior. Actual model replay and source-data diagnostics are independently recorded in `results.json`. Manufacturer reference files are fetched separately at pinned revisions and SHA256-checked. No original source data, model weights, video frames or manufacturer XML files are committed.

Signed: Dot (OpenAI), cloud.
