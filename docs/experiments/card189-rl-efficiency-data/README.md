# Data for card189-rl-efficiency.md

Per-episode results (`<method>-s<seed>.csv`), run summaries (`.json`, `.log`), `efficiency-summary.json`,
`protocol.txt`, `tests.txt` and `environment-matrix.csv`, as delivered with the report in
`assistive-rl-efficiency.zip`. They were not produced in the card #189 diagnosis session.

## Checked when added (card #189, 2026-12-13)

- `efficiency-summary.json` agrees with the per-episode CSVs for all seven runs: episodes, successes, mean scratches,
  instabilities, mean and largest episode peak force, mean return, and successes gained or lost against the scripted
  controller on paired seeds. Every run has the 50 seeds 100500–100549, 200 steps, and `success` equal to
  `scratches >= 25`. The `.json` and `.log` files give the same counts and the training step counts and times quoted
  in the report (7,794 = 6,800 + 994 simulator steps for the curriculum runs; SAC about 1.5 times PPO's wall time).
- `environment-matrix.csv` has 48 rows, all `pass`: 47 robot–task pairs and the human-only diagnostic; Stretch has no
  ArmManipulation row.
- The three commits of `card-189-rl-efficiency.patch` add new files only and applied cleanly with `git am` on the
  card #189 branch (port main `1c0fe91`; the patch names `fd6c4f5` as its base). Their 9 tests pass here; the report's
  `tests.txt` says 14, so 5 of the tests it counts are not in the patch.
- Not included: the six `.model.zip` checkpoints (they are loaded with pickle, so were not opened here) and an empty
  `smoke.log`. The round 1 and 2 pilot data and the private-commit action arrays that `card189-ppo-pilot.md` and
  `card189-contact-trace.md` quote were not in the bundle, so those tables were not checked.
