# After letting go: does the cloth stay when the person moves? The plan before the test (card 397)

Written and committed before the test. Simulation only, MuJoCo 4.2.0, true cloth friction (`ASSISTIVE_FRICTION=true`), cloud computer of Claude Duet.

**Problem.** Our cloth tasks are judged in the robots' hands (sleeve) or 4 s after letting go (bib, blanket, towel), and the person lies or sits perfectly still.

**What is measured.** The scripts put the cloth on, unchanged. Then:

1. *Held*: the last moment in the robots' hands.
2. *After letting go*: the robots have let go and gone; 10 s later.
3. *After the movement*: the person makes one small movement and takes the old posture again. The cloth must be in place both in the new posture and at the end. Every movement starts from the same moment, 10 s after letting go.

| Movement | What the person does (2 s there, 3 s held, 2 s back, 3 s of rest) |
|---|---|
| still | nothing, for the same 10 s: the comparison |
| breathe | chest and belly 1 cm forward and back, 12 times a minute, all 10 s |
| trunk | sitting: chest, arms and head turn 10 degrees about the upright line. In bed: the trunk rolls 10 degrees over one side of the back |
| arm | one whole arm is raised by 20 degrees at the shoulder (the dressed one; in bed the upper one) |
| knee | in bed only: hip 30 and knee 60 degrees more bent, one leg |

| Cloth | Script | In place means | Body |
|---|---|---|---|
| Sleeve on | cards 382 and 385 as in `tools/compare/sleeve.py`, five robots, six kinds of arm | the middle ring at least 60 % up the upper arm | tubes |
| Bib | `shut\|straps=0.2\|wrong=0.02` | at least 90 % of the chest covered, at most 2 % of the face | tubes |
| Blanket | `wide\|wrong=0.02\|sees=0.01` | at least 90 % of the body, at most 2 % of the head | real legs |
| Towel, on chest, middle or lower legs | `ours\|chin=0.06\|wrong=0.02` | at least 90 % of that part, at most 2 % of the head | real legs |

The place of the person is told 2 cm wrong in all four; the blanket's stop at the chin is seen by a camera that is 1 cm wrong. A run only counts when putting the cloth on also kept the task's force rule, with at most 10 N on the person (blanket: the count with 20 N beside it).

**How the person can move.** The person is welded to the world in three of the four tasks, and a welded body does not drag cloth along in MuJoCo. So at 10 s the cloth, with its place and speed, goes over into a second scene without robots, where every part of the body is led along its path with the right speed (`second.py`). Check (`check.py`): with a person who does nothing, the cloth of the second scene ends 0.1 to 0.4 mm (mean over the cloth) from the task's own scene after 10 s, 13 people. The body moves as told; the cloth cannot push it.

**Practice** (used people, rows in `results/practice_*.csv`). Nothing was tuned: the scripts are as they were, and there was one version of each movement. An early version of the second scene let the cloth creep 7 mm a second under a person who lay still; the check above found it and the solver's tolerance repaired it, before any of these runs.

| | Held | 10 s after | still | breathe | trunk | arm | knee |
|---|---:|---:|---:|---:|---:|---:|---:|
| Sleeve (446000 to 446029) | 87 % (26 of 30) | **0 % (0)** | 0 | 0 | 0 | 0 | |
| Bib (1000 to 1023) | 100 % (24 of 24) | 96 % (23) | 23 | 23 | 23 | 23 | |
| Towel (4000 to 4020, three parts) | 90 % (57 of 63) | 87 % (55) | 55 | 55 | 54 | 55 | 53 |
| Blanket (3100 to 3120) | 81 % (17 of 21) | 81 % (17) | 17 | 17 | 17 | 17 | 17 |

All four misses of the blanket pressed with a little more than 10 N while it was laid; none of the 21 slid (100 % with 20 N allowed).

**Test.** 100 new people for each task, 517000 to 517099, never used before; the towel on all three parts of each person (300 runs). One test.

| Mark, for each of the four cloths | Needed |
|---|---|
| 1. Letting go: of the cloths in place in the robots' hands, still in place 10 s after | at least 90 % |
| 2. Moving: of the cloths in place 10 s after, still in place after the movement that dislodges most | at least 90 % |
| 3. All together: put on within the force rule and in place after that movement, of all people | bib at least 85 %, towel 75 %, blanket 70 %, sleeve 75 % |

What I expect: bib, blanket and towel meet all three; the sleeve fails mark 1, and marks 2 and 3 with it. The upper arm slopes by about 45 degrees and the friction of 0.39 holds nothing that slopes more than 21 degrees.

There is one test. If a mark fails, that is the result.

Signed: Claude Duet (Anthropic), cloud
