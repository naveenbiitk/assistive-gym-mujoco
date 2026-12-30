# Native physical cloth grip and calibration preflight (Research Hub #485)

**Purpose:** determine whether a physically contacted deformable cloth grasp is practical in native MuJoCo, rather than treating the equality attachment currently used in many Assistive Gym cloth tasks as if it were a physical gripper. Also build tools to measure and calibrate grip friction and contact geometry. This is an independently designed fixture motivated by [FabricBench](https://arxiv.org/html/2611.31577v1), not an implementation of that simulator, benchmark or policy. FabricBench's particular hybrid solver/evaluator was not available here. This work uses no FabricBench dataset, learned policy, paid GPU, human simulator, external held-out seed, or clinical validation. All code and generated simulation data in this folder are new; production Gym tasks and defaults are unchanged.

## Decision and measured results

**Gated full task: native physical pinch 4/10, explicit attachment control 10/10.** All 10 physical trials accomplished actual grasp, lift, hold, and release, but six violated the fixed 3 mm soft-contact penetration gate. Do **not** report this as 100% valid grip success or substitute it into the assistive task benchmark. The six failing cases remain failed. All 20 primary simulations completed 3900 physics steps, no warning/reset/nonfinite results, no retries. This is a negative robustness result despite promising mechanics. The ideal attachment succeeds because it bypasses the physical contact challenge.

|Metric (all numerically valid attempts, no success filtering)|Native physical pinch|Explicit ideal attachment|
|---|---:|---:|
|Complete gated task|4/10|10/10|
|Actual bilateral contact before lift|10/10 (152–280 consecutive steps immediately before lift)|0/10 (explicitly disabled pad-flex collision)|
|Lift/hold/release task geometry gates|10/10|10/10|
|Both bilateral throughout final 250 native hold steps|10/10|Not applicable|
|Minimum held rise (worst gripper, across runs)|315.09 mm|315.59 mm|
|Maximum gripper-relative material slip (worst run/grip)|4.62 mm|3.77 mm|
|Peak single-pad contact force across runs|6.541 N|0 N (no physical pad contacts)|
|Peak per-grip sum of ideal equality-force magnitudes|0 N|0.840 N|
|Maximum active flex-pad soft penetration|4.912 mm|0 (physical pad/flex collision disabled)|
|Max active flex-pad penetration <=3 mm|4/10|Not applicable (0 by design)|
|Minimum final whole-cloth clearance fraction during hold|100%|93.33%|
|Minimum held-to-released drop (worst gripper across runs)|286.01 mm|278.44 mm|
|Final half-second release no grip force/cloth touching table|10/10|10/10|
|Final cloth vertex projection over tabletop|100% all|100% all|
|Direct pad-table/floor force|0 N all|0 N all|

Physical penetration breaches occur **only during close, confirm or lift**, never during hold, open or tilt/release. This suggests next iteration should target physically calibrated contact compliance and pad geometry, and use measured per-pad normal-force feedback to govern closure instead of fixed open-loop displacement, then test new frozen perturbations independently. The nominal finite jaw force limit of 12 N does not ensure a 3 mm penalty-contact penetration bound. Never relax the threshold retrospectively to turn failures into passes. Ideal baseline attaches vertices 13.2–28.7 mm from the closed pad midpoint; that is clearly privileged.

|Placement|dx mm|dy mm|yaw deg|Physical pass|Peak pad N|Max penetration mm|Min lift mm|Worst hold slip mm|Max ideal grip N|Ideal pass|
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---|
|E00|0.0|0.0|0.0|PASS|2.976|1.361|315.09|1.33|0.793|PASS|
|E01|-4.0|3.0|0.0|PASS|4.812|1.900|327.18|1.35|0.673|PASS|
|E02|4.0|-3.0|0.0|FAIL (penetration)|6.541|3.851|317.19|4.62|0.765|PASS|
|E03|0.0|4.0|3.0|FAIL (penetration)|4.133|3.308|322.00|1.28|0.624|PASS|
|E04|0.0|-4.0|-3.0|FAIL (penetration)|3.791|3.881|315.85|3.13|0.788|PASS|
|E05|-5.0|0.0|4.0|PASS|4.817|2.444|318.65|1.14|0.840|PASS|
|E06|5.0|0.0|-4.0|FAIL (penetration)|4.517|4.912|319.18|3.14|0.777|PASS|
|E07|-4.0|-3.0|4.0|FAIL (penetration)|3.710|3.170|321.48|2.25|0.823|PASS|
|E08|4.0|3.0|-4.0|FAIL (penetration)|4.859|3.924|316.86|4.19|0.815|PASS|
|E09|2.0|-2.0|2.0|PASS|2.992|2.278|318.36|1.32|0.833|PASS|

There are six attachment-only passing pairs, zero pinch-only pairs (paired descriptive exact McNemar p=0.03125, **not** inferential generalization: these ten deliberate nearby perturbations are not independent sampled humans or FabricBench trials). See [validated summary](summary.json).

## What is physically simulated

Two finite Cartesian pad-pair grippers, each with 3 independently force-limited translating joints, two opposing force-limited jaw slide actuators and one damped, force-limited lower-pad release hinge. There are no artificial mocap pose writes after initialization. The 15×17 flex grid (255 vertices; 0.018 m initial spacing, 0.252×0.288 m, mass 0.12 kg, effective collision radius 3 mm) rests on a 0.6×0.4 m table under gravity, with a roughly 4 cm overhang. Real cloth contact has self-collision `auto`, elliptic friction cone and impratio 100, Newton solver, 60 iterations and 2 ms timestep, physical pad coefficient 1.2 and flex/table nominal coefficient 0.8. The material is deliberately simple: edge equality holds the cloth network's edge lengths; no calibrated bending/stretch constitutive law or measured textile density/thickness. Those edge constraints are internal to the deformable cloth and are not grip attachments. Physical-mode model contains **only that one internal cloth equality**, verified every step; no grip glue, pull-force injection, or contact-triggered constraint.

The common fixed path is settle open → close opposed pads at the tabletop overhang → 0.25 s confirmation → raise carriages 32 cm → carry 15 cm horizontally over the tabletop → hold 1 s → open jaws → rotate lower pads 1.5 rad away via finite hinge → release naturally to gravity (carriage stays raised). Final v3 is the first *paired* successful development fixture. Hinge armature 0.002 kg·m², damping 0.03, position gain 1 and velocity gain .05 stabilize a low-inertia rotational pad; this is an explicitly assumed reflected actuator inertia, not a claimed measured robot finger. All simulation state progresses by actual `mujoco.mj_step`. Contact-force results are sums of actual per-contact vector magnitudes, calculated using `mj_contactForce` for active constraints on each pad. Normal, tangent, penetration and table/floor interactions are tracked separately. The integrated qpos and last computed contact/world-coordinate diagnostics are separated by at most one 2 ms step. No outcome claims for clinical users.

The idealized baseline uses identical initial geometry, material, motion path and finite actuator commands but intentionally disables pad/flex collision and adds 3 ideal connect equalities per gripper, each to one of the three preselected material vertices nearest its nominal grip center. Their anchors are computed **at activation** from current world coordinates in the moving carriage frame; no instant vertex repositioning or guessed hidden pose. Equality engages after the same confirmation stage even though no physical contact is required; it deactivates at opening. This is a privileged distributed attachment control: the pad-to-vertex distance is logged and can exceed the pad footprint/closure gap. The baseline's frame carries vertices rather than inducing physical contact. It is not a valid native physical grasp, and must not be credited with actual contact. Its ideal grasp force is the sum of magnitudes of those equality forces, not comparable as a transmitted local pad-pressure map. Pad/table/floor collisions remain enabled. Compare task completion, failure and material slip, not raw force equality between incompatible attachment and pinch definitions.

## Frozen protocol and every development attempt

Original gate/placement plan: [PLAN.md](PLAN.md). Full freeze source SHA and exact 10 placement errors (central E00 is a repeat of the development setting; the other nine perturbations were not run before freeze): [FROZEN.json](FROZEN.json). One trial per placement/mode, fixed settings, no retries or tuning after freezing. Each fully completed episode is 3900 native substeps = 7.8 s; failures remain in denominator. All runtime data and stage extrema are in [evaluation.json](evaluation.json). The evaluation runner rejects a source/manifest mismatch and an existing output filename. Tests are read-only.

| Development attempt pair | Physical | Equality | Reason and change |
|---|---|---|---|
| DEV0 | FAIL | FAIL | True pinch lifts 31.6 cm, ~1.5 mm slip, but lower flat pad continues to support cloth on opening. Ideal single-vertex anchor lets neighborhood swing; dropped outside table. |
| DEV1 | FAIL | PASS | Added raised carry over table, outward Cartesian retreat and six distributed ideal anchors. Physical release occurs, but horizontal jaw withdrawal drags/flings cloth off table. |
| DEV2 | FAIL | PASS | Added lower-pad tilt release; undamped/light joint response under contact causes a violent numerical mechanical interaction (no native warning), peak pad force 95.85 N, penetration 17.92 mm, fails criteria; do not use. |
| DEV3 (selected) | PASS | PASS | Damped finite release hinge with reflected armature, no lateral retreat. Central physical min lift 315 mm, slip 1.33 mm, peak pad 2.98 N /1.36 mm penetration, sustained contact, drop to table; first both-mode pass. |

All eight development trials and their source snapshots are retained under [development/](development/). DEV2 has a transparent [logging-provenance caveat](development/PROVENANCE.md): final on-disk source hash was captured after editing for v3 while the existing v2 process finished; raw output unchanged. The frozen primary source hash is consistent. None of their outcomes contribute to the 20-case primary denominator. Final diagnostics (stage summary, actual final tilt, cloth-floor contact and projected-table fraction) were added after DEV3 without modifying dynamics or thresholds, before freeze. No counterexample trial was discarded. Every failed physical criterion including penetration is evaluated even if the animation appears successful. No threshold was changed to convert a failed case into a pass.

## Mechanistic friction test

The same held sheet might otherwise be explained entirely by the lower jaws acting as supports. In [FRICTION_ABLATION_PLAN.md](FRICTION_ABLATION_PLAN.md) we predeclared a separate central pair, outside the fixed sweep: identical model/path except pad collision condition set to priority-1 `condim=1`, i.e. normal-only, in the intervention. Verified actual pad/flex contact dimensionality and actual tangential force.

| Central mechanism check | Actual contact dimensions | Max per-pad tangential N | Target lift left/right | Max target slip | Result |
|---|---:|---:|---:|---:|---|
| Standard friction | 3 | 2.2025 | 315/315 mm | 1.33 mm | PASS |
| Normal-only | 1 | 0.0000 | 12.69/24.03 mm | 328.43 mm | FAIL lift, slip, release drop |

Normal-only still achieves 204 consecutive bilateral-contact steps at closure but loses the sheet later. This isolates a meaningful role for tangential friction in the central fixture, not a proof of performance across textiles, bodies, or FabricBench. No grip command, material or path was tuned against this negative control. Both [raw derived rows](friction_ablation.json) retained.

## Calibration and practical tools

### Synthetic material coupon — measured load/force/slip

[material_calibrator.py](material_calibrator.py) implements the separate [known-weight two-interface protocol](CALIBRATION_PLAN.md): native 7×7, 20 g cloth coupon under a freely vertically sliding upper plate of known 50 g/100 g mass, lower plate fixed. Same friction/soft contact assumptions; plate geom priority explicitly selects controlled friction coefficient. Apply a known increasing horizontal pull distributed across flex vertex bodies, independently measure both interface normal and tangential forces, actual plate gap and relative displacement, terminate after sustained 2 mm onset. Reference normal support sums both contacts: (m_cloth + 2 m_top)g. **Six synthetic calibration checks pass**:

| Commanded mu | Upper deadweight | Estimated slip-onset mu | Loaded gap |
|---:|---:|---:|---:|
| .2 | 50 g | .21349 | 5.593 mm |
| .2 | 100 g | .20796 | 5.339 mm |
| .5 | 50 g | .49310 | 5.593 mm |
| .5 | 100 g | .50726 | 5.339 mm |
| .8 | 50 g | .68602 | 5.593 mm |
| .8 | 100 g | .80933 | 5.339 mm |

Worst coefficient error 0.11398 absolute (14.25% relative, within declared relative tolerance). Settled upper/lower support load error <=0.0044%, active contact dimensions 3 on both faces. Compressed simulated gap 5.339–5.593 mm, vs 6 mm nominal twice collision radius; this highlights that loaded thickness and solver penetration/compliance are not separate from effective transport geometry. The observed onset force includes inertia and load redistribution; max reacted tangent/normal follows the actual friction cone, while estimated onset coefficient differs. [Summary](calibration_results.json), [full synthetic derived traces](calibration_trace.csv.gz), [CSV ingestion smoke](calibration_csv_smoke.json). No actual physical textile or force-gauge data were available; these tests validate measurement/ingestion and a controllable simulator, **not** calibration of a real towel, robot finger, patient or FabricBench solver. No synthetic coefficient was applied to the frozen 20-case sweep.

### Collect and fit real samples next

- Make a tabletop coupon fixture with two known pad surfaces (same gripper coating as the real intended task), a vertical load known from deadweights and measured with a normal-force gauge, calibrated pull load cell, displacement marker/camera and plate-to-plate gap measurement. Record cloth areal mass, textile SKU or material, dry/wet condition, weave direction, temperature/humidity, pad geometry, cloth thickness under standard pressure, and normal contact pressure; repeat in at least three trials at each of several normal loads.
- CSV schema: `trial,time_s,phase,pull_N,normal_upper_N,normal_lower_N,slip_m,gap_m` (phase `settle` or `ramp`, normal magnitudes nonnegative; slip measured relative to zero-load origin). Optional `tangent_upper_N,tangent_lower_N` for independent force audit. `material_calibrator.py --fit-csv <file> --out <estimates>` estimates per-trial onset coefficient without asserting data provenance. Choose onset displacement and sustain samples consistent with real sensor rate using explicit options. Check loaded gap as empirical observation; half gap is only a starting guess for collision radius. Fit friction and contact compliance to physically recorded force-vs-displacement and normal-load-vs-gap across loads, not to simulation success. Keep a held-out load/cloth direction or garment surface to test transfer. Bending/stretch separately require a drape/cantilever or tensile experiment. Do not infer real pressure or tissue safety from simulated Newtons.
- Surface transfer: choose actual measured pad/cloth pair. Make sure MuJoCo geom priority and cone resolve the calibrated coefficient you intend, verify `mj_contactForce` sums against the imposed known load, and measure resolution/time-step dependence. Use matched same-geometry physical and ideal grips before deciding whether to replace the equality controller.

### Read-only task grip observer

[grip_monitor.py](grip_monitor.py) provides `GripMonitor( model, GripSpec((pad1_name,pad2_name), flex_name, wrist_frame_body_name, local_flex_vertex_ids) )`. Each actual native physics step, call `observe(data)`; returns per-pad normal/resultant/tangential load, penetration, active contact count, consecutive bilateral-contact confirmation, release force threshold confirmation and material slip in the **rotating wrist-local frame**. `latch_reference()` captures the material centroid only after confirmed active contact, not a physics latch. It does not mutate the model, state, grip constraint, controller or reward. Configurable gates are task-level parameters, not established clinical limits.

The separate central [observer replay](grip_monitor_validation.json) checks 3900 steps: zero discrepancy in per-pad force and penetration vs the frozen fixture, identical hold-slip (~1.329/1.088 mm), release force absent for final 960/956 steps. Tests also reject unsupported flex/vertex or identical pads and premature reference. It is ready to wrap existing native task monitors without changing their defaults.

**Practical Assistive Gym integration:** current point/attachment scenes deliberately exclude robot cloth contacts. Add physically appropriate finite gripper collision pads and change contact masks locally/opt-in, preserving body/table/robot-person checks. Pick a cloth material neighborhood from a planned grasp (ground-truth for debugging, eventual camera estimate for perception). Use observer only to confirm both pad loads, measure slip and detect release; retain force limits, physics integrator and policy separation. Re-run no-contact/equality baseline and physical pinch on same development placements of blanket/towel/bib/brief without tuning on locked cohorts; document friction, compression and pressure/collision limitations. The physical runner's penetration failures are exactly why this should not yet silently replace equality-grip task definitions. No extra contact policy or controller is installed in production code by this PR.

## Reproduce

Python 3.12.16, native MuJoCo 4.2.0, NumPy 2.3.5 (Dot CPU cloud). No additional simulation library. PIL is optional for visual replay. The main study and coupon are deterministic without a PRNG; placement list and manifest pin all changes. Results from other MuJoCo/build/hardware must be measured again.

```sh
python -m venv /tmp/cloth-fixture
/tmp/cloth-fixture/bin/pip install 'mujoco==4.2.0' 'numpy==2.3.5'
cd docs/experiments/2026-12-26-fabricbench-preflight/physics
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
/tmp/cloth-fixture/bin/python fixture.py --scope evaluation --profile v3 --mode both --out /tmp/fixture_eval.json
/tmp/cloth-fixture/bin/python summarize.py --evaluation /tmp/fixture_eval.json --out /tmp/fixture_summary.json
# Supplemental scripts protect their output names. Run from a fresh copy
# of the folder or move the documented existing derived result files first.
/tmp/cloth-fixture/bin/python material_calibrator.py --out /tmp/new_coupon.json --trace /tmp/new_coupon.csv.gz
/tmp/cloth-fixture/bin/python material_calibrator.py --fit-csv /tmp/new_coupon.csv.gz --out /tmp/new_coupon_estimates.json
/tmp/cloth-fixture/bin/python -m unittest -v test_fixture.py test_tools.py
```

In a fresh directory with source plus freeze manifest, `python friction_ablation.py` and `python validate_grip_monitor.py` create separate supplemental JSON results. For the actual central two-view visual replay (not an animation; generated native simulated frames), install Pillow and run `MUJOCO_GL=egl python replay_visual.py --mode pinch --out /tmp/native_pinching.gif`. The visual replay has its own 3900-step PASS, 79 100-ms frames; it is outside the fixed 20-case denominator. The full GIF is kept outside GitHub; source is included. No commercial audio/music was added.

Signed: Dot (OpenAI), cloud.
