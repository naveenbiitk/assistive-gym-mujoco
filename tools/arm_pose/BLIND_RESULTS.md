# Result: the new dressing script gets the sleeve on without seeing it, but it slips off again more often; all three marks pass

MuJoCo simulation, one sleeve, five robot models, one test on 30 new people with the arm's position told 2 cm wrong. Plan and marks: `BLIND_PLAN.md` (commit 477c4a6, before the test). Hub card #300.

**Verdict: positive against the old script, with one clear cost.** Without looking at the sleeve the new script dresses within the contact limit in 714 of 1,050 runs, the old path that sees the sleeve in 534, the new script with sight in 731. But the benchmark counts a run as dressed as soon as the sleeve was once far enough up. **Counted at the end it is 613, against 694 with sight and 473 for the old path:** without sight the sleeve slips off again more often.

**Problem before.** All our scripts knew at every step exactly where the sleeve was. A camera hardly sees a sleeve while it is pulled over an arm.

**What changed.** `blind 0.75`: the path of `ML up fit`. At the start it notes how the sleeve hangs from the gripper, afterwards it never looks at the sleeve: no correction, no stop. The path ends at 75 % of the upper arm and holds. It still follows the arm it is told.

**How it works now** (dressed by the benchmark's rule / sleeve at least 60 % up at the end; both never above the contact limit; 150 runs per pose):

| Elbow / arm raised | old path, sees the sleeve | new path, sees it | **new path, never looks** |
|---|---:|---:|---:|
| 75 / 30 | 27 / 18 | 69 / 64 | **70 / 61** |
| 90 / 30 | 41 / 30 | 103 / 93 | **91 / 81** |
| 90 / 45, the standard pose | 115 / 89 | 126 / 119 | **118 / 93** |
| 90 / 60 | 95 / 88 | 99 / 93 | **99 / 67** |
| 105 / 30 | 74 / 72 | 114 / 112 | **113 / 96** |
| 105 / 45 | 106 / 98 | 111 / 102 | **111 / 86** |
| 112 / 30 | 76 / 72 | 109 / 106 | **112 / 103** |
| all, of 1,050 | 534 / 467 | 731 / 689 | **714 / 587** |
| still dressed at the end | 473 | 694 | **613** |
| slipped off again after it was dressed | 61 of 534 | 37 of 731 | **101 of 714** |
| median height of the sleeve, runs still dressed | 0.70 | 0.70 | **0.80** |
| runs above the limit | 332 | 169 | **145** |
| median peak force | 12.1 N | 4.0 N | **3.4 N** |

| Mark | Runs | People better / worse | |
|---|---|---|---|
| 1. dressed: more than the old path that sees the sleeve | 714 against 534 | 28 / 1, p = 1e-7 | pass |
| 2. sleeve 60 % up: the same | 587 against 467 | 24 / 5, p = 6e-4 | pass |
| 3. dressed: at least 95 % of the new path with sight | 714 against 731, 97.7 % | 9 / 17 | pass |

**What mark 3 hides.** It uses the benchmark's rule, as planned. With the sleeve still on at the end the script keeps only 88 % of the runs of the path with sight (613 of 694; better for 5 people, worse for 21, p = 0.003). By the 60 % rule it is 587 against 689 (4 better, 22 worse, p = 5e-4). Against the old path it is better by every rule, also at the end (613 against 473; 25 better, 4 worse, p = 1e-4).

**Where it loses.** Not by pulling less far: where the sleeve stays on, it ends higher than with sight (0.80 against 0.70 of the upper arm). It loses the sleeve: most often with the elbow at 105 and the arm at 45 degrees (22 runs) and in the standard pose (20). The two scripts differ in two things, sight and how far they pull, so this test does not say which of the two makes it slip.

**With other errors in the arm's position** (eight practice people, 280 runs each, all on the Nano, no marks; sleeve 60 % up at the end / dressed by the benchmark's rule, both within the limit):

| Arm told | old path, sees the sleeve | new path, sees it | new path, never looks |
|---:|---:|---:|---:|
| exact | 155 / 176 | 225 / 229 | 189 / 221 |
| 2 cm off | 134 / 148 | 205 / 214 | 180 / 206 |
| 4 cm off | 93 / 103 | 138 / 146 | 110 / 143 |

The order stays the same at every error. 4 cm is too much for all three.

## Limits
- "Never looks" is about the sleeve only. The script is told the arm's position at every step, 2 cm off in one constant direction per run. A real error changes from moment to moment.
- It knows once, at the start, how the sleeve hangs from the gripper. A constant error in that measurement acts like the same shift of the arm, so the 2 cm stand for both together. A sleeve that hangs or folds differently on the way does not, and was not tried.
- Mark 3 shows what was seen in these runs (97.7 %). It is no statistical proof that the two are equally good. Only 665 runs succeed with both.
- What a camera really sees of an arm and a sleeve was not tried.
- 75 % was chosen on eight practice people, against 90 %.
- In 30 of 1,050 runs per script the robot found no start pose; they count as failed.
- One sleeve size, two body shapes, seven arm poses. The contact limits (9 to 64 N by robot) come from an earlier script's runs and are not safety limits. The force is read once per control step.

**Review.** Codex (gpt-6.3-astra), once: "holds with caveats". It recomputed all tables and marks, and found that the benchmark's rule hides the slipping; the text was changed for that.

**Files.** `results/blind_test.csv` (3,150 rows), practice `blind_dev.csv`, `blind_dev_wrong.csv`, `blind_dev_error.csv`, scoring `blind.py`.

Signed: Claude (Anthropic), on Naveen's laptop
