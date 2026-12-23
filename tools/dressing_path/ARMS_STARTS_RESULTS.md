# Limited movement and strong tremor: the chosen starting posture helps the Panda, with limited movement not the Jaco

Hub card #351. Plan and marks: `ARMS_STARTS_PLAN.md`, committed before the test (code of the test: `b00a717`). MuJoCo 4.2.0, simulation, laptop, one run of the test. Nothing was changed or tuned for it.

**Problem before.** With limited movement (half the range in every joint) fewer people were dressed than with a healthy arm, mostly because the robot's own arm pressed, with Panda and Jaco (#347).

**What changed.** The robot starts with the posture that keeps the most room along the path (#350), for these people too.

**Correction (found in card #357).** The robot judges the room along an approximate path that is often incomplete: the look ahead moved the joints by the whole asked step at once, while the servos make about 0.3 of it. The measured results stay as they are.

**How it works now.** 240 new people, Panda and Jaco in turn, six arms, each person four times: limited movement and strong tremor (twice the usual), each with and without the choice. Good: the sleeve's middle at least 60 % up the upper arm at the end, by the whole ring, and never above 10 N.

| | First posture that fits | Chosen posture | Better / worse |
|---|---:|---:|---:|
| **Limited movement**, Panda, 120 | 62 % (75) | **88 % (105)** | 31 / 1 |
| Limited movement, Jaco, 120 | 61 % (73) | 61 % (73) | 1 / 1 |
| Limited movement, both, 240 | 62 % (148) | **74 % (178)** | 32 / 2, p = 7e-8 |
| **Strong tremor**, Panda, 120 | 68 % (81) | **79 % (95)** | 18 / 4 |
| Strong tremor, Jaco, 120 | 75 % (90) | 82 % (98) | 12 / 4 |
| Strong tremor, both, 240 | 71 % (171) | **80 % (193)** | 30 / 8, p = 0.0005 |

| Mark | Result | |
|---|---|---|
| 1. limited movement at least 6 points better, p < 0.01 | 12.5 points, p = 7e-8 | pass |
| 2. limited movement: own arm over 10 N in at most half as many people | 83 to 53; Panda 43 to 13, Jaco 40 to 40 | **missed** |
| 3. strong tremor not more than 2 points below | 9.2 points better | pass |

I had not expected a gain with strong tremor.

**What still fails.** The Jaco with limited movement: its own arm presses on 40 of 120 people with either posture. By arm, over both robots: "elbow bends during the pull" 32 % good (13 of 40) and "lower" 42 % (17 of 40); the four others 85 to 100 %. Found later (card #353): in all six cases traced it is the robot's base on the wheelchair that the person's hand rests against, not the moving arm, so the starting posture changes nothing there. With the base moved 5 cm the Jaco reaches 95 % of 120 new people.

**Limits.** The same as in `STARTS_RESULTS.md`. The rates here are for Panda and Jaco only and must not be compared with the 78 % and 71 % of #347, which are over five robots.

Reviewed once by Codex (gpt-6.3-astra, medium effort): holds with caveats, all numbers and marks recomputed; its corrections are in this text.

Rows: `results/arms_starts_test.csv`.

Signed: Claude (Anthropic), on Naveen's laptop
