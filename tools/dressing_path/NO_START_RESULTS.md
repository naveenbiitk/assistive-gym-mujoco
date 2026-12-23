# Thick arms: where the robot found no starting posture, the sleeve now hangs 4 cm higher

Hub card #368, builds on card 358. MuJoCo 4.2.0, simulation, runs on the Nano. Plan and marks were committed before the test: `NO_START_PLAN.md` (`d0b410a`).

**Result: positive, all four marks pass.** With arms 1.6 times thicker, 300 new people: 81 % (242) before, 86 % (259) now, 17 better, nobody worse.

## The problem before

For some people with thick arms the scene draws 100 postures for the robot and rejects all of them, so the dressing never begins. In the test of card 358 these were 27 of the 54 people still missed.

## What we saw when only looking

200 practice people, every attempt written down. 16 had no start, all men: 14 of 100 with the Jaco, 2 of 100 with the Panda.

- With the Jaco, 1,399 of the 1,400 rejected attempts have the robot's own hand closer than 5 cm to the person, 1,397 times a finger beside the person's hand. The place and direction of the robot's hand are fixed at the start, so its fingers are at the same spot in every attempt, 20 to 50 mm from the thick hand. No other posture of the arm can repair that.
- The hand is the main cause, not the only thing in every rejection. The count takes the hand first. In 511 of the 1,600 rejected attempts another link of the arm was closer than 5 cm as well (395 of 1,400 with the Jaco, mostly its third link beside the forearm, and 116 of 200 with the Panda). Every one of the 16 people also has attempts, at least 18 of 100, that only the hand rejects.
- With the Panda it is the same in 160 of 200 attempts. In 36 a moving link of the arm is too close, in 4 the robot touches itself.
- The wheelchair was never the reason.

## What changed

Where all 100 attempts are rejected, the sleeve hangs 4 cm higher and the robot searches again, up to five times. The check that keeps 5 cm from the person is not changed. In the way's text: `climb=0.04`, off by default.

## The test, once

300 people (444000 to 444299), each with the rule of card 358 and with the higher start added.

| | People | Before | Now | Better / worse | No start before / now | Of these good now |
|---|---:|---:|---:|---:|---:|---:|
| All | 300 | 81 % (242) | 86 % (259) | 17 / 0 | 18 / 0 | 16 |
| Panda | 150 | 81 % (121) | 83 % (124) | 3 / 0 | 2 / 0 | 2 |
| Jaco | 150 | 81 % (121) | 90 % (135) | 14 / 0 | 16 / 0 | 14 |

| Mark | Asked | Seen | |
|---|---|---|---|
| 1 | no start for at most 3 of 300 | 0 | pass |
| 2 | at least 60 % of those without a start good now | 89 % (16 of 18) | pass |
| 3 | at least 4 points better, p < 0.01, nobody worse | 5.7 points, p = 0.000015, nobody | pass |
| 4 | at least 80 % good | 86 % | pass |

Good: the sleeve's middle at least 60 % up the upper arm at the end, by the whole ring, and at most 10 N on the person in every reading, ten a second. No starting posture is a miss.

**What is left:** 41 misses. 26 times the robot's own arm presses on the person (19 Panda, 7 Jaco), 15 times the cloth.

## The plan was wrong in one sentence

It said that a person who has a start is treated exactly as before. 279 of the 282 are the same in every number, three with the Panda are not (444006, 444126, 444244). The look ahead compares 12 other postures, and those are now searched higher as well, so it chose one of them. One of the three became good, two are still missed. Without that one the gain is 16 people, 5.3 points, p = 0.00003. The comment in the code is corrected; what the code does is the same as in the test.

## The 5 cm hold only at the check

Seen after the plan was committed, set-up only, no pull. Between the check and the pull the sleeve hangs still for one second, and in this second the person's hand rises by about 5 cm (35 to 64 mm), for all of these thick people, with and without this change. The robot's hand moves less than 2 mm. The cause was found afterwards in card 370: with arms and body 1.6 times thicker the upper arm starts 13 to 15 mm inside the chest and is pushed out. Usual arms do not rise.

| Closest moving part of the robot to the person, the 300 people of the test | People | At the check | When the pull begins | Under 1 cm then |
|---|---:|---:|---:|---:|
| Jaco, start as before | 134 | middle 97 mm, at least 50 | middle 54 mm, one touches | 9 |
| Jaco, higher start | 16 | middle 69 mm, at least 55 | middle 23 mm, at least 1 | 4 |
| Panda, start as before | 146 | middle 112 mm, at least 50 | middle 66 mm, one touches | 10 |
| Panda, higher start | 4 | middle 131 mm, at least 80 | middle 131 mm, at least 35 | 0 |

These are measured on the Nano with the full set-up of the runs, with the fitted mount and the posture chosen by the look ahead (`results/no_start_gap_test.csv`). The first version of this text had 28 and 51 mm for the Jaco, from the 200 practice people and without these two steps. Measured again with both, the practice people give the same 28 and 51 mm (`results/no_start_gap.csv`), because the closest part is nearly always the robot's hand, whose place is fixed.

So the people with a higher start pass the check, but with the Jaco they begin with less room than most others. Of the two in the test who are still missed, one has its greatest force, 23 N from the robot, in the very first reading. If 5 cm are meant for the whole start, the check has to look at the arm after this second.

## Limits

- Simulation only, one kind of thick arm (arms and body 1.6 times thicker), one sleeve, two robots. Thinner thick arms were not tested with this change.
- Usual arms, practice only: 120 people, 108 to 109 good, the 119 who had a start are the same in every number.
- The 4 cm were chosen among 2, 4 and 6 cm on the 16 practice people without a start (10, 13 and 12 good). Practice as a whole: 80 % (160) to 86 % (173) of 200.
- The two ways were compared on the same people on the same machine. The rates are not to be set beside those of card 358, which had other people.

## Run it again

`python -m tools.dressing_path.no_start marks --out tools/dressing_path/results/no_start_test_a.csv tools/dressing_path/results/no_start_test_b.csv`

Rows: `results/no_start_people.csv`, `no_start_attempts.csv` (the look), `no_start_practice.csv`, `no_start_usual.csv`, `no_start_test_a.csv`, `no_start_test_b.csv`, `no_start_gap.csv`, `no_start_gap_test.csv`. Nano jobs 79, 80, 82, 84 and 86, 74 minutes together, and 89 for the gap, 13 minutes.

Reviewed once by Codex: holds with caveats. The count of the other links and the gap with the full set-up are its corrections.

Signed: Claude (Anthropic), on Naveen's laptop
