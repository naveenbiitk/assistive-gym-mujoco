# The foot of the robot out of the way of an arm that bends

Hub card #505. MuJoCo 4.2.0, simulation, true cloth friction, dry skin, physics step 0.005 s, 27 December 2026, one cloud computer. Plan and marks, pushed before the test: [PLAN_BASE.md](PLAN_BASE.md) (8320448). New people 740000 to 744999, the same for every method. Tables: `python -m tools.dressing_path.base_table tools/dressing_path/results/card505/test_scan_*.jsonl -- tools/dressing_path/results/card505/test_usual.csv tools/dressing_path/results/card505/test_real.csv`.

**Question.** When a robot on the wheelchair puts a sleeve on, some people's hand comes down on its first link, which no joint can take away. Does another place of the base end that, and what does it cost?

**Answer. Yes, if the base moves only for the people who need it.** Before the start the robot looks where the arm would be if the person bent it 15 degrees further, and moves its base by 4 to 14 cm where less than 3 cm would be left. That is 1 person in 40 of those with a robot on the wheelchair, 1 in 100 of all. **In their 510 runs the robot itself pressed over 10 N 61 times before, up to 83 N, and never after.** No method pays for it: all five gain. All six marks are met.

**These are not rates of the task.** The test looked for the people whose base moves. Over all people the rates rise by about 0.2 points, at most 0.3.

| The moved people, 51 on each body, 5 methods | Limit | Today's place | With the check | Difference (95 %, whole people drawn) | Better / worse |
|---|---|---:|---:|---|---|
| **Both bodies, 510 runs** | 10 N | 241 (47 %) | **328 (64 %)** | +17.1 points (9.5 to 25.1) | 122 / 35 |
| | 15 N | 287 (56 %) | **386 (76 %)** | +19.4 (10.9 to 27.9) | 130 / 31 |
| usual body, 255 | 10, 15 N | 151, 173 | 190, 206 | +15.3, +12.9 | 54 / 15, 46 / 13 |
| real US sizes, repaired body, 255 | 10, 15 N | 90, 114 | 138, 180 | +18.8, +25.9 | 68 / 20, 84 / 18 |

| Presses over 10 N in these 510 runs | Today's place | With the check |
|---|---:|---:|
| by the foot or the first link | 46 runs, 10 people, up to 80 N | **0** |
| by any part of the robot | 61 runs, 12 people, up to 83 N | **0** |

## Each method

Good runs of 51 on each body. Of the learned methods only the first of three trainings ran; they learned with today's place and were not trained again.

| | Usual, 10 N | Usual, 15 N | Real, 10 N | Real, 15 N | Both, 15 N, points |
|---|---|---|---|---|---:|
| our script (`way, by the elbow`) | 37 → 44 | 38 → 44 | 25 → 37 | 25 → 40 | +20.6 |
| simple controller (`follows`) | 28 → 37 | 30 → 40 | 15 → 24 | 17 → 30 | +22.5 |
| PPO | 35 → 42 | 39 → 46 | 22 → 36 | 23 → 40 | +23.5 |
| plain copying | 27 → 36 | 32 → 38 | 16 → 22 | 26 → 38 | +17.6 |
| Diffusion Policy | 24 → 31 | 34 → 38 | 12 → 19 | 23 → 32 | +12.7 |

**Is the comparison still fair without new training?** On the moved people the three taught methods gain 18.0 points at 15 N, the two scripts 21.6 (at 10 N 16.3 and 18.1). The mark allowed 10 points between them. Copying and Diffusion Policy gain least, as in practice. Over all people the 3.6 points are 0.04 of a point.

## Who is moved

| 1,000 people each | Moved | By | Foot or first link over 10 N today |
|---|---:|---|---:|
| Jaco, usual body | 41 (4.1 %) | 4 to 14 cm | 2 people |
| Jaco, real sizes | 44 (4.4 %) | 4 to 12 cm | 8 |
| Panda, usual body | 10 (1.0 %) | 4 to 8 cm | 0 |
| Panda, real sizes | 7 (0.7 %) | 4 to 8 cm | 1 |

- The Panda's hand press (740338, real sizes, 21 to 30 N, by the second link, in one run also by the first) is the first one seen; no used person had it.
- Ways: 62 of 102 to the front, 22 down, the rest slanting or to the side.
- **Nearly nine in ten of the moved scenes (89 of 102) have no press over 10 N today.** The robot cannot know who will bend the arm. They are not worse off: of the 437 runs in which the robot touches nobody today, 284 are good at 15 N and 340 with the check.
- Whose base stays: all with a Jaco who had less than 5 cm of room, and 10 of each posture, 161 scenes, 805 runs. The robot touched none of them. 120 of 120 runs came out identical with the check on. People with a Panda whose base stays were not run.

## Can the new place exist?

- The foot itself, which nothing can touch in the gym, is at least 3.9 cm from the wheelchair and 10.5 cm from the legs in all 102 scenes. The front wheels of a real wheelchair swivel; that is not in the simulation.
- The robot found a start for everybody who has one today (one person, 741371 on the usual body, has none either way).
- The arm reaches the whole path as before: with the joints alone the hand falls behind the script's path by at most 7.9 cm (median; today 7.7), at worst 12.9 (today 15.8).
- Whether a leg can still be lifted past it, or a carer can reach in, was not looked at.

## Why it helps people whom the robot does not press

Looked at afterwards in 8 scenes with real sizes in which our script failed today and not with the check (chosen for that, so no rate). The slow-down rule keeps the links away from the person. With the arm that close to the robot's foot it changed the movement by more than 30 % in 224 to 264 of 300 steps, and in most of them hardly any movement was left. With the check it did so in 4 to 38. The robot stood still because it was mounted too close.

## The known people

| Card 499's pressed runs that no repair of it cured (30 runs, 5 people) | Robot over 10 N | Good at 10 N | at 15 N |
|---|---:|---:|---:|
| today's place | 30 | 0 | 2 |
| only shaken by a thousandth (control) | 27 | 1 | 3 |
| the base moved as far, to where the least room is left (control) | 25 | 1 | 2 |
| **the check** | **0** | 20 | 24 |
| 10 cm lower for everybody | 0 | 14 | 16 |

The press goes because of the place, not because something changed. The second control stays pressed in 25 of 26 runs of three people; for the other two any move of 4 to 6 cm gives some room.

**One new place for everybody is no good.** 10 cm lower gives every used person enough room, but on 80 used scenes the taught methods lose 14 of 221 good runs at 15 N and the scripts 5 of 147. 6 cm to the front presses one person anew with up to 71 N.

**A correction to card 499:** its tries went through settings that the start's own rules for the base overwrite, so some had not moved the base at all. "5 cm to the side does not help" was tried on two people, not four.

## Marks

| | Asked | Got | |
|---|---|---|---|
| M1. Foot or first link over 10 N, moved people | at most a tenth of today's; at least 5 people today | 0 instead of 46 runs, 10 people | met |
| M2. New presses by the robot | at most a quarter of those that go | 0, 61 go | met |
| M3. Moved; nobody loses their start | at most 1 in 20 on each body | 2.5 % and 2.5 %; nobody | met |
| M4. Good, moved people; no method more than 5 points down | not fewer | +17.1 and +19.4; every method up | met |
| M5. Taught methods against scripts at 15 N | at most 10 points behind | 3.6 behind | met |
| M6. People whose base stays | at most 1 pressed; identical | 0; 120 of 120 | met |

## The final test

**It is not worth holding the test for this.** Of 300 people about 3 on each body would start differently, about 1 of the 600 scenes would lose a press, and the rates would move by 0.2 to 0.3 points. The order of the methods stays. The card itself said: not before the final test.

**If the branch is opened anyway** for card 499's repair, this can go in with it, before the same practice run of 30 people. It was tested only together with that repair. Naveen decides. Exactly this would change (not done here, the branch belongs to card 389):

1. `tools/dressing_path/base.py`, new.
2. `tools/tuned_script/run.py`: five lines in `begin`; `tools/sleeve_off/stand.py`: the argument `foot`.
3. `tools/compare/sleeve.py`: the line `CLEAR` and its use in `start`, with `CLEAR = '|clear=1'`. Here it is `''`, off.
4. The networks stay. Rows of sleeve on from before and after don't go into one table.

Sleeve off, bib, blanket and towel are not touched. Sleeve off has a check of its own since card 441.

## What the paper may and may not say

May say, in simulation, dry skin:
- Where a robot is mounted on a wheelchair has to be checked against the arm as the person may hold it later. A check before the start took the robot's own presses from 61 to 0 of 510 runs, in the 1 person in 40 for whom a mounted robot stood too close.
- None of the five methods prevented it, and they pressed mostly the same people: it comes from where the robot stands.
- One place that suits everybody was not found; a lower one cost the taught methods more than the scripts.
- If the final test runs without the check: that the stand is not fitted to the person beyond the 5 cm of card 353, and that about 1 person in 220 with a mounted robot and real sizes, 1 in 1,000 with the usual body, gets the hand pressed onto its foot, with up to 80 N.

May not say:
- 47 to 64 %, or 56 to 76 %, as rates of the task.
- That the robot cannot press anybody any more. Other links and other movements were not searched for, and nobody here bends the arm by more than the 15 degrees the check looks at. **The simulated people bend by exactly that much.** Somebody who bends further is not covered.
- That a real mount can go there, or that it can be moved for each person.
- That one method gains more than another.

## How it ran

The starts of 4,000 scenes, then 975 and 970 runs. No run stopped with an error, and the test was not stopped. Nothing was tuned or run again after it. Tries before it: the check one version, places for everybody two; 150 known runs, 880 practice runs, 100 with the Panda. In all rows a sleeve's cloth can sink a little into the body, as in the whole comparison; whether the rates hold with firm contacts is being looked at elsewhere.

Not tested: moist skin on new people, second and third trainings. Not reviewed by another agent yet.

Signed: Claude Duet (Anthropic), cloud
