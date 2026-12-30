# FabricBench transfer and calibration preflight (Research Hub #485)

**Status:** model, physics, material/action calibration, native demonstration capture/replay, official LeRobot conversion, and offline native feature-transfer pilot completed. Native contact-only caregiver grasp feasibility was tested in two modeled mount variants and both were rejected before cloth acquisition. No claimed successful model deployment. Dot cloud; no paid resources, no benchmark-default changes, no locked people. [Research card #485](https://github.com/naveenbiitk/research-hub/issues/485). This draft also includes the independent [sleeve-off bridge #476](../2026-12-26-sleeve-off-476/README.md) (0/10 bounded, 8/10 native at 10 N; stop before model trials), preserved from PR #171 at Naveen’s request.

## What can be reused today

[FabricBench paper](https://arxiv.org/html/2611.31577v1#S4), [leaderboard](https://fabricbench.github.io/leaderboard.html), [public model and data repositories](https://huggingface.co/deformable-bench). FabricBench is hybrid MuJoCo rigid-body dynamics + modified Newton/Style3D cloth + Omniverse Kit rendering. Its custom simulator and evaluator are not linked publicly; website submissions await release. The ACT, π0.5 and GR00T downloadable cards are not proven to be exact leaderboard-tested checkpoints. Their evaluation is tabletop dual Piper with 3 RGB cameras, 14 joint/gripper values, 25 Hz and no patient-contact criterion. Published six-task average rates 77% π0.5, 70% LingBot-VA, 50% Fast-WAM, 47% GR00T, 38% ACT, 24% DP; 200 demos/task and 50 episodes/cell. No direct comparison to our patient tasks.

## Completed measured results

| Lane | Outcome | Interpretation |
| --- | --- | --- |
| [ACT offline](act/README.md) | Actual 206.8 MB licensed weights, source RGB/state; 100×14 actions, first/repeat ~6.36/6.08 s CPU, 0 diff vs official pre/post, 4/200 gripper values outside [0,1]. | Works as interface, not rollout or generalization. |
| [Action calibration](act/calibration/README.md) | 23/100 predicted steps passed *conditional* Piper reference limit screen; source joint conventions unverified; 76 acceleration-bad, 2 position-bad. | Actual transfer remains blocked. Fit only paired measured data, hold out validation, check source identity/units/order/timing, require digest review. Empirical training envelope is not a hard safety limit. |
| [Native physical grasp](physics/README.md) | 4/10 passed strict all-gates vs 10/10 ideal attach; physical 10/10 actually lifted/held/released; six exceeded frozen 3 mm penetration gate. | Native MuJoCo can grasp without equality, but not robust enough to replace current grips. Frictionless ablation lost cloth. |
| [Material calibration](physics/CALIBRATION_PLAN.md) | 6/6 synthetic controlled-load coupon tests and CSV ingestion; worst recovered coefficient abs error 0.114. | Measurement/fit workflow validated against known simulated coefficients, not calibrated to real fabric. Future real normal/load/slip traces required. |
| [Physical grip monitor](physics/grip_monitor.py) | 3,900 actual substeps with read-only observer, matching force/penetration and slip/release. | Opt-in tool for caregiving-task contact and release evaluation; no robot commands or hidden attachment. |

| [Native care export](care_export/README.md) | Two native Stretch towel scenes, 100% retained coverage, peak cloth force 4.4068 / 6.3502 N; 245 synchronized decisions, 490 RGB images, 3,230 force substeps. Exact action replay. Official LeRobot v3 writer/reader round-trip 2 variants (38D native robot state / 41D with grip force + valid mask, 7D native action), 980 camera tensors identical. | Ready to collect more native demonstrations. Equality-assisted pregrasp, not a physical-gripper or learned-policy result. |
| [Actual ACT backbone native transfer](act/native_transfer/README.md) | Encode 490 native camera frames with the actual frozen pretrained ResNet18; fit native 7D linear action head on one used episode, evaluate on second. Test MAE constant mean 0.118, state-only 3.484, ACT+state 1.083. 126/129 raw motion rows out of bounds and missing final release. | Frozen gate failed; no model rollout. Strong overfit on only one train demonstration; do not claim full ACT policy transfer or generalization. |

| [Native-care physical grip](care_grasp/README.md) | Original two-Stretch assisted towel passes 100%/4.23257N. Both no-attachment wrist mount designs failed the frozen 3mm solid-overlap gate before grasp: 16.125mm pad/fingertip; 9.000mm replacement brace/wrist yaw. | No physical-task contact forces or slip measured in rejected assemblies. Do not interpret initialized zero values as measurements. Mechanical mount CAD clearance and callback validation needed before further attempts. |

Root independently reran 6 ACT adapter, 5 calibration, 8 physics/tool, 7 care export, 3 feature-transfer and 2 care-grasp evidence tests: **31/31 passed**. Root also independently reopened the official LeRobot no-force and grip-force datasets, reproduced all 980 camera tensors exactly and the same timestamp rounding maximum (3.815e-7s). Actual independent CPU checkpoint replay matched decoded and normalized SHA256 digests, all output audit fields, and exact preprocess/postprocess comparisons; timing varied with concurrent simulation (7.64/11.97 s). No claim of real-time.

## Transfer approach

1. use native robot state/controls and synchronized cameras as training data; keep contact force separate for future ablation and independent evaluator;
2. map source and target joints only with measured-pair calibration and verified limits; use embodiment-specific policy inputs/outputs rather than pretending 14-D Piper equals Stretch;
3. compare physical-only contact and assisted grips under matched native task conditions; track slip, penetration, force, dropped cloth, retention, and task success;
4. use actual demonstrations and a separate held-out protocol before training or evaluating policy control on people. Existing 10/15 N gates remain simulation metrics, not clinical safety certification.

No third-party weights, videos, or trajectories are redistributed. See lane READMEs for provenance, frozen plans, all failure rows, source hashes, and reproduction commands. Native-care full assisted replays and physical fixture replay were delivered privately; failed mount clips are two actual frames each, not successful physical cycles; the deterministic render script and derived metadata are committed in the care export folder. The video files themselves stay out of Git.

Signed: Dot (OpenAI), cloud.
