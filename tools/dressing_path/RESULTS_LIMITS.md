# The slow-down rule knows the joints' limits

Hub card #487. MuJoCo 4.2.0, simulation, true cloth friction, dry skin, physics step 0.005 s, 26 and 27 December 2026, one cloud computer. Plan and marks, pushed before the test: [PLAN_LIMITS.md](PLAN_LIMITS.md) (e986fee4). New people 692000 to 692199, the same for every method. Tables: `python -m tools.dressing_path.limits tools/dressing_path/results/card487/test_*.csv --presses`.

**Question.** The slow-down rule of card 428 is under nearly every sleeve method of the final test. It counts on joints that stand at their limit and cannot move; that once pressed a person with 84 N (card 472). Does the repair belong under every method before the final test, and what does it change?

**Answer. Yes, under every method that has the rule. All five marks are met.** In sleeve on, the robot itself pressed over 10 N in 5 instead of 11 of 2,000 runs, no new one came, and the rates went up by about 1 point. No method gains enough to change their order. Not every press by the robot is gone: those that are left have another cause.

| New people, all methods together | Limit | Rule as it was | With the repair | Difference (95 %, whole people drawn) | Better / worse |
|---|---|---:|---:|---|---|
| **Sleeve on**, 200 people, 5 methods, both bodies (2,000 runs) | 10 N | 1552 (77.6 %) | **1571 (78.6 %)** | +0.9 points (0.3 to 1.7) | 25 / 6 |
| | 15 N | 1709 (85.5 %) | **1732 (86.6 %)** | +1.1 (0.5 to 1.8) | 25 / 2 |
| usual body | 10, 15 N | 897, 923 of 1000 | 908, 931 | +1.1, +0.8 | 13 / 2, 9 / 1 |
| real US sizes, repaired body | 10, 15 N | 655, 786 of 1000 | 663, 801 | +0.8, +1.5 | 12 / 4, 16 / 1 |
| **Sleeve off**, 60 people, 3 methods, both bodies (348 runs with the sleeve on at the start) | 10 N | 240 (69.0 %) | 242 (69.5 %) | +0.6 (-0.6 to 1.8) | 3 / 1 |
| | 15 N | 311 (89.4 %) | 313 (89.9 %) | +0.6 (0.0 to 1.4) | 2 / 0 |

## Each method

Good at 10 N and at 15 N, before and after. Of the learned methods only the first of three trainings ran. They learned with the old rule and were not trained again.

| Sleeve on, of 200 | Usual, 10 N | Usual, 15 N | Real, 10 N | Real, 15 N | Robot over 10 N, both bodies | Largest by the robot |
|---|---|---|---|---|---|---|
| our script (`way, by the elbow`) | 187 → 188 | 187 → 188 | 159 → 162 | 168 → 170 | 0 → 0 | 0 → 0 N |
| simple controller (`follows`) | 164 → 168 | 178 → 180 | 79 → 80 | 145 → 148 | 7 → 5 | 66 → 66 N |
| PPO | 184 → 187 | 188 → 190 | 176 → 175 | 186 → 187 | 0 → 0 | 0 → 0 N |
| plain copying | 181 → 182 | 182 → 183 | 123 → 125 | 140 → 142 | 0 → 0 | 0 → 0 N |
| Diffusion Policy | 181 → 183 | 188 → 190 | 118 → 121 | 147 → 154 | 4 → 0 | 64 → 0 N |

| Sleeve off | Usual (59), 10 N | 15 N | Real (57), 10 N | 15 N |
|---|---|---|---|---|
| our script | 55 → 55 | 58 → 58 | 48 → 48 | 53 → 53 |
| simple controller | 38 → 38 | 58 → 58 | 1 → 1 | 29 → 29 |
| PPO | 54 → 53 | 59 → 59 | 44 → 47 | 54 → 56 |

One method alone shows nothing: the changes are 0 to 7 runs of 200.

## The largest forces, and who made them

| Sleeve on, 1,995 runs that started | Rule as it was | With the repair |
|---|---|---|
| Largest by the robot itself | 66, 64, 64, 38 N | 66, 33, 32, 19 N |
| Largest, all presses added up | 98, 92, 67, 55 N | 67, 64, 34, 34 N |
| Runs over 15, 30, 50 N, all added up | 68, 11, 5 | 60, 6, 2 |
| Runs in which the cloth alone pressed over 15 N | 62 | 55 |

- **Robot, joint at its limit: 6 runs before, 1 after** (Baxter 692020 and 692175, PR2 692097; Panda 692118 stays, 18 and 19 N).
- **Robot, another cause: 5 before, 4 after.** All four are the simple controller: a Panda's link 5 (692088 19 N, 692178 66 N) and a Jaco's link 4 (692051, 692071, 33 and 32 N) on the upper arm. The largest press by the robot is one of them, so it stays at 66 N. So of the 5 that are left, 4 have another cause and one is still a joint at its limit.
- **The cloth can press harder with the repair in a single run.** Diffusion Policy, 692145, Baxter, real sizes: 38 N before, 64 N now, a miss both times. Seven runs of sleeve on got worse at one of the two limits, all by the cloth: five by at most 4 N, PPO with 692183 from 5 to 14 N, Diffusion Policy with 692175 from 7 to 18 N.
- In sleeve off the robot itself pressed nobody, with either rule. The cloth's largest press went from 52 to 24 N (692021).

## On the people it was made for

142 recorded runs again, used people, every method with the rule, dry and moist skin. 129 pressed over 10 N by the robot again; the other 13 are from before the robot's base was moved in sleeve off (card 441).

| Why the robot pressed | Runs | Left with the repair | Left with card 472's version | Left when every movement is only shaken a little |
|---|---:|---:|---:|---:|
| The rule counts on a joint that cannot go so far, in at least half of the steps with a press | 63 | **6** | 5 | 63 |
| Another cause | 66 | 63 | 63 | 66 |

So the presses don't vanish because something changed; they vanish because of the repair. The largest, 166 N on the neck and chest (599028, copying), is 0 N now. All 43 with the Baxter are gone.

**What the repair does.** `needed`: only in a step in which the old rule's answer asks a joint past its limit, the answer is worked out again with the limits. Every other step stays bit by bit the same. In the test the old rule asked for that in 481 of 2,343 runs (21 %), and 441 came out different. 165 runs in which it never did ran with the repair as well: all 165 identical.

**What is left.** Traced on seven people: the rule tells the Panda's link 5 or the Jaco's link 4 to leave the arm by 5 to 11 mm in a step, and it does not go; why is not known (the plan's remark about servos under load is a guess). Our own script is not free of it either: with the repair `way, by the elbow` still pressed a used person with 82 N (606231, Jaco, real sizes, moist skin), PPO the same one with 79 N. The Jaco's first link turns about its own axis, so no joint can take it away when a bending arm's hand comes down on it. And 599096 is pressed with 17 N after the method is done, when the rule is not asked any more.

## Marks

| | Asked | Got | |
|---|---|---|---|
| M1. Sleeve on, runs with the robot itself over 10 N | at most half as many | 5 instead of 11 | met, just |
| M2. Of those from a joint at its limit | at most a quarter left | 1 of 6 | met |
| M3. New presses by the robot | at most a quarter of those that go | 0, 6 go | met |
| M4. Good in sleeve on, all together; no method more than 3 points down at 10 N | at most 1 point fewer | +0.9 and +1.1; worst method +0.5 | met |
| M5. Sleeve off | at 10 N at most 2 points fewer, no new press by the robot | +0.6, none | met |

## What the final test should take

**The repair, for every method alike, on both bodies.** It changes about every fifth sleeve run, by little. Exactly this would change on the final test's branch (not done here, the branch belongs to card 389):

1. `tools/dressing_path/damper.py` from this branch.
2. In its function `switch` one word: `os.environ.get('ASSISTIVE_LIMITS') or '0'` becomes `os.environ.get('ASSISTIVE_LIMITS') or 'needed'`. With `tools/compare/run.py` and `plan.py` from this branch the note beside every result file (OUT.csv.txt) says which rule made the rows, and rows of two rules are not put into one file. All methods of the plan with `slow=0.03`, and `way, by the elbow`, ask this one function; `tests/mujoco/test_limits_everywhere.py` checks that nobody has another.
3. `script, softly` (card 472), if it goes into the plan, has `limits=True`, the version that acts in every step. For one rule alike it should say `limits='needed'`.
4. The networks stay as they are. Step 7 of [FINAL_TEST.md](../fair/FINAL_TEST.md), 30 used people, runs with the new rule, and the marks are written from that.

`gives way|slow=0.03` and the old sleeve-on script (`script|on=0|sway=0|slow=0.03`) get the rule in the final test too. They were not in this test, so what it does to them on new people is not known.

Not touched by it in the run itself: `nothing`, `fixed`, the scripts without `slow=`, `posture=plan`, `foresee=`, the exact ones, and bib, blanket and towel. **But in sleeve off on real sizes the new sleeve-on script puts the sleeve on first (`start: way`), with this rule. So there every method's start can change, also that of `nothing`.** It changes for all alike. Here nobody of the 60 had the sleeve on with one rule and not with the other.

## What the paper may and may not say

May say, in simulation, dry skin, at a step of 0.005 s:
- A rule that slows a robot near a person has to know its joints' limits. Without them the robot pressed people with up to 166 N; with them 57 of 63 such presses were gone.
- On 200 new people, five methods and two bodies, the repair took presses over 10 N by the robot from 11 to 5 of 2,000 runs, cost no method anything that could be seen, and every method got the same one.

May not say:
- That the robot doesn't press any more: 5 of 2,000 runs still had it over 10 N, one with 66 N.
- That one method gains from the repair and another does not: a method has 0 to 7 changed results of 200.
- That 11 against 5 proves the size of the effect: that is 6 fewer, on 3 people. The proof is the used people and their control.
- Rates from before and after the repair in one table.
- Anything about `gives way`, the old sleeve-on script, moist skin on new people, second and third trainings, or a real robot.

## How it ran

2,000 and 360 runs with the old rule (12 of sleeve off had no sleeve on at the start), then 651 with the repair. One person (692057, usual body) has no starting posture: a miss for all five methods with both rules. The test was stopped once by a time limit of two hours and went on where it stopped. Two runs were made twice by mistake, with identical rows; one of each is kept. Tries: two versions of the repair, nothing tuned. A longer practice on 40 more used people was planned and dropped before it began, so there was no practice for harm before the marks were set.

**Next.** The presses that are left: hub card #499.

Signed: Claude Duet (Anthropic), cloud
