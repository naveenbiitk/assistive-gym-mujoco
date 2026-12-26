# Thick arms: why the robot finds no starting posture, and a higher start for these people

Hub card #368. Written before any of the test's people was opened. MuJoCo 4.2.0, simulation, Nano. "The rule" is `|thick=1` of card 358, arms and body 1.6 times thicker.

**Problem.** In the test of card 358, 27 of the 54 people still missed had no starting posture: the scene draws 100 postures and rejects all.

**The look** (nothing changed, 200 practice people 443000 to 443199, `results/no_start_people.csv`, `results/no_start_attempts.csv`). With the rule 16 people have no start, 14 of 100 with the Jaco and 2 of 100 with the Panda, all men.
- Jaco: 1,399 of 1,400 rejected attempts have the robot's own hand closer than 5 cm to the person, 1,397 times a finger to the person's hand. The start place and the direction of the robot's hand are fixed, so its fingers are at the same place in every attempt: 20 to 50 mm from the thick hand, middle 41 mm. No posture of the arm can repair that.
- Panda: 160 of 200 attempts the same, 36 times a moving link of the arm, 4 times the robot touches itself.
- The wheelchair is never the reason. Another draw of 100 at the same place finds a posture for 1 of the 14 with the Jaco and for both with the Panda.
- Before the rule 14 people with the Jaco had no start as well, but for 6 of them the reason was the arm's third link beside the hand, which the rule repairs. Seven others lose theirs: at the new start place, further in front, the fingers are too close to the hand.

**The change.** Where all 100 attempts are rejected, the sleeve hangs 4 cm higher and the robot searches again, up to five times. The checks and the 5 cm stay. Who has a start is treated exactly as before. In the way's text: `climb=0.04`.

**Practice**, the same 200 people (`results/no_start_practice.csv`): 80 % (160) to 86 % (173). No start: 16 to 0, of these 13 good. The 184 others are the same in every number. The 4 cm were chosen among 2, 4 and 6 cm on the same 16 people (10, 13 and 12 good, laptop), so the 13 are too kind.
The six usual kinds of arm, 120 practice people (443000 to 443119, `results/no_start_usual.csv`): 108 to 109 good. One person had no start and is good now, the 119 others are the same in every number.

**The test, once**, nothing changed after this, in two jobs only because of their length: 300 new people (444000 to 444299), 1.6 times thicker, Panda and Jaco in turn, each person with the rule and with the rule and `climb=0.04`.

**Marks**
1. No starting posture for at most 3 of the 300 people with the change.
2. Of the people who had none with the rule alone, at least 60 % are good with the change.
3. All 300: at least 4 points better, two-sided sign test p < 0.01, nobody worse.
4. All 300: at least 80 % good with the change.

Good: the sleeve's middle at least 60 % up the upper arm at the end, by the whole ring, and at most 10 N on the person in every reading, ten a second. An error or no starting posture is a miss.

Signed: Claude (Anthropic), on Naveen's laptop
