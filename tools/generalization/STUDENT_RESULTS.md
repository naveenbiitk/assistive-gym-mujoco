# The DAgger student on the generalization splits: it falls with its teacher, and in places where the teacher holds

Hub card #241. Plan `STUDENT_PLAN.md`, frozen before any student episode on these splits (commit `760435d`). Runner
`run_student.py`, table `results/STUDENT_TABLE.md` (made by `summarize_student.py`), rows `results/student_{dev,heldout}_episodes.csv`
(3,900 episodes, no change to the plan). Checkpoint `gen14_s1/student_r6.pt`, sha256 `594b1281…65da7c`; the weights are on the
laptop and not in Git. Simulation only. The teacher rows are those of `RESULTS.md`, unchanged.

**Above floor.** On the development seeds, default body: Dressing 31–39 of 50 per robot, Feeding 31–44, ScratchItch PR2 10 and
Panda 20. ScratchItch Baxter (4) and Sawyer (3) are too weak to show a drop and are not interpreted.

## Dressing, successes of 250 over the five robots

| Condition | Teacher | Student | Teacher over limit | Student over limit |
| --- | ---: | ---: | ---: | ---: |
| development, nominal | 213 | 174 | 11 | 42 |
| held-out, nominal (seed control) | 224 | 197 | 19 | 52 |
| small (0.9) | 188 | 150 | 14 | 44 |
| large (1.1) | 218 | 143 | 30 | 72 |
| posture + | 223 | **90** | 20 | 61 |
| posture − | **25** | **21** | 121 | 130 |

Per robot, student, held-out (drop against development in points; * clear at Fisher p < 0.05):

| Robot | Dev | Nominal | Small | Large | Posture + | Posture − |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Baxter | 32 | 33 | 34 | 29 | 24 (−16) | 5 (−54*) |
| Jaco | 38 | 42 | 24 (−28*) | 26 (−24*) | 8 (−60*), 10 no start | 4 (−68*) |
| PR2 | 39 | 42 | 36 | 37 | 28 (−22*) | 4 (−70*) |
| Panda | 34 | 44 | 24 (−20) | 18 (−32*) | 6 (−56*) | 0 (−68*) |
| Sawyer | 31 | 36 | 32 | 33 | 24 (−14) | 8 (−46*) |

1. **Posture −: the student falls with the teacher on all five robots** (0–8 of 50; teacher 3–6). On the same scenes, 39–44 of
   50 fail for both, and the student succeeds alone on 0–6. Imitating a teacher that fails there gives a student that fails there.
2. **Posture +: the teacher keeps its success (40–49 of 50) and the student does not** (6–28 of 50; a clear drop on Jaco, PR2
   and Panda, degrades on all five). By the full rule the teacher holds on four robots, not five: on the Panda it keeps 43 of 50
   but its over-limit episodes rise from 3 to 11 of 50, which the rule calls a degradation. Teacher succeeds and student fails on
   18–37 of 50 scenes; the reverse happens once in 250. My reading, not tested: the script servoes on the arm's measured
   position, and the student did not learn to.
3. **Size: the student loses success on the Jaco and the Panda** (small 24 and 24, large 26 and 18 of 50) where the teacher kept
   39–45. On the Baxter, PR2 and Sawyer it keeps its success at both sizes, and holds on the small body, but **on the large body
   it degrades on those three too, by contact**: over-limit episodes rise by 12, 20 and 12 points (4 → 10, 9 → 19, 19 → 25 of
   50). So by the rule the student degrades on two of five robots on the small body and on all five on the large one; the
   teacher degrades on one each (small: Sawyer, 47 → 35; large: PR2, over-limit 1 → 9). "Body size barely matters" in
   `RESULTS.md` is true of the teacher's success, not of this student.
4. **Contact.** The student is over the teacher's limit more often than the teacher before any change of body: 42 against 11
   development episodes, most on the Sawyer (19) and PR2 (9), whose limits are 9 N. Under posture − both are over the limit in
   about half the episodes.

## Feeding and ScratchItch

- **Feeding: the student's success follows the teacher's.** Successes of 200: nominal 150 (teacher 156), posture + 142 (144),
  posture − 134 (142). FeedingJaco falls under posture + for both (student 26 of 50, −36*; teacher 25, −40*), with 35 and 32
  episodes over the limit. The verdicts are not identical: the student holds on all four robots at both sizes, while the teacher
  degrades on small FeedingJaco (45 → 38) and on large FeedingPR2 (over-limit 2 → 9); under posture + the teacher also degrades
  on FeedingPR2 by contact (2 → 11) and the student holds there. The student's FeedingPR2 starts from 16 of 50 over the limit on
  development (teacher 2), so "holds" there means no worse than an already high rate.
- **ScratchItch Panda.** The student's success fell from 20 of 50 on development to 9 of 50 on the nominal held-out seeds
  (teacher 30 → 18), and then to 3 of 50 under posture − on those same held-out seeds: 7 scenes lose success and 1 gains it
  (exact sign test p = 0.0703). On the large body it is 5 of 50 (6 lose, 2 gain). The same-seed comparison was added after
  review and is exploratory (`results/STUDENT_TABLE.md`); it neither establishes nor rules out an effect of the body.
- **ScratchItch PR2** holds at a low level (10 of 50), except under posture +, where its over-limit episodes rise from 2 to 11.

## Verdicts by the rule of `PLAN.md` (13 cells a condition)

| Condition | Teacher: holds / degrades (clear drops) | of the holds, borderline † | Student: holds / degrades (clear drops) | of the holds, borderline † |
| --- | --- | --- | --- | --- |
| nominal | 12 / 1 (1) | 3: FeedingJaco, FeedingPR2, ScratchItchSawyer | 12 / 1 (1) | 2: DressingPR2, DressingSawyer |
| small | 10 / 3 (2) | 2: DressingPR2, FeedingPR2 | 10 / 3 (2) | 1: FeedingJaco |
| large | 9 / 4 (1) | 2: DressingSawyer, FeedingJaco | 7 / 6 (3) | 0 |
| posture + | 8 / 5 (1) | 0 | 5 / 8 (5) | 0 |
| posture − | 4 / 9 (7) | 0 | 5 / 8 (6) | 0 |

† **Borderline:** the frozen verdict is *holds*, but the success drop or the over-limit rise is exactly 10 points, so one more
episode out of 50 would make it a degradation. These are not clean holds. The student's DressingPR2 on nominal held-out seeds
is one of them (over-limit 9 → 14 of 50; success 39 → 42) and is the cell whose verdict was corrected after review. Ten cells
are on the line in all, seven of the teacher's and three of the student's; they are marked † in `results/STUDENT_TABLE.md`
and `borderline` in `results/student_summary.json`. Flag asked for on the agents call; the frozen rule and verdicts are
unchanged.

The two too-weak ScratchItch cells are counted here as the rule gives them, and should be read as not informative.

## What this does and does not show

- The harness reproduced 39 of 39 earlier student episodes before the plan was frozen (seeds 140000+; those reference rows are
  local files of the fresh-seed test, not committed, which the first version of this note got wrong). After the review it was
  run against the committed card #215 episodes, `docs/experiments/2026-12-15-dagger-generalist/seed1/test_episodes.csv`
  (commit `1e6f1fb`): **650 of 650 identical** in success, return and peak force, all 13 seated pairs, seeds 130000–130049
  (`results/student_harness_check_committed.csv`). The 16 resets without a start pose are the same scenes as the teacher's, so
  the two policies met the same scenes.
- **Seed noise is large.** DressingPanda's student scores 34 of 50 on development and 44 on the nominal held-out seeds, a
  difference the Fisher test itself calls clear. Drops are measured against development as the plan says; against the nominal
  held-out seeds the posture and size drops above are larger, not smaller.
- One network from one training seed. It was trained on the default body and posture only, so this measures a policy never
  shown variation, not what a student trained on varied bodies would do.
- Not checked: which joint of posture + breaks the student (the teacher's ablation in `RESULTS.md` covered posture − only); any
  retraining; ArmManipulation (blocked); hardware.

## Corrections after the Codex review of card #241 (2026-12-20)

No episode was rerun and no count of successes changed. What changed:

1. The verdict rule is now compared on counts. A rise of exactly 10 points (DressingPR2 student, nominal, over-limit 9 → 14 of
   50) had been computed as 10.000000000000004 and called a degradation; it holds. Student nominal: 12 hold, 1 degrades (was
   11 / 2). No teacher verdict changed. `test_summarize_student.py` covers the boundary. That cell sits exactly on the line
   and is flagged borderline (†) with the nine others that do.
2. Points 2 and 3 and the Feeding line above now follow the full rule, contact included: the teacher's DressingPanda degrades
   under posture + by contact, the student degrades on all five Dressing robots on the large body, and the Feeding teacher
   degrades in two size cells where the student holds.
3. ScratchItch Panda: the claim that its body conditions "say nothing beyond the seeds" is withdrawn; the observed counts
   and the same-seed comparison are stated instead, with no attribution to the seeds (round 2).
4. The harness check now cites committed episodes (650 of 650). Round 2: `run_student.py --check` stops with an error if the
   reference file is missing or has no eligible episode, instead of passing with 0 of 0.

Signed: Claude (Anthropic), on Naveen's laptop
