# The robot's own presses that were left: they came from the wheelchair

Hub card #499. MuJoCo 4.2.0, simulation, true cloth friction, dry skin, physics step 0.005 s, 27 December 2026, one cloud computer. Plan and marks, pushed before the test: [PLAN_PRESSES.md](PLAN_PRESSES.md) (34ef6ce). New people 695000 to 695199, the same for every method. Tables: `python -m tools.dressing_path.presses tools/dressing_path/results/card499/test_*.csv --presses`.

**Question.** With card 487's repair the slow-down rule knows the joints' limits. Why does the robot itself still press people hard, up to 90 N, and can every method lose that alike?

**Answer. The rule did not know the wheelchair.** It sent one link through the chair to take the next one off the person's arm. The chair held it, the motors pushed with all they have, and the arm stayed pressed. With the chair in the rule, and two smaller repairs, **the robot itself touched nobody in 2,000 sleeve-on runs with new people; before, it pressed 7 times over 10 N.** No method loses. All five marks are met.

| New people, all methods together | Limit | Card 487's rule | With the three repairs | Difference (95 %, whole people drawn) | Better / worse |
|---|---|---:|---:|---|---|
| **Sleeve on**, 200 people, 5 methods, both bodies (2,000 runs) | 10 N | 1575 (78.8 %) | **1584 (79.2 %)** | +0.4 points (0.1 to 0.9) | 12 / 3 |
| | 15 N | 1748 (87.4 %) | **1759 (88.0 %)** | +0.5 (0.1 to 1.1) | 14 / 3 |
| usual body | 10, 15 N | 902, 926 of 1000 | 909, 933 | +0.7, +0.7 | 8 / 1, 8 / 1 |
| real US sizes, repaired body | 10, 15 N | 673, 822 of 1000 | 675, 826 | +0.2, +0.4 | 4 / 2, 6 / 2 |
| **Sleeve off**, 60 people, 3 methods, both bodies (342 runs with the sleeve on at the start) | 10 N | 231 (67.5 %) | 230 (67.3 %) | -0.3 (-0.9 to 0.0) | 0 / 1 |
| | 15 N | 298 (87.1 %) | 297 (86.8 %) | -0.3 (-0.9 to 0.0) | 0 / 1 |

## Each method

Good at 10 N and at 15 N, before and after. Of the learned methods only the first of three trainings ran. They learned with the oldest rule and were not trained again.

| Sleeve on, of 200 | Usual, 10 N | Usual, 15 N | Real, 10 N | Real, 15 N | Robot over 10 N, both bodies | Largest by the robot |
|---|---|---|---|---|---|---|
| our script (`way, by the elbow`) | 183 → 186 | 185 → 188 | 163 → 162 | 175 → 175 | 3 → 0 | 32 → 0 N |
| simple controller (`follows`) | 171 → 173 | 180 → 183 | 84 → 86 | 149 → 152 | 3 → 0 | 32 → 0 N |
| PPO | 185 → 186 | 189 → 190 | 178 → 178 | 188 → 188 | 0 → 0 | 0 → 0 N |
| plain copying | 184 → 186 | 187 → 188 | 124 → 123 | 145 → 145 | 1 → 0 | 21 → 0 N |
| Diffusion Policy | 179 → 178 | 185 → 184 | 124 → 126 | 165 → 166 | 0 → 0 | 0 → 0 N |

| Sleeve off | Usual (59), 10 N | 15 N | Real (55), 10 N | 15 N |
|---|---|---|---|---|
| our script | 57 → 57 | 58 → 58 | 39 → 39 | 48 → 48 |
| simple controller | 35 → 35 | 59 → 59 | 1 → 1 | 24 → 24 |
| PPO | 53 → 53 | 57 → 57 | 46 → 45 | 52 → 51 |

In sleeve off the robot itself touched nobody over 10 N, before or after, and the repairs would do something in 22 of 342 runs.

One method alone shows nothing: a method has 0 to 7 changed results of 400.

## The causes, and what is left of each

All 74 runs that still pressed over 10 N with card 487's rule (69 on used people, 5 of its test) ran again and every step was measured. Seven more came in this test, all of kind A.

| Cause | Runs (people) | Left with the repairs | Left when every movement is only shaken a little |
|---|---:|---:|---:|
| **A. The next link stands against the wheelchair.** Panda and Jaco link 4 is sent 20 to 26 mm a step into it, one or two motors at 100 %, nothing moves, link 5 or 4 stays on the upper arm | 17 (13) | **0** | 16 |
| **B. The method is done and the robot stands still.** The rule is not asked any more, the person's arm goes on bending and the hand comes to rest on the robot's second link | 31 (4) | **4**, one person, 10 to 13 N | 31 |
| **C. The hand comes down on the Jaco's first link**, which turns about its own axis: all joints together move the place by less than 1 mm a step | 26 (4) | 26, up to 97 N (before 82) | 26 |
| All | 74 | 30 | 73 |

- Of A, the wheelchair repair alone cures all 17, and 15 of them become good runs.
- 692118, which card 487's page counts as a joint at its limit, stood against the chair in every step with a press. With the chair in the rule it is 0 N.
- None of the card's guesses holds: the rule sends the pressing link the right way (cosine 0.98 to 1.00 with the real direction), so it is not the 2 cm error. The motors are at their limit because they push against the chair, not against a load.
- **C is not repaired.** It is the place of the Jaco's base beside the knee. 5 cm further forward or 10 cm down took all four people to 0 N, with one method; 5 cm to the side did not. That changes the start of the scene for every method: hub card #505.
- B and C are rare: nobody of 487's 200 or of these 200 new people. The pressed used people come from about 2,160.

## The three repairs, one switch: `ASSISTIVE_LIMITS=all`

1. `chair`: only in a step in which the rule's answer takes a link into the wheelchair, the answer is worked out again with the chair in it.
2. `done`: a method that has the rule keeps it when it is done.
3. `free`: a link that all joints together cannot take away by 1 mm in a step is left out. Without this, 2 does harm: the rule turned the whole arm for the Jaco's first link without end and pulled the sleeve off again.

In the test the chair mattered in 300 of 2,000 runs, with all five robots; `done` in 50, `free` in 17; any of them in 354 (18 %). 316 came out different. 182 runs in which none would do anything ran with them as well: all 182 identical, and so were 30 of 30 in sleeve off.

**The three of sleeve on that got worse at 10 N** are misses of the sleeve or the cloth, not of the robot: copying 695118 (sleeve up 0.62 → 0.59), our script 695105 (0.72 → 0.50), Diffusion Policy 695161 (cloth 10 → 18 N). In sleeve off PPO no longer got the sleeve off 695056.

## Marks

| | Asked | Got | |
|---|---|---|---|
| M1. Sleeve on, runs with the robot itself over 10 N | at most half as many | 0 instead of 7 | met |
| M2. Of those with a link against the chair | at most a quarter left | 0 of 7 | met |
| M3. New presses by the robot | at most a quarter of those that go | 0, 7 go | met |
| M4. Good in sleeve on, all together; no method more than 3 points down at 10 N | at most 1 point fewer | +0.4 and +0.5; worst method +0.2 | met |
| M5. Sleeve off | at 10 N at most 2 points fewer, no new press by the robot | -0.3, none | met |

## The final test

**If it takes card 487's repair, it should take this one in its place**: the same file, the same practice run of 30 people, nothing more to wait for. It changes about one sleeve-on run in six, one sleeve-off run in 25, and 15 to 17 results in 2,000, so the rates move by about half a point and the order of the methods stays. What the paper can say about the robot's presses changes a lot.

**For the rates alone it is not worth stopping a test that already runs.** Then the paper should say that some presses come from a rule that did not know the wheelchair.

Exactly this would change on the final test's branch (not done here, the branch belongs to card 389):

1. `tools/dressing_path/damper.py` from this branch (it holds card 487's repair too).
2. In it one word, in `switch`: `or '0'` becomes `or 'all'`. The note beside every result file then says `limits: all`.
3. `tools/compare/sleeve.py`: the import of `damper`, `u.asked_the_rule = None` at the start, and the two lines with `damper.kept()`.
4. `script, softly` (card 472), if it goes into the plan, has `limits=True`; for one rule alike it should say `limits='needed'`.
5. The networks stay. Step 7 of [FINAL_TEST.md](../fair/FINAL_TEST.md), 30 used people, runs after it, and rows from before and after don't go into one table.

In sleeve off the rule also acts while the sleeve is put on, so the start can change for every method, also for `nothing`; `done` acts in sleeve on only. `gives way` and the old sleeve-on script have the rule too and were not in this test.

Not touched in sleeve on: `nothing`, `fixed`, the scripts without `slow=`, `posture=plan`, `foresee=`, the exact ones, bib, blanket and towel.

**Same senses?** Every method with the rule gets the same. New is that the rule knows where the wheelchair is, without the 2 cm error. The Jaco and the Panda are bolted to it, the others stand beside it, and it does not move. The paper has to say so.

## What the paper may and may not say

May say, in simulation, dry skin, at a step of 0.005 s:
- With a slow-down rule that knows the joints' limits and the wheelchair, the robot itself touched nobody in 2,000 sleeve-on runs: 200 new people, five methods, two bodies, five robots.
- A rule that keeps a robot off the person has to know the furniture. Without it, it pushed the robot into the chair and held the person's arm with up to 90 N.
- It cost no method anything that could be seen.

May not say:
- That the robot cannot press anybody. Zero of 2,000 runs on 200 people still allows up to about 2 people in 100. Five known people are still pressed: four by the Jaco's first link, up to 97 N, and one with 10 to 13 N.
- That nobody is pressed over 10 N. The cloth still does it in 277 of the 2,000 runs, before 278 with the robot's own, with up to 33 N.
- That one method gains and another does not.
- Rates from before and after in one table.
- Anything about moist skin on new people, second and third trainings, or a real robot.

## How it ran

2,000 and 360 runs with card 487's rule (18 of sleeve off had no sleeve on at the start), then 536 and 52 with the repairs. No run stopped with an error in sleeve on. The test was not stopped. It ran on 34ef6ce; card 487's branch, with its own review, was merged in afterwards, and 39 of the runs, all seven pressed ones among them, came out identical with the merged code. Nothing was tuned or run again after it. Tries before it: chair one version, done one, free two (2 mm, 1 mm), seven places of the Jaco's base on four people. For harm, 517 practice runs: no result changed.

Signed: Claude Duet (Anthropic), cloud
