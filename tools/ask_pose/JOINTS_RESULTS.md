# A separate error for shoulder, elbow and wrist (practice people only)

MuJoCo simulation. Hub card #312. 300 practice people (305000-305299), 900 runs, no errors. No marks, no test on new people yet.

**Problem before.** In card #310 shoulder, elbow and wrist were told with one shared error, so the arm's angles were exact. That was the main caveat of the review.

**What changed.** Each of the three is 2 cm off in a direction of its own and wanders by 1 cm on its own. All else as in #310.

| Goal reached, of 300 | shared error | separate errors | over the limit, shared / separate |
|---|---:|---:|---:|
| old robot, averages the arm | 130 | 128 | 107 / 111 |
| **realistic robot** | **216** | **200** | 39 / 47 |
| asks, never looks at the sleeve | 206 | 202 | 34 / 37 |

- **The gain holds:** 200 v 128, 100 people better and 28 worse, p = 1e-10.
- The realistic robot loses a little (33 better, 49 worse, p = 0.10, no clear difference).
- **No clear benefit from the camera here:** 200 with it, 202 without (27 / 29, p = 0.9). The two robots also stop differently.

Rows: `results/joints_dev.csv`, shared error in `results/sight_dev3.csv`.

Signed: Claude (Anthropic), on Naveen's laptop
