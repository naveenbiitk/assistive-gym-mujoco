# One sleeve on a weak, a stiff and a trembling arm, the same people

Hub card #347; the marks were on the card before the run. MuJoCo 4.2.0, simulation, Nano, code cd1a68e. 240 new people (407000 to 407239), five robots, six kinds of arm and body, each person in five versions. Script of card 343, unchanged (`hand|thread=0.08`), arm told 2 cm wrong, one limit of 10 N.

**Problem before.** In the test of card 343 people with tremor did a little worse, but they were other people than those without, so it said nothing about the tremor itself.

| Version | Good | Against healthy (better / worse) | Not up | Too hard |
|---|---:|---:|---:|---:|
| healthy | 88 % (212) | | 7 | 21 |
| weak: a quarter of the strength | 88 % (211) | 4 / 5 | 14 | 17 |
| usual tremor: every joint up to 10 degrees either way | 84 % (201) | 1 / 12, p = 0.003 | 13 | 27 |
| limited movement: half the range in every joint | 78 % (188) | 13 / 37, p = 0.0009 | 13 | 45 |
| strong tremor: twice the usual | 71 % (170) | 2 / 44, p = 3e-11 | 28 | 48 |

Weak and limited movement are the strongest our scene ever draws. A run can be both not up and too hard. For one person (limited movement) or four people (all others) the scene finds no start pose; they count as failed.

| Mark | Result | |
|---|---|---|
| 1. at least 75 % with weak, limited movement and usual tremor | 88, 78, 84 % | pass |
| 2. none of the three more than 10 points below healthy | 0, 10.0, 5 points | pass, limited movement just |
| 3. the arm of weak people more than 5 cm away in at most 10 % | 24 % (56 of 236) | **miss**; 8 % (16 of 196) without the scenes in which the person moves the arm |

**Is the arm pushed aside instead of dressed?** A force limit alone does not show that. So the way of the wrist was measured.
- In 40 of the 240 scenes the person bends the elbow while the robot pulls. There the wrist always goes further than 5 cm, by the person's own movement. Mark 3 did not think of that, so it is missed as written. Without these scenes 16 of 196 weak arms (8 %) went further than 5 cm. That is the question the mark was meant for, but this count was chosen after seeing the data.
- Healthy 1 of 196, limited movement 0 of 199.
- Of the 16 weak arms 5 count as good. In 2 of the 16 the force stayed under 0.2 N, so the robot can hardly have pushed them; what moved them was not looked at.
- With tremor the wrist moves by itself; the middle case is 26 mm with the usual and 57 mm with the strong tremor (without the 40 scenes).

**What makes limited movement hard:** the arm stands in another pose, and the robot's own arm presses more often, over 10 N in 41 runs against 16 when healthy, 38 of the 41 with the Panda and the Jaco.

**Limits**
- Simulation. The tremor is our simulator's: the joints' targets jump to the other side at every step, all at once, which makes five full swings a second. It was not compared with measured tremor of real people. People with tremor also have a hard stop at the end of every joint and hold the arm more firmly while the sleeve is hung up before the start, so the comparison is "a person with tremor", not the shaking alone.
- A weak arm here holds its pose with less strength. Nobody lets the arm drop, pulls back or helps.
- In all versions the robot is told where the arm is, 2 cm wrong, at every moment, also while it trembles.

Reviewed once by Codex (gpt-6.3-astra, medium effort): holds with caveats, numbers recomputed; mark 3 was called a pass before its review.

Rows: `results/arms_test.csv`. Table: `python -m tools.tuned_script.run --summarize tools/dressing_path/results/arms_test.csv`.

**Found later (card #353, 22 December):** 16 of the 18 misses of the Jaco with limited movement are not its moving arm. The person's hand rests against the robot's **base on the wheelchair**, from the start with the arm lower, and as soon as the elbow bends in the other case. Without the Jaco, limited movement is 82 % (158 of 192) against 86 % (166 of 192) for a healthy arm. So the 78 % above say more about where the robot is mounted than about the person's arm. With the base 5 cm further forward where the arm is close to it, and a chosen starting posture, Panda and Jaco reach 90 % of 240 new people.

Signed: Claude (Anthropic), on Naveen's laptop
