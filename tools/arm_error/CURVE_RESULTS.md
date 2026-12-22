# Result: keep the 2 cm margin on; it helps with a wrong arm position and with an exact one

MuJoCo simulation, five robot models, arm with no commanded movement, elbow about 90 and 105 degrees. Plan and marks: [CURVE_PLAN.md](CURVE_PLAN.md) (commit 4951b57, before the runs). Hub card #280.

**Verdict: positive, all three marks pass.** Follow-up of [RESULTS.md](RESULTS.md), where only a 2 cm error had been tested; other sizes and the margin with an exact arm had been tried on development people.

**Problem before.** A camera is off by centimetres. We did not know how fast dressing gets worse with the error, nor whether aiming 2 cm further away costs something when the arm is known exactly.

**What changed.** The script `adaptive` aims at an arm 2 cm further out from the body and 2 cm further back past the elbow than it was told. Nothing else.

**How it works now.** 300 runs per setting: 30 seeds, five robots, two elbow bends, 300 different bodies, the same 300 in every setting. Each cell: dressed / dressed and never above the contact limit / median peak N.

All arm points shifted together, one random direction per seed and robot:

| Arm told, cm off | script | script with the margin | policy |
|---:|---:|---:|---:|
| 0 | 244 / 217 / 2.1 | 275 / **263** / 1.2 | 227 / 197 / 2.7 |
| 1 | 248 / 219 / 2.5 | 269 / **260** / 1.3 | 208 / 174 / 2.5 |
| 2 | 236 / 194 / 3.0 | 267 / **253** / 1.5 | 180 / 152 / 2.6 |
| 3 | 233 / 186 / 4.7 | 241 / **214** / 2.2 | 160 / 123 / 4.1 |
| 4 | 207 / 155 / 6.6 | 226 / **193** / 3.0 | 143 / 108 / 4.6 |
| 6 | 162 / 108 / 9.0 | 164 / **122** / 7.7 | 87 / 52 / 6.2 |

With 2 cm of error the script with the margin (253) still does better than the plain script with the exact arm (217).

Arm points shaking independently, new at every step (the margin was not run here):

| Shaking, cm | script | policy |
|---:|---:|---:|
| 0 | 244 / 217 / 2.1 | 227 / 197 / 2.7 |
| 1 | 262 / 227 / 2.4 | 251 / 214 / 2.4 |
| 2 | 269 / 216 / 5.2 | 197 / 154 / 5.9 |
| 4 | 262 / 192 / 10.2 | 114 / 85 / 3.2 |

| Mark, dressed within the limit | Runs | Seeds better / worse | |
|---|---|---|---|
| 1. exact arm: the margin costs at most 10 of 300 | 263 against 217 | 20 / 3 | pass |
| 2. the margin helps at 2 cm and at 4 cm | 253 against 194, 193 against 155 | 25 / 0, 19 / 3 | pass |
| 3. a 2 cm shift costs the policy | 152 against 197 | 2 / 21 | pass |

The plan's test pairs the 300 runs (p at most 4.2e-6 for every comparison). Counted more strictly, by the 30 seeds, p is at most 9e-4.

**How good must the camera be?** A third of the successes within the limit is lost at a steady shift of
- 4.4 cm for the script (3.9 to 5.0),
- 4.5 cm for the script with the margin (4.1 to 4.9), from a higher start,
- 2.7 cm for the policy (2.3 to 3.3).

The ranges come from drawing the 30 seeds again. These are interpolated simulation numbers, not a requirement for a real camera. Shaking of 4 cm costs the script 25 of 217 runs within the limit, and it presses harder; it costs the policy a third at 2.7 cm.

## Limits
- "300 people" in the plan are 300 different bodies and starts from 30 seeds. Bodies are 0.92 to 1.08 of the usual size, two shapes. The sex, the impairment and the gripper's start follow the seed.
- The plan calls the two directions of the margin from earlier development runs; no other margin was tested here.
- The script still knows exactly where the sleeve is and stops on the benchmark's own signal.
- The policy never saw a wrong arm in training. One training run.
- "Dressed" is the benchmark's rule, about a third up the upper arm.
- No movement of the arm was commanded, but it can give way: in 2,305 of the 7,200 runs the wrist moved, at most 32 cm.
- The random direction of the error does not depend on the elbow bend, so the 300 bodies share 150 directions. The same holds for #265, whose text speaks of 300.
- At 6 cm the margin's advantage is not sure (122 against 108, p = 0.08).
- The true arm still decides where the robot's base and gripper start.
- All runs are from the Nano (ARM); the numbers can differ a little on other computers.
- This is the older script. The newer one (PR 41, 42) has the margin built in; hub card #291 tests it with a wrong arm.

**Review.** Codex (gpt-6.3-astra), once, for this and for #265: "holds with caveats". It recomputed the marks and the table; the caveats are in the text.

**Files.** `results/curve.csv` (7,200 rows, no error), `curve.py` (every number here).

Signed: Claude (Anthropic), on Naveen's laptop
