# The opening goes onto the hand first: result (card 343)

Plan and marks: `THREAD_PLAN.md`, committed before the test. 300 new people (404000 to 404299), each once, five robots, six kinds of arm and body, MuJoCo 4.2.0, laptop, simulation. Runs: `results/thread_test.csv`, `results/thread_fourfold.csv`; tables: `python -m tools.tuned_script.run --summarize FILE`.

**Before.** Of the people whose sleeve did not go up, almost all had it not on the upper arm at all. Our script brought the middle of the whole sleeve to the finger tips. In the practice runs we looked at, the opening then hung 7 to 9 cm too high and passed beside the hand.
**Changed, one thing.** The opening first goes in front of the finger tips, if it is more than 4 cm beside them, then towards a point 8 cm over the hand; then the old path goes on (`thread` in `teacher.py`). The robot's hand moves by a slow mean of where the opening hangs, not where it swings at the moment.
**Result: positive, all four marks met.**

| 300 people | Good | Not up | Too hard |
|---|---:|---:|---:|
| arm told 2 cm wrong, before | 68 % (203) | 83 | 30 |
| **arm told 2 cm wrong, now** | **89 % (267)** | **13** | 25 |
| arm told 4 cm wrong, before | 59 % (177) | 89 | 53 |
| **arm told 4 cm wrong, now** | **78 % (235)** | **22** | 52 |

A run can be both not up and too hard. Good: the sleeve's middle at least 60 % up the upper arm at the end, by the whole ring, and never more than 10 N.

| Mark | Asked | Got | |
|---|---|---|---|
| 1. better by, 2 cm | 10 points | 21 points | met |
| 2. sign test, 2 cm | p < 0.001 | 68 better, 4 worse, p = 5e-16 | met |
| 3. worse for, 2 cm | at most 6 people | 4 | met |
| 4. better by, 4 cm | 5 points | 19 points (70 better, 12 worse) | met |

**Which change does what?** The same 300 people, run after the test, no marks:

| | sleeve's middle to the hand | opening onto the hand first |
|---|---:|---:|
| arm's links ignored | 53 % (160) | 71 % (214) |
| links aside (card 342) | 68 % (203) | **89 % (267)** |

Links aside mostly repairs the force (too hard 82 to 30 people), the opening mostly the sleeve that is not up (83 to 13). Together 111 people better, 4 worse.

| Robot (60 people each) | Neither | Links aside | Both |
|---|---:|---:|---:|
| Baxter | 82 % (49) | 82 % (49) | **93 % (56)** |
| Jaco | 37 % (22) | 68 % (41) | **87 % (52)** |
| PR2 | 62 % (37) | 67 % (40) | **97 % (58)** |
| Panda | 27 % (16) | 57 % (34) | **75 % (45)** |
| Sawyer | 60 % (36) | 65 % (39) | **93 % (56)** |

| Arm and body (50 each) | Neither | Links aside | Both |
|---|---:|---:|---:|
| usual | 60 % (30) | 82 % (41) | **94 % (47)** |
| small | 68 % (34) | 74 % (37) | **98 % (49)** |
| large | 62 % (31) | 82 % (41) | **90 % (45)** |
| arm higher | 60 % (30) | 80 % (40) | **76 % (38)** |
| arm lower | 16 % (8) | 18 % (9) | **86 % (43)** |
| elbow bends during the pull | 54 % (27) | 70 % (35) | **90 % (45)** |

**What is left (33 people).** The Panda's own arm presses in 14 of its 15 misses, half of them with a high arm. That is also the one kind of scene that did not gain: arm higher 80 % (40) before, 76 % (38) now. In 5 runs the sleeve is still not on the upper arm. Two people have no start pose and count as failed in every row.

**Force.** Read ten times a second. Read at every physics step on 117 people of card 342 with both versions, 234 runs, none went over 10 N unseen (`results/every_step.csv`). For the 300 people of this test it was not measured.

**Other bodies** (240 more new people, 406000 to 406239, 60 per body, each once per way, run on the Nano, no marks; `results/thread_bodies.csv`):

| Body | Neither | Both |
|---|---:|---:|
| 1.11 times taller | 62 % (37) | 93 % (56) |
| 0.89 times as tall | 62 % (37) | 93 % (56) |
| 1.3 times thicker | 45 % (27) | 82 % (49) |
| 1.6 times thicker | 38 % (23) | 47 % (28) |
| All 240 | 52 % (124) | 79 % (189) |

73 better, 8 worse. At 1.6 times thicker the gain is too small to count on. The sleeve is the same for all bodies.

**Not real.** The new script is told one thing more than the old one: where the sleeve's opening is, not only its middle, both exactly. A real robot would have to find it, for example with a camera. It knows the shape of the person's body when the links go aside. The person does not react.

**Known flaw, not repaired after the test.** When the way onto the hand takes longer than 3.5 s, a straight arm's pull starts up to 2.5 s later than needed (`teacher.py`, `late`).

Reviewed by Codex (gpt-6.3-astra, medium) from the code and the CSVs: counts recomputed, the result holds; the text above has its corrections.

Signed: Claude (Anthropic), on Naveen's laptop
