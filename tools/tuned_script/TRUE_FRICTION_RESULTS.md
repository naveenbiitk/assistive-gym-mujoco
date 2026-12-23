# Sleeve on with true friction: the repaired script

Hub card #382. MuJoCo 4.2.0, simulation only, 23 December 2026. Plan and marks: [TRUE_FRICTION_PLAN.md](TRUE_FRICTION_PLAN.md), committed before each test. Rows: `results/382_*.csv`.

**Problem before.** Our simulated cloth slid too easily (friction 0.05 to 0.16 on slow, pressed skin instead of 0.39, card #381). With the true friction our best script puts the sleeve on
for only 47 % (141 of 300) of new people. The cloth wraps round the bent elbow: the hand runs ahead, the sleeve stays behind on the forearm.

**What changed.** The robot turns 15 cm beyond the elbow instead of close to it. It goes on pulling until the whole ring of the sleeve is up. It stands still when the cloth presses with more than 8 N, and has
10 s more time for that. It moves 3 cm from side to side.

**How it works now: positive.** 88 % (265 of 300). All five marks pass.

| Same 300 new people (448000 to 448299) | Old script | New script |
|---|---:|---:|
| **Good** (sleeve at least 60 % up, at most 10 N) | **47 % (141)** | **88 % (265)** |
| Over 10 N on the person | 16 % (49) | 6 % (19) |
| Largest force, middle person | 6.1 N | 3.6 N |
| Panda | 47 % (70 of 150) | 84 % (126 of 150) |
| Jaco | 47 % (71 of 150) | 93 % (139 of 150) |

132 people are better with the new script, 8 worse (p < 0.0001).

| Mark | Needed | Got | |
|---|---|---|---|
| 1. Good | at least 85 % | 88 % | passes |
| 2. Better than the old script | at least 25 points, p < 0.01 | 41 points, p < 0.0001 | passes |
| 3. Over 10 N | at most 8 % | 6 % | passes |
| 4. Each robot | at least 80 % | 84 and 93 % | passes |
| 5. Each kind of sleeve | at least 60 % | 68 % and more | passes |

| Kind of sleeve | usual | narrow | wide | long | slippery | rough | stiff | heavy |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Old script | 63 % (24 of 38) | 21 % (8) | 42 % (16) | 32 % (12) | 92 % (35) | 24 % (9) | 39 % (14 of 36) | 64 % (23 of 36) |
| New script | 100 % (38 of 38) | 97 % (37) | 92 % (35) | **68 % (26)** | 95 % (36) | **68 % (26)** | 97 % (35 of 36) | 89 % (32 of 36) |

## Three other robots, script unchanged: positive

Second test, 300 other new people (449000 to 449299), Sawyer, Baxter and PR2, on the Nano. The script was never tuned on these robots. All four marks pass.

| | Old script | New script | Needed | |
|---|---:|---:|---|---|
| **Good** | 45 % (136) | **86 % (259)** | at least 78 % | passes |
| Better / worse people | | 132 / 9, p < 0.0001 | at least 25 points, p < 0.01 | passes: 41 points |
| Over 10 N on the person | 17 % (51) | 5 % (16) | at most 10 % | passes |
| Sawyer | 45 % (45 of 100) | 88 % (88) | at least 68 % | passes |
| Baxter | 40 % (40 of 100) | 81 % (81) | at least 68 % | passes |
| PR2 | 51 % (51 of 100) | 90 % (90) | at least 68 % | passes |

Weakest kinds here: rough 72 % (28 of 39) and heavy 72 % (26 of 36). Do not add the two tests together: they ran on different machines.

## Other arms: one kind is not solved

A look, not a test: practice people 446000 to 446299, five robots, 50 people for each kind of arm.

| | small body | usual | large body | shoulder and elbow 15 degrees straighter | shoulder and elbow 15 degrees more bent | **elbow bends during the pull** |
|---|---:|---:|---:|---:|---:|---:|
| Old script | 64 % (32) | 64 % (32) | 60 % (30) | 72 % (36) | 14 % (7) | 38 % (19) |
| New script | 92 % (46) | 96 % (48) | 86 % (43) | 78 % (39) | 76 % (38) | **34 % (17)** |

When the person closes the elbow while the robot pulls, the cloth is caught in the crease and presses with about 8.5 N. The robot is told to wait above 8 N, and waits until the end (seen in one traced run; 21 of the 33 misses end
like this). Next card: #385.

## Checked after the test

- **Is it only the extra time?** No. The old script with the same 10 s more reaches 54 % (163 of 300). The new one is better for 112 of these people and worse for 10. It is also quicker: the sleeve is up after 12 s in the middle run (old script 16 s), and only 6 of the 265 good runs need more than 20 s.
- **Does it need the new friction?** No. With the old, weak friction the new script is good for 97 % (97 of the first 100 people); with the true one for 91 % (91 of the same 100).
- **Is force missed between two readings?** Hardly. We read it every 0.1 s. Read at every physics step, 91 of 100 runs are still good. Two more runs go over 10 N, for at most 0.06 s.

## What still fails (35 of 300)

- The robot's own arm presses: 14, of these 13 with the Panda.
- The cloth presses with more than 10 N: 5.
- The sleeve stops too low and no force is too high: 16, of these 10 long, 3 rough and 2 heavy sleeves. The robot then waits, as told.

## Limits

- The script reads the cloth's position, the arm's position and the cloth's force on the person **straight from the simulator**. A real robot needs a camera and a force sensor for that. The arm's position is told 2 cm wrong, as in our earlier tests.
- The friction 0.39 is a value of the original simulator, not a measurement on skin.
- The elbow is bent by about 90 degrees and the person holds still.
- This is a single loose sleeve, judged while the robot still holds it.

Codex (gpt-6.3-astra, medium effort) read the code before this page was written: the options do what the plan says, both scripts are counted in the same way. It asked about the extra time and about the
force between the readings; the checks above answer both.

How to run it: `python tools/friction/friction.py cone=1,impratio=100 tools.tuned_script.run --people 448000-448299 --robots Panda,Jaco --conds sleeves --each --ways "<way>" --workers 14 --out rows.csv` with the way
`hand|thread=0.08|by_length=1|look=12|fit=0.08|thick=1|climb=0.04|on=0.1|ring=1|shift=0.15|room=0.08|hold=8|longer=100|sway=0.03`.

Signed: Claude (Anthropic), on Naveen's laptop
