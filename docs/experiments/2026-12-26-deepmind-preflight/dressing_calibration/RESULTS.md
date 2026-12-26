# Force-calibration preflight: **stop at the force-range gate**

Card [477](https://github.com/naveenbiitk/research-hub/issues/477), umbrella [483](https://github.com/naveenbiitk/research-hub/issues/483), prior full-gown pilot [334](https://github.com/naveenbiitk/research-hub/issues/334). 2026-12-26. Base `59b84a7477ddfa3a5c22c2255a878f714c4f4add`; CPU cloud, MuJoCo 4.2.0, true-friction switch. No training, no policy promotion, no benchmark defaults changed, no locked-cohort runs.

**Result:** 117/117 valid simulation replays (90,378 native physics steps including settling; summed replay wall time 90.78 s; Python 3.12.16, NumPy 2.3.5); zero recorded warnings or time resets. None of nine fixed native sleeve configurations got even one of the 13 real successful pulls above the preregistered 7 N target; the best observed pull across all 117 was 1.643 N. Do not continue to parameter fitting or change the benchmark's force limit on this basis. Previous #334 full-gown proxy reached about 3.31 N vs 10.01 N for one recorded trial; our smaller sleeve proxy gives still less pull. This is evidence that the tested proxy/fixture is inadequate, not evidence about the true skin force or proof that MuJoCo cannot fit a realistic garment.

## Results — identical real input traces across variants

All 13 good recordings (12 anonymized subject labels; one subject has two good traces). All reported forces in this table are N. Real median gripper-pull peak 10.037 N; real median absolute vertical peak 0.885 N. Error is median of per-trace unsigned-component RMSE, aligned to the recorded time during open-loop displacement replay, not a four-axis clinical force metric. `Skin` is the simulation's peak sum of cloth-to-arm contact vector magnitudes, not a ground-truth force measurement. The simulated gripper peak is from the summed equality reactions at the held vertices, tared to the settled starting pose; it includes contact, inertial and garment weight effects. Native physics timestep 10 ms, a 1.5 s settle per trial, fixed static arm fixture. Timings include model construction and replay, indicative under concurrent cloud load.

| Variant | Valid | >=7 N pull | Median pull peak | Max pull peak | Median pull RMSE | Median vertical peak | Median vertical RMSE | Median skin peak | Runtime s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| baseline | 13/13 | 0/13 | 0.648 | 0.960 | 3.068 | 0.112 | 0.157 | 0.964 | 9.13 |
| friction_low | 13/13 | 0/13 | 0.465 | 0.779 | 3.113 | 0.133 | 0.155 | 0.803 | 9.75 |
| friction_high | 13/13 | 0/13 | 0.944 | 1.331 | 3.010 | 0.112 | 0.158 | 1.353 | 9.87 |
| edge_soft | 13/13 | 0/13 | 0.342 | 0.486 | 3.126 | 0.121 | 0.142 | 0.459 | 10.26 |
| edge_stiff | 13/13 | 0/13 | 0.791 | 1.643 | 3.050 | 0.108 | 0.154 | 1.260 | 9.64 |
| light | 13/13 | 0/13 | 0.554 | 0.947 | 3.113 | 0.091 | 0.161 | 0.819 | 9.67 |
| heavy | 13/13 | 0/13 | 0.881 | 1.547 | 2.992 | 0.171 | 0.151 | 1.326 | 10.80 |
| narrow | 13/13 | 0/13 | 1.110 | 1.570 | 3.031 | 0.203 | 0.154 | 1.869 | 12.17 |
| wide | 13/13 | 0/13 | 0.566 | 0.577 | 3.079 | 0.144 | 0.144 | 0.732 | 9.49 |

The widest improvement in force magnitude is still nowhere near the measured scale. The narrow sleeve has the largest median pull, 1.110 N (11% of measured median), while heavy sleeve yields the lowest median pull RMSE, 2.992 N, only about 2.5% lower than baseline 3.068 N. None qualifies. Do not silently select any of these as a calibrated model. The `EDGE_SOLIMP` class parameter affects both edge and held-connect equalities in the actual Gym class; that sensitivity row is a combined constraint-impedance perturbation, not a pure material stretch identification. Width changes actual area/mass as expected at fixed areal density. The fixture is nominal source arm geometry, not a randomized Assistive Gym `ASSISTIVE_BODY=real` person: the point was to get a similar recorded linear pull with the *actual native Gym Sleeve geometry/material class* while removing robot and human motor confounds. Consequently this does not measure the live full-task controller or compare real and legacy body variants.

## Reaction verification (analytic, not physical dressing validation)

- Weight-alone predeclared check: expected 0.3258785 N, measured vertical reaction -0.3237476 N, relative vertical error 0.654%, no warnings. This small sleeve was still mildly oscillating at 3 s (0.04569 N lateral mean); do not interpret it as a fully static measurement.
- Follow-up synthetic balance with a long time average (last 10 of 20 seconds, no arm), same `reaction` implementation: mean gravity-only vector [~0, 0.001104, -0.325882] N vs [0, 0, -0.325879] N, 0.34% relative vector error. With known +0.5 N lateral load distributed across sleeve vertices, measured [−0.000007, 0.500069, −0.325603] vs [0, 0.5, −0.325879] N, 0.048% relative vector error; zero warnings. Therefore the reaction projection is not obviously missing lateral load. Model fidelity and actual gripper protocol remain the primary limitations.

## System identification status

`mujoco.sysid` is packaged in 4.2.0, but its optional imports silently fall back when dependencies are missing: in this isolated cloud runtime `Parameter`, `ParameterDict`, `optimize`, `build_residual_fn`, `SystemTrajectory`, `CustomRolloutFn` are not actually exposed. Explicit optimizer import reports `No module named 'absl'`; other optional modules are absent (`colorama`, `imageio`, `jinja2`, `plotly`, `tabulate`). See `sysid.json` and `check_sysid.py`. Since the 7 N feasibility gate failed, we left existing environments untouched and did not install extras or fit anything. Source inspection of the installed package confirms `optimize(initial_params,residual_fn,optimizer=...)` and a custom-rollout path in `build_residual_fn`; a future fit should use the mocap-driven replay and custom grip-reaction observation, not just a default control-input trajectory. Documented extras: `pip install 'mujoco[sysid]==4.2.0'` into a fresh environment. For any future identified parameters, compare with equal-budget derivative-free search and use subject-level splits; nonlinear contact, unknown garment geometry and unknown initial alignment undermine identifiability and uncertainty estimates. No held-out person results here: good traces were all inspected at a screening stage. A future split over the same labels should be called validation on previously screened data, not untouched external validation.

## Source/method provenance

Yu/Kapusta/Tan/Kemp/Turk/Liu, [Haptic Simulation for Robot-Assisted Dressing, ICRA 2017](https://repository.gatech.edu/server/api/core/bitstreams/f84800ca-2ffa-4310-a6bb-5635960910c1/content). The 35 traces found in the public [source tree pinned at 3047ed591a3409e0ac478b267a91abe9dcb58682](https://github.com/gt-rad/learning-forces/tree/3047ed591a3409e0ac478b267a91abe9dcb58682/physx_simulation/Data) consist of 13 good, 13 miss, 9 caughtmiss, 12 unique anonymized subject labels in total. `physx_simulation/source/CMAES/HapticObjective.cpp` parses time, position, pull, lateral, gravity force. `physx_simulation/config/config.ini` and `source/simulator/gownSimulator.cpp` define nominal forearm/upper arm dimensions, bent-elbow geometry and gripper positions. The original rig uses a whole gown mesh and plate gripper; the Gym's current sleeve uses a small, open truncated cone (108 vertices, 192 triangles), no self-collision, edge equality and bending tendons, with only three held points. Hence the native sleeve model has much less weight and a different contact topology. The arm's tapered radii are approximated with uniform-radius capsules and spheres; no individual anthropometry, garment drape or gripper trajectory beyond linear displacement/time is provided. No imported mesh, third-party code or raw force records are included here. No source license file was found; retain a local copy for analysis only. The derived per-run scalars and content SHA-256s permit verification without sharing raw traces.

## Reproduce

From repository root, in an isolated MuJoCo 4.2.0 Gym environment (not the existing default environment):

```bash
# Source is externally hosted. Keep it OUTSIDE this repository and do not redistribute it.
git clone --depth 1 --filter=blob:none --sparse https://github.com/gt-rad/learning-forces.git /tmp/dressing-force-data
git -C /tmp/dressing-force-data sparse-checkout set physx_simulation/Data physx_simulation/config physx_simulation/source/CMAES physx_simulation/source/simulator
git -C /tmp/dressing-force-data rev-parse HEAD  # must be 3047ed591a3409e0ac478b267a91abe9dcb58682
P=docs/experiments/2026-12-26-deepmind-preflight/dressing_calibration
export PYTHONPATH=. ASSISTIVE_FRICTION=true OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
python "$P/replay.py" --weight-test
python "$P/verify_reaction.py"
python -m unittest discover -s "$P" -p 'test_*.py' -v
python "$P/check_sysid.py"
python "$P/replay.py" --data /tmp/dressing-force-data/physx_simulation/Data --out /tmp/dressing-results-new.csv
python "$P/summarize.py" /tmp/dressing-results-new.csv
```

3 offline unit tests pass; `verify_reaction.py` passes both vector-force checks. Exact matched metrics `results.csv`, summaries `summary.json`, capability `sysid.json`, balance diagnostics `reaction.json`. This preflight used no paid compute or hardware.

**Recommended next work:** restore whole-gown geometry and grip topology in a properly matched fixture, validate the capture and calibrated material range with a physical instrumented mannequin/cloth protocol rather than increasing friction until a target peak appears; recalculate a force-range gate before fitting with SysID. Keep 10 N and 15 N as internal simulated evaluation limits only, not clinically established bounds. Do not publish claims of measured human skin force based on these gripper measurements.

Signed: subagent of Dot (OpenAI), cloud


## Interpretation correction — independent cross-review, 26 December

The original experiment and predeclared 7 N feasibility screen are preserved as historical results, not a physical validation target. [Yu et al., ICRA 2017, Sec. VI.B.3](https://bpb-us-e1.wpmucdn.com/sites.gatech.edu/dist/9/231/files/2017/03/haptic-simulation-robot.pdf#page=6) describes terminating acquisition upon reaching the travel limit or a 10 N force threshold. Thus the successful-record median peak near 10 N is shaped by termination; it is not a force that a useful controller should seek. The screen failed as designed, but failure alone does not establish physical inadequacy and should not motivate increasing forces. An [independent cross-check](https://github.com/naveenbiitk/research-hub/blob/notes-deepmind-tools/projects/hri-assistive-sim/literature/deepmind-tools-2026-12-26/README.md) reported at 0.50 m travel approximately 4.5 N median real successful pull, 2.5 N real miss, and 0.2 N simulated sleeve-only pull; those are cross-review results, not independently rerun in this lane. The force-curve discrepancy remains; reconstructed garment/fixture geometry and matched-displacement curve evaluation are the better next calibration target. Do not tune a model to reach 10 N, or infer measured skin force or safety from gripper force. No revised fit or new runs are claimed.
