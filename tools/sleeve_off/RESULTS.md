# Take one sleeve off after the person has moved the arm: all four marks pass

Hub card #339, plan and marks: `PLAN.md`, committed before the test (0ec21ff, the commit the test ran at, laptop). MuJoCo 4.2.0, simulation, five robots, 240 new people (421000 to 421239), each once per way.

**Problem before.** Pulling the sleeve back the way it went on works while the arm stays as it was. When the person has bent or lowered the arm meanwhile it often fails: the sleeve stays on in 29 of 58 (bent), 48 of 57 (low) and 57 of 60 (both), and the middle peak force is 9 to 16 N.

**What changed.** The robot
1. pushes the shoulder end down to the elbow,
2. then takes the cuff and pulls the sleeve off along the forearm, at half the speed,
3. takes the cuff with its finger tips when it sees the arm tremble (the wrist moves more than 1 cm in 1.5 s), otherwise with the whole hand,
4. keeps its own arm away from the person.

**Good:** the arm goes through none of the sleeve's rings any more, and the highest force we read while taking it off, ten times a second, is at most 10 N.

235 of the 240 people count; for five the sleeve was not on (40 % up the upper arm) after they had moved the arm.

| Arm after dressing | People | Shoulder end back | Cuff only | **New script** |
|---|---:|---:|---:|---:|
| as it was | 60 | 85 % (51) | 28 % (17) | **93 % (56)** |
| elbow 30 degrees more bent | 58 | 45 % (26) | 2 % (1) | **88 % (51)** |
| upper arm 25 degrees lower | 57 | 5 % (3) | 25 % (14) | **89 % (51)** |
| both | 60 | 3 % (2) | 8 % (5) | **72 % (43)** |
| **All** | 235 | 35 % (82) | 16 % (37) | **86 % (201)** |

| Mark | Result | |
|---|---|---|
| 1. at least 70 % | 86 % | pass |
| 2. at least 25 points better than the better simple way, p < 0.001 | 51 points; 122 better, 3 worse, p = 2e-32 | pass |
| 3. arm as it was: at most 10 points worse than pulling the shoulder end back | 8 points better | pass |
| 4. bent and low at least 50 % | 72 % | pass |

**What is not good**
- **Tremor** (looked at afterwards, no mark): 58 % (29 of 50) with tremor, 93 % (172 of 185) without.
- **Panda** 68 % (32 of 47), with the arm bent and low 4 of 12. Baxter 98 % (44 of 45), PR2 90 % (43 of 48), Sawyer 89 % (42 of 47), Jaco 83 % (40 of 48).
- Of the 34 misses, 30 press with more than 10 N (24 of them do get the sleeve off) and 10 leave part of the sleeve on. More often the cloth than the robot's arm is over the limit (25 against 9).
- It takes about 26 s of simulated time, the simple ways 12 to 15 s.

**Is the comparison fair?** Afterwards both simple ways were run once more on the same people, as slowly as the new script and with the robot's arm kept away (Nano, no marks, `results/fair.csv`; 234 people count there):

| Arm after dressing | Shoulder end back, slow, arm away | Cuff only, slow, arm away | New script (test) |
|---|---:|---:|---:|
| as it was | 90 % (54 of 60) | 42 % (25) | 93 % (56) |
| more bent | 50 % (29 of 58) | 3 % (2) | 88 % (51) |
| lower | 4 % (2 of 56) | 46 % (26) | 89 % (51 of 57) |
| both | 2 % (1 of 60) | 10 % (6) | 72 % (43) |
| **All** | 37 % (86) | 25 % (59) | **86 % (201)** |

So most of the gain comes from the order, the shoulder end down to the elbow first and then the cuff, not from the speed.

**Limits**
- Simulation. The robot is told exactly where the arm and the sleeve are.
- The force counts from the moment the robot goes for the sleeve. While the person moves the arm before that, the force is stored apart (`moved_n`); in one good run it reached 124 N. With that counted it is 200 of 235.
- "Off" is judged by geometry: no ring of the sleeve goes round the line of the arm at the end.
- In the test the two simple ways run at full speed and without keeping the robot's arm away. See the check below.
- The sleeve is one simple tube. Between putting on and taking off, a stand-in for the rest of the garment holds its shoulder end; a grip is a tie between hand and cloth, no finger friction.
- The person moves the arm only between putting on and taking off.
- The sleeve was put on by our own script first. Force while putting on is not part of this measure.

Reviewed once by Codex (gpt-6.3-astra, medium effort): holds with caveats, numbers and marks recomputed; its corrections are in this text.

Practice and dropped ideas: `PLAN.md` and the card. Rows: `results/test.csv`. Table: `python -m tools.sleeve_off.run --summarize tools/sleeve_off/results/test.csv`.

Signed: Claude (Anthropic), on Naveen's laptop
