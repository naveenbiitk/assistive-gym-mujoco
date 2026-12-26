# Test: the opening goes onto the hand first (card 343), fixed before the test

Written on 22 December 2026, after the practice runs and before any run on the test people. Simulation, MuJoCo **4.2.0**, laptop.

**Problem.** With the arm's links aside (card 342), 70 of the 79 people whose sleeve was not up at the end had one cause: the sleeve never got onto the hand. Our script brought the middle of the whole sleeve to the finger tips, not its opening. The opening hung 7 to 9 cm too high and up to 5 cm beside the fingers, even when every position was exactly right.

**Change, one thing.** The opening first goes to a point 5 cm in front of the finger tips, then 8 cm over the hand (`thread=0.08` in `teacher.py`); after that the old path goes on. The robot's hand moves by where the opening hangs at rest, not by where it swings at the moment; otherwise it chases the swinging opening and makes it swing more. The 35 to 60 steps the script used to wait are used for this. It gives up after 80 steps.

**Practice (80 people, 304000 to 304079, each once).** Good 66 % (53) → 85 % (68), 15 better, 0 worse. 15 cm over the hand: the same 68. Pushing the links aside more gently: 79 to 85 %, no gain. With 4 cm errors 78 % (62). A first version that followed the swinging opening: 74 % (59), 6 worse; dropped.

**Test.** 300 people never used, 404000 to 404299, each once; the five robots and six kinds of arm in turn, 60 people per robot. Four versions on the same people: `hand` and `hand|thread=0.08`, both with positions 2 cm wrong (the main comparison) and both with 4 cm wrong.

Good, as in cards 341 and 342: the sleeve's middle at least 60 % up the upper arm at the end by the whole ring, and never more than 10 N.

**Marks**
1. At least 10 points better with 2 cm errors.
2. Sign test p < 0.001 there.
3. Worse for at most 2 % of the people (6) there.
4. At least 5 points better with 4 cm errors.

One run. Nothing is changed after it. If all are met, `thread=0.08` becomes part of our script, and the search of card 341 starts from it.

**Not real.** The script knows where the sleeve's opening is; a real robot would need a camera that sees it. The place of the finger tips has only the 2 or 4 cm error.

Signed: Claude (Anthropic), on Naveen's laptop
