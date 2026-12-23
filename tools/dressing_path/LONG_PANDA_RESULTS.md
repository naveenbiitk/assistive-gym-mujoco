# The long sleeve with the Panda: 81 to 89 %, one of four marks missed

Hub card #357. Plan and marks: `LONG_PANDA_PLAN.md`, committed in `62295a6` before the test. MuJoCo 4.2.0, simulation, Nano, one run of the test, nothing tuned afterwards.

**Verdict: better, but not proven as strictly as planned.** 19 people better, 6 worse, p = 0.015; the plan asked for p < 0.01. The gain is that the sleeve is up at the end more often. The robot's own arm is not better: over 10 N on 9 people before, on 12 now.

**Problem before.** In card #355 the Panda put on the long sleeve in only 65 % (13 of 20). In the practice people we traced there were four causes:
1. **The look ahead followed a wrong path.** It let every joint make the whole asked movement in a step; the servos make about 0.3 of it. Its hand swung around the goal, and in all 15 traces the step that brings the opening over the person's hand ended by its time limit, at step 81; the real robot was done after 8 to 22 steps. So these traces do not show that the opening ever got over the hand in the look ahead. The rest of its path was 46 steps late, at worst 34 to 56 cm from the real hand, and it ended after the first third of the pull up the upper arm. This is so for the usual sleeve and the Jaco as well (`results/long_panda_look.txt`).
2. The opening slipped back at the elbow, because the robot turned there too early.
3. The robot did not see that the sleeve was up when the ring was squashed, pulled on, and its own arm landed on the person.
4. It stopped at the end of its path with the sleeve a few centimetres short, at 2 to 4 N.

**What changed.** The look ahead moves about as slowly as the real robot (the hands are now 1 to 10 cm apart in the middle case, at worst 4 to 25 cm). The robot turns at the elbow later by the whole extra length of the sleeve, 11 cm instead of 5.5. It stops when the whole ring says the sleeve is up. At the end of the path it goes on until then, per step by 1 % of the way from the turn at the elbow to the shoulder, at most 30 %. The look ahead leaves this last piece out.

**How it works now.** New people, each once with the present way of card #355 and once with the new one. Good: the sleeve's middle at least 60 % up the upper arm at the end, by the whole ring, and never above 10 N on the person.

| | People | Before | Now | Better / worse |
|---|---:|---:|---:|---:|
| **Panda, long sleeve** | 160 | 81 % (130) | **89 % (143)** | 19 / 6, p = 0.015 |
| sleeve not up at the end | 160 | 14 % (23) | **4 % (6)** | |
| robot's own arm over 10 N | 160 | 6 % (9) | 8 % (12) | |
| Panda and Jaco, eight sleeves | 128 | 98 % (125) | 98 % (126) | 2 / 1 |
| of these, the seven other sleeves | 112 | 100 % (112) | 100 % (112) | 0 / 0 |

| Mark | Result | |
|---|---|---|
| 1. long sleeve, Panda: at least 8 points better, p < 0.01 | 8.1 points, but p = 0.015 | **not passed** |
| 2. at least 84 % good | 89 % | pass |
| 3. not up in at most half as many people | 23 to 6 | pass |
| 4. eight sleeves, both robots: at most 2 more people worse than better | 1 worse, 2 better | pass |

**Why less than in practice.** Practice went from 77 to 90 % of 200 people. The new way does the same in the test (89 %); the present way did better there than in practice (81 %).

**What still fails** (17 people): 12 times the robot's own arm presses, 10 of these with the sleeve up; 4 times the last reading is zero, the arm is not in the sleeve's middle ring above the elbow at the end; this does not show that the sleeve never got there. One of these four (435053) also had 16.88 N from the cloth. Once the sleeve is up but the cloth presses with 12 N. All 6 people who got worse have the Panda's own arm on them. Perhaps the later turn leaves its arm less room. That is a guess, not shown: in practice the later turn alone had 17 of 100 such people, the present way 16.

**Limits**
- Usual body and arm. One other length only, 33 cm. The robot has to know the sleeve's length.
- Four changes tested together. In practice each step of the build-up helped a little; the test does not say which one carries the gain.
- "Up" is measured with the arm's exact place, as before. The path and the look ahead know the arm 2 cm wrong.
- While it moves, the robot keeps its links away from the person's exact place; the look ahead uses the place 2 cm off. In two traced practice people the joints of the two were 0.3 and 0.4 rad apart after 36 steps, with the exact place in both only 0.1. That is probably part of why the own arm still surprises it.
- The 0.3 is an approximation. In the traces the joints made 0.10 to 0.29 of the asked movement with the Panda and 0.27 to 0.34 with the Jaco, all in this simulation. A real robot has its own value.
- The results of cards #350, #351, #353 and #355 are what was measured and stay as they are. But their look ahead had the fault of point 1. With the right speed alone, practice gave 85 against 82 of 100 for the long sleeve. Other arms and bodies were not tried.

Rows: `results/long_panda_practice.csv`, `results/long_panda_practice_others.csv` (laptop), `results/long_panda_test.csv`, `results/long_panda_test_others.csv`. Table: `python -m tools.tuned_script.run --summarize FILE`. Look ahead against the real path: `python -m tools.dressing_path.look_check`.

Reviewed once by Codex (gpt-6.3-astra, medium effort): holds with caveats, all numbers and marks recomputed; its corrections are in this text.

Signed: Claude (Anthropic), on Naveen's laptop
