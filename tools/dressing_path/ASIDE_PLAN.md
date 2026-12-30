# Test: the robot's arm goes out of the person's way (card 342), fixed before the test

Written on 22 December 2026, after the practice runs and before any run on the test people. Simulation, MuJoCo **4.2.0**, laptop.

**Problem.** Putting one sleeve on fails most often by force. We always thought of the cloth. On 120 practice scenes the script failed 45 times; the robot's own arm pressed the person with more than 10 N in 25 scenes, the cloth in 4. Our script prescribes only where the hand is.

**Change, one thing.** Where a link of the arm comes closer than 6 cm to the person, the joints swing it away with the movement that leaves the hand where it is (`aside.py`). The hand comes first: the links get what it leaves of the joints' speed, nothing goes further into a joint limit, and when the hand is more than 4 cm behind its goal the links push less.

**Practice (people 304000 to 304003, 30 scenes each).** Good 62 % (75 of 120) → 72 % (86), 11 better, 0 worse. With 4 cm 69 % (83), 8 cm 69 % (83). If the arm never pressed: 74 % (89). Only Jaco (13 → 17 of 24) and Panda (5 → 12 of 24) change; the arms of Baxter, PR2 and Sawyer never pressed.

**Test.** 300 people never used, 403000 to 403299, each once; the five robots and six kinds of arm in turn, 60 people per robot. Two versions on the same people: `hand` and `hand|room=0.06`. All positions the script is told are 2 cm wrong.

Good, as in card 341: the sleeve's middle at least 60 % up the upper arm at the end by the whole ring, and never more than 10 N.

**Marks**
1. At least 5 points better.
2. Sign test p < 0.01.
3. The arm presses with more than 10 N in at most half as many scenes as before.
4. Worse for at most 2 % of the people (6).

One run. Nothing is changed after it. If all are met, `room=0.06` becomes part of our script, and the search of card 341 starts from it.

**Not real.** The robot knows the shape of the person's arm and body (the 2 cm error is only in the hand's path); a real one would need a camera and slower, softer joints.

Signed: Claude (Anthropic), on Naveen's laptop
