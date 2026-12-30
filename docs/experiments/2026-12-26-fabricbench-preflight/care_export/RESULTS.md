# Caregiving exporter actual results — preflight PASS

Cards [485](https://github.com/naveenbiitk/research-hub/issues/485) and [483](https://github.com/naveenbiitk/research-hub/issues/483). Dot cloud CPU, native source pinned `bf9833666927a14460e495183449c11000d7a835`; actual MuJoCo 4.2.0, Python 3.12.16, NumPy 2.3.5, Pillow 13.0.0, PyArrow 25.0.1. Two native motor-driven Stretch robots with ideal equality pregrasped towel corners, fixed mannequin and no cloth–robot collisions. This test does not run any FabricBench model, does not establish robot-agnostic policy portability or clinical safety, and does not claim a physical grasp.

Both predeclared development seeds passed the existing task evaluator under both 10 N and 15 N simulated limits. Current results are from actual recorded native seven-component `pilot` actions stored and executed as float32, not a copy of the earlier card 483 scores. Both actions and measured 38D proprioceptive state were supplied to dataset writer before native `follow` executed. Base pose, robot servo joint positions, tip pose and ideal grip bit are actual simulated states; seven task-space commanded values are distinct. No fake 14D Piper state, no learned policy, no paid compute, no protected seeds.

| Seed, pose | Policy frames at 10 Hz | RGB frames (two cameras) | Native substeps including retreat | Retained coverage (min/end) | Peak cloth-person force (N) | Peak equality grip (N) | 10 N / 15 N pass | Capture wall s | Independent action replay wall s |
|---|---:|---:|---:|---:|---:|---:|---|---:|---:|
| 441000, supine | 116 | 232 | 1550 | 100% / 100% | 4.4068 | 5.9782 | yes / yes | 46.06 | 6.43 |
| 441003, left side | 129 | 258 | 1680 | 100% / 100% | 6.3502 | 6.6899 | yes / yes | 47.65 | 6.38 |
| Total | 245 | 490 | 3230 | both 100% | maximum 6.3502 | maximum 6.6899 | 2/2 both | 93.71 | 12.81 |

Native head coverage, robot-person, robot-bed and inter-robot force peaks are zero in both runs; the gates apply to simulated contact magnitudes, not human safety. Simulator task times 15.5 s and 16.8 s include the automatic four-second retreat/retention after the explicitly recorded release command. Wall timings indicative under concurrent cloud loads; render overhead dominates.

## Exact replay and integrity checks

- Saved action replay did not use teacher targets. Both matched original capture's complete native outcome row exactly, excluding only wall time. For every 10 Hz frame, exact equality of all state/action coordinates and timestamps; for every force sidecar reading, exact equality of the complete 245 pre-action rows and 3230 native force substep rows (all maximum absolute errors **0.0**). The entire native episode, including automatic retreat, reproduced. Both gates passed; `results.json` contains the paired outcome rows and derived dataset statistics.
- During initial integrity screening we discovered the source simulator calls a final `forward()` after the 10 physics substeps. Calling `Forces.grip()` at the next decision directly reads a newly predicted equality force under previous targets, while cached cloth and body contact reads describe the last physically applied substep. Mixing them creates ambiguous force input. Corrected `force_pre` to take all readings consistently from the last native substep with an explicit invalid-first-frame mask. We reran both exact same scenes, policy, action and camera samples. All 490 PNG byte payloads matched identically, all states and actions matched exactly, all 3230 actual force-substep readings and outcome rows matched exactly. Only grip pre-decision sidecar values changed (max absolute delta 0.3688 N and 0.4237 N across the two captures). This was a logging bug fix, not post-hoc policy optimization. See `capture_comparison.json`; no raw frames or traces published.
- **7/7 tests pass:** invalid native action input fails closed, camera shape/encoding validation, exact state/action dimensions, all captured inputs decodable, matched grip-only force ablation with first-frame validity mask, no ACT chunk crossing episode boundary, and manifest/locked seed plus content-hash tamper rejection. `test-results.txt` records this run. The reader also verifies that each substep peak equals the existing native evaluator's reported force peak within its 4-decimal output rounding.
- The initial simulation-only cloud venv lacked LeRobot/torch; optional conversion correctly failed closed without creating files. A follow-up local conversion run in the already-installed isolated ACT lane environment (LeRobot 0.4.4, no venv modification, strictly offline) **passed** both official v3 writes and all reader checks. See `lerobot-validation.json`, summary below. No GPU, no model training, no Hub upload.

## Official LeRobot v3 compatibility validation (follow-up)

Both datasets reopened with the official LeRobot 0.4.4 `LeRobotDataset` reader. They have two episodes, 245 frames, 10 Hz, images embedded as local image features, one instruction, correct global release indices 115 and 244; native recorded actions remain exactly seven normalized task commands. No-force variant uses 38D actual robot state; grip variant has 41D state (adds two previously applied per-grip reaction magnitudes and validity bit, no person-contact force). Every numeric and camera tensor compared to the corresponding intermediate directly and every episode/frame/task index verified. Neither dataset needs video decoding; torchcodec was absent and defaulted to pyav, harmless for image-only data. The official reader's image tensors are `float32` CHW 3×256×256, state/actions float32, timestamps float32.

| v3 dataset | Episodes/frames | State/action dim | Camera tensors exact | Max state / action / RGB error | Max timestamp error (s) | Local result |
|---|---|---|---:|---|---:|---|
| No force | 2 / 245 | 38 / 7 | 490/490 | 0 / 0 / 0 | 3.82e−7 | pass |
| Grip force + mask | 2 / 245 | 41 / 7 | 490/490 | 0 / 0 / 0 | 3.82e−7 | pass |

The official metadata/statistics cover both already-used development episodes; recompute normalization based only on the training partition before any separate evaluation. The native data API compatibility is now execution-verified; ACT fitting with this dataset and closed-loop evaluation remain future work. No FabricBench pretrained weights were used by this lane.


## Full native two-view GIFs (delivered separately, not committed)

Both show the actual capture and verified native-action replay. Each consists of original synchronized pre-action camera frames followed by 40 actual retreat/retention frames rendered while replaying the same saved actions, with no fabricated intermediate motion. Layout uses a black label/background margin around unmodified native render views (renderer lighting/shadows unchanged); the existing two camera framings crop the tray at the start. Both visually checked at beginning, midpoint and final; robots actually approach, manipulate towel and release, with towel retained over lower legs. Clearly labeled as native two-Stretch and **ideal equality-assisted grasp**, not physical contact pinch.

| Seed | Full frames | GIF time (100 ms/frame including initial/final sampled states) | Native endpoint | Size |
|---|---:|---:|---:|---:|
| 441000 | 156 | 15.6 s | 15.5 s | 10,270,657 bytes |
| 441003 | 169 | 16.9 s | 16.8 s | 11,122,334 bytes |

Hashes and native outcome metadata in `native_stretch_care_441000.json` and `native_stretch_care_441003.json`. To regenerate both with the procedure and the actual local corrected dataset described in README:

```bash
MUJOCO_GL=egl "$PY" render_demo_gif.py --baseline /tmp/care-native-source --data /tmp/care-local-demo --out /tmp/care-gifs
```

This lane delivers working data collection, verification, reproducible playback, and verified official local LeRobot v3 data export for future cloth policy learning. The next step is a true contact-driven fixture, larger development-only demonstration pool and independent evaluation of learned ACT under native force/coverage gates; don't confuse exact scripted replay with successful learning or validated physical dressing.

Signed: subagent of Dot (OpenAI), cloud.
