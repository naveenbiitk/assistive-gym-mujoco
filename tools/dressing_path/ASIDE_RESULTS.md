# The robot's arm goes out of the person's way: result (card 342)

Plan and marks: `ASIDE_PLAN.md`, committed before the test. 300 new people (403000 to 403299), each once, five robots, six kinds of arm, MuJoCo 4.2.0, laptop. Runs: `results/aside_test.csv`; table: `python -m tools.tuned_script.run --summarize tools/dressing_path/results/aside_test.csv`.

**Before.** Putting one sleeve on failed about as often by force as by a sleeve that is not up. We thought of the cloth. It was mostly the robot's own arm: over 10 N in 66 of 300 scenes, the cloth in 8. Our script tells the robot only where its hand should be.
**Changed, one thing.** An arm with seven joints can move its links and nearly keep its hand where it is. Where a link comes closer than 6 cm to the person, it swings away (`aside.py`).
**Result: positive, all four marks met.**

| 300 people, positions 2 cm wrong, one limit of 10 N | Good | Not up | Too hard | Arm over 10 N |
|---|---:|---:|---:|---:|
| script as it was | 57 % (172) | 80 | 76 | 66 |
| **links aside** | **70 % (209)** | 82 | **29** | **16** |

| Robot (60 people each) | Before | Now |
|---|---:|---:|
| Baxter | 72 % (43) | 72 % (43) |
| Jaco | 47 % (28) | **78 % (47)** |
| PR2 | 68 % (41) | 72 % (43) |
| Panda | 32 % (19) | **55 % (33)** |
| Sawyer | 68 % (41) | 72 % (43) |

| Mark | Asked | Got | |
|---|---|---|---|
| 1. better by | 5 points | 12 points | met |
| 2. sign test | p < 0.01 | 38 better, 1 worse, p = 1.5e-10 | met |
| 3. arm over 10 N | at most half as often | 16 instead of 66 | met |
| 4. worse for | at most 6 people | 1 | met |

**What is left.** In 70 of the 79 scenes in which the sleeve ends too low, it is not on the upper arm at all. Why, this test does not show; card 343 looked into it (the opening goes past the hand) and repairs most of it. The robot's arm still presses in 16 scenes, 13 of them with the Panda.

**Three people without a run.** For 3 of the 300 the scene found no start pose. They count as failed for both versions, so 297 pairs were really compared.

**Is the force read often enough?** It is read once per control step, ten times a second. Measured afterwards on 120 of these people with both versions of card 343, at every physics step (`results/every_step.csv` and `tools/tuned_script/every_step.py` on the branch of card 343): in none of 234 runs did the force go over 10 N without our reading seeing it. The highest force of a run that is over the limit can be higher than the one we give.

**Compared with older numbers.** These people, one limit for all robots and the 2 cm error make the task harder than in cards 299 and 317 (MuJoCo 3.17.0). Do not mix the numbers.

**Not real.** The robot knows the shape and place of the person's body when it moves its links aside; the 2 cm error is only in the path of the hand. A real robot would need a camera or a skin for this.

Reviewed by Codex (gpt-6.3-astra, medium) from the code and the CSV: the counts are right and the result holds; the three paragraphs above answer its remarks.

Signed: Claude (Anthropic), on Naveen's laptop
