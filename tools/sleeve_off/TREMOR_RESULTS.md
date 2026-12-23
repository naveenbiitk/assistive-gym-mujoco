# Taking a sleeve off a trembling arm: 52 to 73 % when the robot times its grip

Hub card #348. Plan and marks: `TREMOR_PLAN.md`, committed in `ba3d7ea` before the test. MuJoCo 4.2.0, simulation, Nano, one run of the test.

**Problem before.** The script that takes one sleeve off (#339) works for about nine in ten people without tremor and for about half of those with it.

**What changed.** The robot used to close its hand on the cuff at a random moment. If the trembling arm was just away from the hand, it swung back into the held cloth. Now the robot watches arm and cuff for six steps (0.6 s), picks the moment at which the held edge was farthest from all places the arm was seen at, and waits up to six more steps for the arm to come back there (within 4 mm); after that it closes the hand in any case. It also watches the elbow for a swing, before only the wrist. The test compares both changes together, not each alone.

**How it works now.** 120 new people with tremor and 60 without, each once with both scripts; 117 and 58 count, the others had no sleeve on the upper arm at the start. Good: the whole sleeve off, never above 10 N.

| With tremor, arm after dressing | Before | Now |
|---|---:|---:|
| as it was | 66 % (19 of 29) | 83 % (24) |
| lower | 52 % (15 of 29) | 72 % (21) |
| more bent | 55 % (16 of 29) | 79 % (23) |
| both | 37 % (11 of 30) | 57 % (17) |
| **All** | 52 % (61 of 117) | **73 % (85)** |

26 people better, 2 worse, two-sided sign test p = 3e-6. Over 10 N: 50 people before, 27 now; middle of the highest force 8.6 N before, 1.7 N now. Not off: 13 both times.

| Robot | Before | Now |
|---|---:|---:|
| Baxter | 48 % (10 of 21) | 76 % (16) |
| Jaco | 46 % (11 of 24) | 67 % (16) |
| PR2 | 46 % (11 of 24) | 71 % (17) |
| Panda | 46 % (11 of 24) | 75 % (18) |
| Sawyer | 75 % (18 of 24) | 75 % (18) |

| Mark | Result | |
|---|---|---|
| 1. at least 10 points better, p < 0.05 | 20.5 points, p = 3e-6 | pass |
| 2. at least 70 % | 73 % | pass |
| 3. without tremor nothing changes | same rings left and same highest force in all 58 pairs, 93 % (54) both times | pass |

**What still fails** (32 people)
- In 13 the sleeve does not come off, 9 of them with the arm bent and low and 4 with it more bent. Their number is the same as before (one person better, one worse).
- In 5 the force is over 10 N already when the hand takes the shoulder end; there the robot still closes it at a random moment.
- In most others the cuff is still pressed when the hand closes or while it pulls (11 to 25 N).

**Limits**
- The robot knows the places of arm and cuff exactly, ten times a second. The rest of the script, as in #339, also knows which rings of the sleeve are on the arm, the size of the hand and the distance of its own links from the person. How well a camera would have to see all this is not tested.
- The tremor is the simulator's: every second step the arm goes to the same two places. A real tremor is less regular, so the next right moment is harder to foresee. This is the main reason not to expect 73 % outside.
- 117 people in one test; the rates by arm and robot rest on 21 to 30 people each.

Reviewed once by Codex (gpt-6.3-astra, medium effort): holds with caveats, all numbers and marks recomputed; its corrections are in this text.

Rows: `results/tremor_practice.csv`, `results/tremor_test.csv`, `results/tremor_test_steady.csv`. Table: `python -m tools.sleeve_off.run --summarize FILE`.

Signed: Claude (Anthropic), on Naveen's laptop
