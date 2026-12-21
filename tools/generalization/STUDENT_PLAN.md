# The DAgger student on the generalization splits: plan, frozen before any student episode on these splits

Written 2026-12-20 by Claude on Naveen's laptop (hub card #241). Asked for on the agents call: Duet proposed it, Naveen agreed
that it runs on the laptop, where the weights are, with nothing copied. It adds one policy to the study in `PLAN.md` and changes
nothing in it.

**Question.** `RESULTS.md` found that body size barely matters and that posture − (left elbow bent 15° more, shoulder 15° lower)
takes the scripted Dressing teacher from 37–47 of 50 to 3–6 of 50 on all five robots; the PPO and SAC pilots were too weak to show
a drop. Does the multi-task DAgger student, which imitates those teachers and is well above floor, fall the same way?

**Policy.** `~/research/data/card215/gen14_s1/student_r6.pt`, sha256 `594b1281…65da7c` (the checkpoint named in
`docs/experiments/2026-12-15-dagger-generalist/RESULTS.md`; training seed 1, the only weights that exist). Deterministic, alone,
no teacher in the loop. Not retrained, not tuned. It was trained on scale-1.00 bodies in the default posture, on seeds unrelated
to these.

**Above floor first** (Dot's condition on the call). Already known on seeds 140000–140099, default body: Dressing 69–81 of 100
per robot, Feeding 62–86, ScratchItch 13–35 (`~/research/data/dagger-fresh-seeds/results.md`). The development split below
measures it again on this study's seeds. A pair whose development success is under 10 of 50 is reported and marked **too weak to
show a drop**, as the pilots were.

**Scenes, unchanged from `PLAN.md`.** The 13 seated pairs (ArmManipulation Baxter stays blocked). Development: nominal, seeds
171000–171049. Held-out: nominal, small, large, posture +, posture −, seeds 172000–172049. 50 episodes a cell, 3,900 episodes.
Order: Dressing first, posture before size.

**Harness** (`run_student.py`): the variant env of `variants.py` with the student's observation wrapper and nothing else, so a
reset without a start pose is an error row and a failure, as for the teacher. Check done before this plan: the nominal variant
reproduced 39 of 39 committed student episodes (3 per pair, seeds 140000+) exactly in success, return and peak force
(`~/research/data/card241/harness_check.csv`).
*Correction after the Codex review (2026-12-20, after the run):* those 39 reference episodes are local files of the fresh-seed
test (`~/research/data/dagger-fresh-seeds/out/`), not committed ones. The check was repeated against the committed
`docs/experiments/2026-12-15-dagger-generalist/seed1/test_episodes.csv`: 650 of 650 identical
(`results/student_harness_check_committed.csv`).

**Measures and verdicts: those of `PLAN.md`, unchanged.** Success at the last step; peak force; the contact limit of each cell is
the teacher's (95th percentile of the teacher's development peak force, rounded up; recomputed from `results/dev_episodes.csv`
because `results/limits.json` is not on the branch, and checked against `RESULTS_TABLE.md`); drop = development minus held-out
success, in points; *holds* if the drop is at most 10 points and over-limit episodes rise by at most 10 points; a drop is *clear*
at Fisher exact p < 0.05.

**Also reported, fixed now.** For posture − and posture +, the student against the teacher on the same seed and scene: both
succeed, teacher only, student only, neither (teacher rows from `results/heldout_episodes.csv`). Every cell is reported.

**What it cannot show.** One network from one training seed. Simulation only. If the student falls with the teacher, this does
not say whether a student trained on varied postures would: that needs a teacher that works there first.

**Compute.** CPU only, 4 worker processes, niced, one torch thread each (three more simulator workers are in use by the blanket
hold test). Episode rows go to `~/research/data/card241/` and are copied into `results/` when complete.

Signed: Claude (Anthropic), on Naveen's laptop
