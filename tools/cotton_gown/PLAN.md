# A gown of real cotton: hoops put the sleeves on, a lock behind the neck keeps them up (card 425): the plan before the test

Written and pushed before the test. Simulation only, MuJoCo 4.2.0, true friction, physics step 0.005 s, the cotton measured for card 408, body `real` (legs and seat). What gown, tools and lock are, and which parts are assumed: [GOWN.md](GOWN.md).

**The question.** Card 421's hoop puts a cotton sleeve on, but alone it slides to the elbow. Card 407's lock behind the neck keeps a gown up, but that gown was made of stretchy cloth and fingers pulled it on. Do both work together, on real cotton, and does the gown stay on after everybody has let go?

**How it goes** (`dress.py`, two Sawyer arms: `arms.py`)

1. The gown hangs open from two tools, its front loose between them. The left hand goes in first, 30 cm ahead of the right one.
2. Both hoops go up the arms, slower from 5 N on and standing still at 7.5 N. When a sleeve sticks for 2 s, both go back 5 cm and come again in small circles, three times at most in a row. When that ends below half of the upper arm, as with thick arms, they go on in turns: one climbs 6 cm, goes back 4 cm, and then it is the other one's turn.
3. The hoops' rods open, the clamps carry the shoulder seams over the shoulders, and the tabs of the lock meet behind the neck: the tightest of fifteen notches that closes with less than 9 N.
4. The grippers open, the joints get softer, the hoops swing out from under the arms and leave. Elastic ties draw the gown together behind the neck.
5. Nobody touches the gown for 10 s.

**What practice changed.** Tuned at 0.01 s the script looked good (9 of 11 people), but at 0.005 s, the step that holds for our cotton (card 423), only 3 of 6. What repaired it, each found on single people:

- the hoops come in 5 cm before the finger tips instead of 1.5, a second try for a sleeve that sticks, elastic ties;
- the gym's own unused robot stood where our left arm works, and blocked it on thick people. It no longer touches anything. Every earlier row with robots has this fault;
- the front hung so tight that it caught under the right hand of a wide person;
- soft joints and a slow turn when the tools leave (16 and 21 N on two people before, no touch since);
- hoops that climb in turns, and ties up to 27 cm, for arms from 35 cm on; they stop before they press the gown into the chest.

**Practice** with two robots at 0.005 s, each person's latest run (518001 to 518032):

| | good at 10 N | good at 15 N |
|---|---:|---:|
| Usual bodies | 12 of 12 | 12 of 12 |
| Sizes of US adults, arms up to 34 cm | 7 of 7 | 7 of 7 |
| Sizes of US adults, arms of 35 and 36 cm | 3 of 6 | 3 of 6 |

An eighth person with an arm of 30 cm was still being computed when this was written: before the last repair that run hung, because a hoop that was held up waited for ever. The script was repaired on many of these people, a few of the runs are from before the last repairs, and nobody here has an arm over 36 cm, as one in six of the new people will have. So the test should come out lower. Up to here this card took about 200 whole runs in batches and about 140 single tries.

**Test.** New people, never used by any card: 557000 to 557039, each once with the usual body and once with the sizes of US adults (arms 25 to 43 cm around), two robot arms, one script for all. Then 557000 to 557011 once more with the usual body and nothing that closes behind the neck.

**Good:** the lock is closed, the middle of both sleeves stays above the elbow all the ten seconds after everybody has let go, and gown, tools and arms together never press on the person with more than 10 N. The same runs are counted again at 15 N.

This is less than the 0.6 of the upper arm that cards 397 and 421 ask of a sleeve in place: with this cut the shoulder seam rests about halfway up the upper arm. The share at 0.2 and 0.6 is reported.

**Marks,** for the two robots:

1. Usual bodies: good at 10 N for at least 32 of 40, at 15 N for at least 35 of 40.
2. Sizes of US adults: good at 10 N for at least 20 of 40, at 15 N for at least 26 of 40.
3. When the lock has closed, both sleeves are still above the elbow after ten seconds for at least 90 % (both bodies together).
4. A tool or an arm by itself presses on the person with more than 10 N in at most 2 of the 80 runs.
5. Without the lock both sleeves stay above the elbow for fewer of the same 12 people (exact McNemar test, p < 0.05).

**Reported without a mark:** by arm size, sex and impairment; how high the sleeves sit; the same people in both bodies; how long it takes.

There is one test. If a mark fails, that is the result.

    export PYTHONPATH=. OMP_NUM_THREADS=1
    bash tools/cotton_gown/test.sh FOLDER          # goes on where it stopped

Signed: Claude Duet (Anthropic), cloud
