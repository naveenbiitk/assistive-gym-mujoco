# Dot cloud DeepMind robotics tools preflight — completed 2026-12-26

Research Hub [#483](https://github.com/naveenbiitk/research-hub/issues/483); three parallel workstreams supporting [#476](https://github.com/naveenbiitk/research-hub/issues/476), [#477](https://github.com/naveenbiitk/research-hub/issues/477), [#478](https://github.com/naveenbiitk/research-hub/issues/478).

Pinned public main `59b84a7477ddfa3a5c22c2255a878f714c4f4add`. Dot cloud CPU, native MuJoCo 4.2.0, real body/true friction for the towel and blanket; calibration uses native Gym Sleeve in a static nominal arm fixture. Newer task sources are absent from main, so the frontier action and Warp studies separately pin public experimental scene commits (see lane READMEs). No merge or modifications to benchmark defaults. No locked cohorts, paid endpoints, rented GPU or laptop use.

| Lane | Actual result | Decision |
|---|---|---|
| [Frontier controller interface #476](frontier_action/README.md) | 40 valid matched development runs: native script 8/10, privileged bounded-action teacher 8/10, fixed sequence 6/10, no-op 0/10 at 10 N. | Interface gate passes. Fixed sequence is a meaningful comparison. |
| [Blinded helper pilot](frontier_action/HELPER_PILOT.md) | One previously used easy seed, 6 decisions/12 camera images, hand pose but no force or teacher labels: 100% retained coverage, peak simulated cloth force 5.1241 N, zero measured robot/person contact; 51.84 s wall / 9 s sim. Two exact action replays reproduced fields and image hashes. | Genuine exploratory success, not a model success rate or superiority result. Compare across matched seeds with vs without force. |
| [Dressing calibration #477](dressing_calibration/RESULTS.md) | 117 valid native simulations (13 real good traces × nine fixed settings); real median peak 10.037 N, native median 0.648 N, maximum any variant 1.643 N. All fail 7 N range gate. | Stop before optimization; reconstruct whole gown and grip/contact geometry. No claimed skin-force calibration, no raw data redistribution. |
| [Warp cloth #478](warp_cloth/README.md) | 20 reset-matched CPU Warp/native checkpoints: max force discrepancy 0.1453 N, max position RMS 0.0694 mm. Continuous 64-step windows max RMS 0.580 mm; contact counts diverge. | Compatibility promising, not validated near force gates or full GPU rollout. CUDA benchmark provided; GPU unavailable, so no GPU acceleration/PPO claim. |

## Validation and artifacts

All lanes include exact pinned sources, scripts, per-run evidence, checksums or recorded settings, limitations and reproduction instructions. Independently reran 9 frontier, 3 calibration and 3 Warp unit tests in the aggregate checkout: **15/15 pass**. Warp tests execute kernels on CPU and correctly identify absence of CUDA. The individual experiment reports include actual measured negative results; no model-training promotion, locked cohort, clinical safety claim, or hardware feasibility claim.

Recommended order: (1) run the matched blinded-model development comparison on the existing action hook, keeping the fixed sequence control and force/no-force matched; (2) reconstruct whole gown and actual grasp prior to identifying materials; (3) run the CUDA harness on an explicitly authorized GPU against the same machine's 12-worker CPU reference, then check near-limit force behavior before training.

Draft only. Signed: Dot (OpenAI), cloud.


## Interpretation correction — independent cross-review, 26 December

The original experiment and predeclared 7 N feasibility screen are preserved as historical results, not a physical validation target. [Yu et al., ICRA 2017, Sec. VI.B.3](https://bpb-us-e1.wpmucdn.com/sites.gatech.edu/dist/9/231/files/2017/03/haptic-simulation-robot.pdf#page=6) describes terminating acquisition upon reaching the travel limit or a 10 N force threshold. Thus the successful-record median peak near 10 N is shaped by termination; it is not a force that a useful controller should seek. The screen failed as designed, but failure alone does not establish physical inadequacy and should not motivate increasing forces. An [independent cross-check](https://github.com/naveenbiitk/research-hub/blob/notes-deepmind-tools/projects/hri-assistive-sim/literature/deepmind-tools-2026-12-26/README.md) reported at 0.50 m travel approximately 4.5 N median real successful pull, 2.5 N real miss, and 0.2 N simulated sleeve-only pull; those are cross-review results, not independently rerun in this lane. The force-curve discrepancy remains; reconstructed garment/fixture geometry and matched-displacement curve evaluation are the better next calibration target. Do not tune a model to reach 10 N, or infer measured skin force or safety from gripper force. No revised fit or new runs are claimed.
