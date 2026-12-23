# The long sleeve with the Panda

Hub card #357. Written before any of the test's people was opened.

**Problem.** In the test of card #355 the way with the chosen starting posture (`hand|thread=0.08|by_length=1|look=12`) was good for 95 % over eight sleeves, but for the long sleeve with the Panda only for 65 % (13 of 20). Good: the sleeve's middle at least 60 % up the upper arm at the end, by the whole ring, and never above 10 N on the person.

**What practice showed** (people 434000 to 434199, long sleeve, Panda, Nano). Four separate causes, each traced in single runs:
1. **The look ahead did not follow the real path.** It let every joint make the whole asked movement in one step; the scene's servos make about 0.3 of it (Panda 0.27, Jaco 0.31, measured). So its hand swung around the goal, needed 80 steps instead of 20 to bring the opening over the person's hand, and was 20 to 50 cm from where the real hand was later. The end of the path was never looked at. With `share=0.3` the two hands are 0 to 13 cm apart, mostly under 5.
2. **The opening slips back at the elbow** (the sleeve is lost there). The robot turned at the elbow when the opening was only just past it.
3. **It does not see that the sleeve is up.** It stopped by the benchmark's two triangles, which say "no arm in the sleeve" when the ring is squashed. Then it pulled on until its own arm lay on the person.
4. **It stops at the end of the planned path** although the sleeve is a few centimetres short and the force is 2 to 4 N.

**What changes** (`hand|thread=0.08|look=12|by_length=2|whole=1|go_on=0.01|share=0.3`), one for each cause
- `share=0.3`: the look ahead moves as slowly as the real robot.
- `by_length=2`: turns later at the elbow by the whole extra length of the sleeve (11 cm), before by half of it.
- `whole=1`: stops when the sleeve is up by the whole ring.
- `go_on=0.01`: at the end of the path it goes on, 1 % of the upper arm per step and at most 30 %, until the sleeve is up.

**Practice**, long sleeve and Panda, the same people:

| Way | Good | Not up | Own arm over 10 N |
|---|---:|---:|---:|
| present way, 200 people | 77 % (154) | 25 | 25 |
| **all four changes, 200 people** | **90 % (179)** | 4 | 18 |
| 32 better, 7 worse, sign test p = 7e-5 | | | |
| first 100 people: present way | 72 % (72) | 15 | 16 |
| only the later turn | 79 % (79) | 6 | 17 |
| later turn, whole ring, going on | 86 % (86) | 4 | 12 |
| all four | 88 % (88) | 1 | 10 |
| other 100 people: present way | 82 % (82) | 10 | 9 |
| only the look ahead at the real speed | 85 % (85) | 10 | 6 |
| all four | 91 % (91) | 3 | 8 |

Tried and dropped, no gain: the path starts from where the opening came over the hand and does not go back (85 against 86 of 100); the robot chooses between the later and the earlier turn by the room (179 of 200 both). Their code is in commit `b34401c`. Other sleeves and the Jaco, 64 people, laptop, with this second one on: 63 good before and after.

**One test**, once, Nano, MuJoCo 4.2.0, nothing tuned afterwards. Each person with the present way and with the new way.
- A: Panda, long sleeve, 160 new people (435000 to 435159).
- B: Panda and Jaco in turn, eight kinds of sleeve, 128 new people (435160 to 435287, 8 per robot and sleeve), to see that nothing else gets worse.

**Marks**
1. A: at least 8 points better, two-sided sign test p < 0.01.
2. A: at least 84 % good with the new way.
3. A: the sleeve is not up (below 60 %) in at most half as many people as with the present way.
4. B: at most 2 more people get worse than get better.

Signed: Claude (Anthropic), on Naveen's laptop
