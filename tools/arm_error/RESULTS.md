# How wrong may the reported arm be before dressing fails?

Plan: [PLAN.md](PLAN.md), committed before the test (`732be6b`). Card #265. Simulation only, five robots.

**Before.** The dressing script and the learned policy were told the person's exact shoulder, elbow and wrist. Nobody had tried wrong ones.

**What changed.** The robot is told a wrong arm. The physics and the score still use the true one. Then one simple change: the robot aims at an arm 2 cm further out from the body and 2 cm further back than it was told (the margin).

**Now: mixed. One of four bars passes.** A 2 cm shift costs both controllers some people. The margin repairs the script and harms the policy.

## Test, 300 people, 2 cm constant shift

Seeds 189000-189029, five robots, elbow about 90 and 105 degrees, the same people in every row. "Within" is dressed within the robot's contact limit.

| Told | Script: dressed | Script: within | Policy: dressed | Policy: within |
|---|---:|---:|---:|---:|
| Exact arm | 277 | 254 | 229 | 191 |
| Shifted by 2 cm | 260 | 212 | 210 | 165 |
| Shifted by 2 cm, with the margin | 268 | **258** | **179** | 157 |

| Bar | Result |
|---|---|
| 1 the shift hurts the policy, dressed and within (p < 0.01 each) | **missed**: dressed 19 fewer, p = 0.05; within 26 fewer, p = 0.008 |
| 2 the script dresses at most 15 fewer | **missed**: 17 fewer |
| 3 the margin helps the script: more within (p < 0.01), half of the loss back | **pass**: 46 more, better for 61 people and worse for 15; the loss was 42 |
| 4 the margin helps the policy, same conditions | **missed**: 8 fewer within (p = 0.5), and 31 fewer dressed (p = 0.002) |

Counted by seed instead of by person, bar 3 still holds (21 seeds better, 3 worse, p = 0.0003). The policy's loss within the limit does not (p = 0.06).

- **The script mostly pays in contact force, not in dressing.** Over the limit: 34 of 300 with the exact arm, 63 with the shift, 21 with the margin.
- **Use the margin for the script only.**
- Seen after the test, so not proven: the shift cost the policy people only on the Jaco and the Panda (94 dressed of 120, then 73, then 50 with the margin). On the other three it was 135, 137 and 129 of 180. The Jaco and the Panda stand at a fixed place, so in training their arm points varied little (standard deviation 0.4 to 6 cm in the horizontal plane); for the other three it was 11 to 29 cm. Training with shifted arm points may therefore help. It was not tried.

## How large may the error be? (development people)

Size at which a third of the error-free successes is lost, usual and bent elbow together, 60 people per point. In brackets the 5 to 95 % range when the people are drawn again. **These are rough:** at 2 cm the policy lost 9 of 47 dressed and 12 of 44 within here, but only 19 of 229 and 26 of 191 in the test. The true sizes for the policy are probably larger.

| Error | Script: dressed | Script: within | Policy: dressed | Policy: within |
|---|---:|---:|---:|---:|
| Constant shift | over 6 cm | 4.1 cm (3.0 to over 6) | 4.1 cm (2.0 to 4.8) | 2.4 cm (1.6 to 3.3) |
| Shaking, new at every step | over 8 cm | 5.9 cm (3.5 to over 8) | 3.3 cm (2.8 to 4.2) | 2.6 cm (1.9 to 3.1) |
| Delay, elbow bends mid-pull (30 people) | over 1 s | over 1 s | over 1 s | over 1 s |

For each elbow alone (30 people per point):

| Error | Elbow | Script: dressed | Script: within | Policy: dressed | Policy: within |
|---|---|---:|---:|---:|---:|
| Shift | 90 | over 6 cm | 4.7 cm | 2.9 cm | 2.1 cm |
| Shift | 105 | over 6 cm | 3.3 cm | 4.4 cm | 2.7 cm |
| Shaking | 90 | over 8 cm | over 8 cm | 3.3 cm | 2.2 cm |
| Shaking | 105 | over 8 cm | 2.7 cm | 3.4 cm | 2.8 cm |

![Share of people dressed against the size of the error](results/success_vs_error.png)

- **Delay up to 1 s cost less than a third in every case.** On a still arm it does nothing, as it should. On the bending elbow the script went from 29 to 24 of 30 at 1 s.
- **Strong shaking stops the policy and hardly the script.** At 4 cm the policy dressed 24 of 60, the script 56.
- The shift was chosen for the test because it cost the most at 2 cm on development people. A filter cannot remove a shift that stays the same. No filter was tried for the shaking.

## What was made wrong and what was not

- Wrong: the shoulder, elbow and wrist the robot is told. For the policy this also changes the input "change since the last step".
- Exact: the gripper's own position, the contact force the policy reads, the person's hand size and the moment to stop, which the script knows.
- **The sleeve's own points stay exact.** The script uses them, the policy never sees them. This favours the script. Told them only once, at the start, it dressed 50 of 60 instead of 55.

## Limits

- All three points move together in a shift. Points that are wrong in different ways, or a missing wrist, were not tried.
- The size of 2 cm comes from papers about depth cameras without a robot or a sleeve in the way ([PLAN.md](PLAN.md)). In real dressing the arm is partly hidden.
- The margin was not tested with the exact arm. On development people it changed the script from 49 to 57 of 60 within the limit and the policy from 44 to 41. So part of its gain for the script may have nothing to do with the shift.
- Five robots of a seed share the start, sex and impairment. Body size and arm angles differ for all 300. The direction of the shift is the same for the two elbow bends of a seed and robot, so there are 150 directions (found by Codex in its review: holds with caveats).
- One policy from one training run. The bend goes to about 108 degrees; size from 0.92 to 1.08.

## Reproduce

```bash
python -m tools.arm_error.run --check                                                        # exact arm = the published numbers
python -m tools.arm_error.run --first 188010 --count 6 --levels dev --out dev.csv            # 36 minutes, 4 workers
python -m tools.arm_error.run --first 188010 --count 6 --levels fix --elbows usual,bent --out dev_fix.csv
python -m tools.arm_error.run --first 189000 --count 30 --levels test --elbows usual,bent --out test.csv    # 32 minutes
python -m tools.arm_error.report results/dev.csv        # tables; --figure out.png draws the figure
python -m tools.arm_error.report results/test.csv --bars
```

`results/pilot.csv` is a first look at three seeds, stopped because a seed's five robots shared one body and failed together. No number above uses it, except that delay did nothing on still arms.

Signed: subagent of Claude (Anthropic), on Naveen's laptop
