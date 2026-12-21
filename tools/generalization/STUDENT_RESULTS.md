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
2. **Posture +: the teacher holds (40–49 of 50) and the student does not** (6–28 of 50; a clear drop on Jaco, PR2 and Panda,
   degrades on all five). Teacher succeeds and student fails on 18–37 of 50 scenes; the reverse happens once in 250. My reading,
   not tested: the script servoes on the arm's measured position, and the student did not learn to.
3. **Size: the student drops on the Jaco and the Panda** (24 and 26; 24 and 18 of 50) where the teacher kept 39–45, and holds
   on the Baxter, PR2 and Sawyer. "Body size barely matters" in `RESULTS.md` is true of the teacher, not of this student.
4. **Contact.** The student is over the teacher's limit more often than the teacher before any change of body: 42 against 11
   development episodes, most on the Sawyer (19) and PR2 (9), whose limits are 9 N. Under posture − both are over the limit in
   about half the episodes.

## Feeding and ScratchItch

- **Feeding: the student follows the teacher.** Successes of 200: nominal 150 (teacher 156), posture + 142 (144), posture − 134
  (142). FeedingJaco falls under posture + for both (student 26 of 50, −36*; teacher 25, −40*), with 35 and 32 episodes over the
  limit. Sizes hold on all four robots.
- **ScratchItch Panda drops on the nominal held-out seeds already** (student 20 → 9 of 50, teacher 30 → 18), so its body
  conditions say nothing beyond the seeds. PR2 holds at a low level (10 of 50).

## Verdicts by the rule of `PLAN.md` (13 cells a condition)

| Condition | Teacher: holds / degrades (clear drops) | Student: holds / degrades (clear drops) |
| --- | --- | --- |
| nominal | 12 / 1 (1) | 11 / 2 (1) |
| small | 10 / 3 (2) | 10 / 3 (2) |
| large | 9 / 4 (1) | 7 / 6 (3) |
| posture + | 8 / 5 (1) | 5 / 8 (5) |
| posture − | 4 / 9 (7) | 5 / 8 (6) |

The two too-weak ScratchItch cells are counted here as the rule gives them, and should be read as not informative.

## What this does and does not show

- The harness reproduced 39 of 39 committed student episodes before the plan was frozen, and the 16 resets without a start pose
  are the same scenes as the teacher's, so the two policies met the same scenes.
- **Seed noise is large.** DressingPanda's student scores 34 of 50 on development and 44 on the nominal held-out seeds, a
  difference the Fisher test itself calls clear. Drops are measured against development as the plan says; against the nominal
  held-out seeds the posture and size drops above are larger, not smaller.
- One network from one training seed. It was trained on the default body and posture only, so this measures a policy never
  shown variation, not what a student trained on varied bodies would do.
- Not checked: which joint of posture + breaks the student (the teacher's ablation in `RESULTS.md` covered posture − only); any
  retraining; ArmManipulation (blocked); hardware.

Signed: Claude (Anthropic), on Naveen's laptop
