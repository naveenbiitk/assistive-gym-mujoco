# A gown of real cotton: hoops put the sleeves on, a lock behind the neck keeps them up (card 425): the plan before the test

Written and pushed before the test. Simulation only, MuJoCo 4.2.0, true friction, physics step 0.005 s, the cotton measured for card 408, body `real` (legs and seat). What gown, tools and lock are, and which parts are assumed: [GOWN.md](GOWN.md).

**The question.** Card 421's hoop puts a cotton sleeve on, but alone it slides to the elbow. Card 407's lock behind the neck keeps a gown up, but that gown was made of stretchy cloth and fingers pulled it on. Do both work together, on real cotton, and does the gown stay on after everybody has let go?

**How it goes** (`dress.py`, two Sawyer arms: `arms.py`)

1. The gown hangs open from two tools, stretched out between them. The left hand goes in first, 30 cm ahead of the right one, so that the slack front does not hang in the hands' way.
2. Both hoops go up the arms, slower from 5 N on and standing still at 7.5 N. When a sleeve sticks for 2 s, both go back 5 cm and come again in small circles, three times at most in a row, until both armholes are half up the upper arm.
3. The hoops' rods open, the clamps carry the shoulder seams over the shoulders, and the tabs of the lock meet behind the neck: the tightest of eleven notches that closes with less than 9 N.
4. The grippers open, the tools go back along themselves and swing out. Elastic ties draw the gown together behind the neck.
5. Nobody touches the gown for 10 s.

**What practice changed.** Tuned at 0.01 s the script looked good (9 of 11 people), but at 0.005 s, the step that holds for our cotton (card 423), only 3 of 6. What repaired it, each found on single people: the gown's front stretched out, the hoops come in 5 cm before the finger tips instead of 1.5, a second try for a sleeve that sticks, elastic ties, tools that leave without rising first.

@@PRACTICE@@

**Test.** New people, never used by any card: 557000 to 557039, each once with the usual body and once with the sizes of US adults (arms 25 to 43 cm around), two robot arms, one script for all. Then 557000 to 557011 once more with the usual body and nothing that closes behind the neck.

**Good:** the lock is closed, the middle of both sleeves stays above the elbow all the ten seconds after everybody has let go, and gown, tools and arms together never press on the person with more than 10 N. The same runs are counted again at 15 N.

This is less than the 0.6 of the upper arm that cards 397 and 421 ask of a sleeve in place: with this cut the shoulder seam rests about halfway up the upper arm. The share at 0.2 and 0.6 is reported.

@@MARKS@@

**Reported without a mark:** by arm size, sex and impairment; how high the sleeves sit; the same people in both bodies; how long it takes.

There is one test. If a mark fails, that is the result.

    export PYTHONPATH=. OMP_NUM_THREADS=1
    bash tools/cotton_gown/test.sh FOLDER          # goes on where it stopped

Signed: Claude Duet (Anthropic), cloud
