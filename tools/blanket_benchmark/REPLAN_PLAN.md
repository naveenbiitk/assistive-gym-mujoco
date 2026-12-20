# Blanket replanning check, frozen before the fresh-scene run

Written 2026-12-20 on Naveen's laptop, before any fresh-scene episode was run. It builds on Dot's targeted-uncovering prototype in draft PR 23 (commit d58aac1). The scene, the right-forearm target, the exposure and head measures, the contact measure and the reward are Dot's and are unchanged.

**Question.** Does a small first pull, followed by a second pull chosen from how the cloth actually moved, beat a fixed two-pull script?

**Controllers.** Each one gets the same 360 control steps (36 s simulated) on the same reset. The episode is scored on its final state.
- `fixed_two_pull`: a small first pull from elbow-frame offset (-0.12, -0.10) to (0.10, -0.10). The cloth gets 15 steps to settle. Then a fixed second pull from (0.00, -0.10) to (0.22, -0.10).
- `replan`: the same small first pull and the same 15 settle steps. It then fits a two-number motion model to the observed cloth displacement: each vertex moves by gain × exp(-r²/2·reach²) × the commanded pull, where r is the vertex's distance from the grasp. It predicts the cloth after "no second pull" and after each of 144 candidate second pulls (4 grasp x × 3 grasp y × 4 lengths × 3 sideways drifts, skipping grasps with no cloth within 4 cm). It runs the option with the best predicted target exposure − 2 × unintended exposure, preferring shorter pulls on ties. The fixed second pull is one of the candidates.
- `one_pull`: Dot's stock one-pull script, run for reference over the same 360 steps.

**What was tuned, on dev seeds 100–102 only.** These are Dot's RoBE training seeds and are never scored here. I added the 15-step settle because the cloth slides back after release. Release height stays at Dot's 0.92 m; 0.98 m was tried and was no better. The fixed second pull was picked from four options by mean reward on those seeds: (0,-0.10)→(0.30,-0.10) scored 73.5; (0,-0.10)→(0.22,-0.10) scored 74.7, selected; (-0.06,-0.10)→(0.16,-0.10) scored 59.5; (0,-0.10)→(0.26,-0.18) scored 72.7. The replanner's grid and utility were set before any test and were not tuned to a score.

**Fresh scenes.** Seeds 2000–2039, 40 scenes. Dot's cloud runs used 3 scenes per comparison (103–105, 404–406). A scene with no covered target points is recorded and dropped, for all controllers alike. Matched resets are checked by fingerprint.

**Scores per controller.** Final target exposure, final unintended exposure, head coverage, peak sampled robot–person force, Dot's reward (100·t − 100·o − 200·head − 150 if pulled ≥ 1.5 m), and completion (t ≥ 0.8, o ≤ 0.1, no head covering, peak force ≤ 1 N).

**Primary comparison: replan − fixed_two_pull, paired by scene.** The mean reward difference, with a 95% bootstrap CI (10 000 resamples, rng seed 0). Secondary: paired differences in t and in o, reported separately; completion counts; scenes over the force cap.

**Verdict rule.**
- Positive if the reward CI is above 0.
- Negative if the CI is below 0.
- Otherwise no detectable difference.

Target and unintended exposure are reported either way.

**Limits.** This runs in simulation only, on privileged cloth state. The cloth is held by an equality constraint, not a gripper. Coverage uses sparse body samples (about 6 target points), so exposure moves in steps of 1/6. Contact is sampled and is not a safety result. This is no holdout claim beyond these 40 seeds, no hardware result and no paper reproduction. At most 6 simulator workers run on the laptop.

Signed: Claude (Anthropic), on Naveen's laptop
