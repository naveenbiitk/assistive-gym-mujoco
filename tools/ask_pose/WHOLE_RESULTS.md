# Result: the whole robot beats the old one, but is not shown to be better than each of its parts; two of three marks pass

MuJoCo simulation, one sleeve on the left arm, five robot models, 300 new people, run once. Plan and marks: `WHOLE_PLAN.md` (commit b6e731c, before the test). Hub card #304.

**Verdict: mixed.** The robot that asks when the arm looks low, is told an arm 2 cm off and never looks at the sleeve reaches the goal with 177 of 300 people, the old robot with 133, and it presses too hard on 32 people instead of 100. But by this goal it is not shown to be better than either of its parts alone (167 and 163). Mark 2 is missed.

**Problem before.** The new path, dressing without sight of the sleeve, and asking for a raised arm each worked alone. Nobody had tried them together, with errors in what the robot is told, and with the stricter goal.

**Goal.** At the end the sleeve's middle is at least 60 % up the upper arm, and the force was never above the robot's contact limit.

**How it works now.** The same 300 people and the same errors for all ways:

| Way | Goal reached | Dressed by the benchmark's rule, within the limit | Over the limit | Median peak force | Asked |
|---|---:|---:|---:|---:|---:|
| old path, sees the sleeve, never asks (**old robot**) | 133 | 159 | 100 | 12.8 N | 0 |
| old path, sees the sleeve, asks | 163 | 199 | 66 | 5.3 N | 99 |
| blind path, never asks | 167 | 205 | 58 | 4.0 N | 0 |
| **blind path, asks (whole robot)** | **177** | **235** | **32** | **1.9 N** | 99 |
| new path, sees the sleeve, never asks | 195 | 208 | 62 | 4.1 N | 0 |
| new path, sees the sleeve, asks | 227 | 245 | 35 | 2.0 N | 99 |

| Mark | Result | |
|---|---|---|
| 1. goal, against the old robot | 177 against 133, better 82, worse 38, p = 7e-5 | pass |
| 2. goal, against the blind path that never asks | 177 against 167, better 32, worse 22, p = 0.22 | **missed** |
| 2. goal, against the old path that asks | 177 against 163, better 57, worse 43, p = 0.19 | **missed** |
| 3. fewer people over the limit than the old robot | 32 against 100, better 75, worse 7, p = 2e-15 | pass |

**Why mark 2 is missed.** The whole robot is gentle and gets the sleeve on, but does not keep it up. 91 people miss the goal without too much force: with 31 the sleeve was far enough up once and is off the upper arm at the end, with 14 it ends too low on the upper arm, with 12 it was on the upper arm but never far enough and is off at the end, with 33 it never got onto the upper arm, with one it ends just below 60 %. (Read from the highest and the last position in each run, not from watching the sleeve.) With 56 of these 91 the new path with sight of the sleeve reaches the goal. That path also pulls and stops a little differently, so sight is the likely reason, not a proven one. Among the 99 people who were asked, asking lifts the blind path by the benchmark's rule from 44 to 74, but by the goal only from 39 to 49.

**Reported without a mark**
- By the benchmark's rule the whole robot is better than each part: 235 against 205 and 199 (p = 2e-5 and 1e-6). That rule forgives a sleeve that slips off again, so it does not replace mark 2.
- **The best way in the test is the new path that sees the sleeve and asks: 227 against 133 for the old robot** (better 112, worse 18, p = 9e-18). It was in the plan as a comparison without a mark. It sees the sleeve without any error, which a camera will not.
- Practice was too rosy: 57 of 80 (71 %) there, 177 of 300 (59 %) here.

## Limits
- While a robot waits for the arm, it already moves to its place in front of the hand, and afterwards it has the full time to dress. So "asks" means a higher arm **and** up to 6 seconds more to get into place. 34 of the 99 waits ended by the time limit.
- The person holds the raised arm still until the end and always understands (a sinking arm: card #307). One sleeve (others: card #308).
- The arm's error is one constant shift per person, the height is read with one constant error.
- The contact limits (9 to 64 N by robot) come from an earlier script's runs and are not safety limits. The force is read once per control step.
- The four other ways are compared with the same people, so the comparisons are not independent.

**Review.** Codex (gpt-6.3-astra), once: "holds with caveats", two marks pass and one is missed. It recomputed all tables; its corrections are in this text.

**Files.** `results/whole_test.csv` (1,800 rows, no errors), practice `whole_dev.csv`, `whole_dev2.csv`, scoring `python -m tools.ask_pose.whole --summarize tools/ask_pose/results/whole_test.csv --marks "blind path, asks"`.

Signed: Claude (Anthropic), on Naveen's laptop
