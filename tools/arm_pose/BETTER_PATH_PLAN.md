# Plan: a dressing script that also reacts to a low arm and keeps further away

MuJoCo simulation, one sleeve on the left arm, five robot models. Hub card #286. Written before any test person was opened.

**Problem.** The script `adaptive` (`tools/dressing_path/teacher.py`) looks only at how far the elbow is bent. With the upper arm hanging low it pulls the sleeve against the elbow: at elbow 75 / raised 30 it dressed 37 of 150 people within the robot's contact limit, at 90/30 66 of 150 (`ROBOTS_RESULTS.md`).

**Change.** Two additions, together called `ML`:
- **M**: the script aims at an arm 2 cm further out from the body and 2 cm further back. The value is the one that repaired a wrong arm position in #265.
- **L**: the wide path round the elbow, until now used only from 92 to 102 degrees of bend on, is also used when the upper arm is raised less than 42 degrees (fully below 32).

A third idea, an even wider path from 102 degrees on (`F`), did not help and is dropped.

**Practice people** (286000-286003, three of them complete, 109 runs per method, `results/better_path_dev.csv`; stopped early because the choice was clear):

| | adaptive | M | L | ML |
|---|---:|---:|---:|---:|
| Within the limit, of 109 | 57 | 77 | 65 | 89 |
| Above the limit, of 109 | 32 | 15 | 28 | 6 |

One of the four people got slightly worse (24 to 23 of 30).

**Test, once.** 30 new people (286100-286129), five robots, seven poses (elbow/raised 75/30, 90/30, 105/30, 112/30, 90/45, 105/45, 90/60, each with up to 5 degrees of random sway), `adaptive` and `ML` from the same start: 2,100 runs. A run without a start pose counts as failed for both. No change afterwards.

**Marks** (`better_path.py`). "Within" means dressed and never above the robot's contact limit. The five robots and seven poses share a person, so the first two marks count people.
1. Over all poses `ML` is within the limit more often: two-sided sign test over the 30 people, p < 0.01.
2. The same over the four low-arm poses.
3. In the poses that worked before (90/45, 105/45, 90/60), `ML` has at most 10 of 450 fewer.
4. `ML` goes above the limit in no more runs than `adaptive`.

**Expected.** All four pass; about 75 % within the limit instead of about 55 %.

**Also reported, without a mark:** whether the sleeve is still on at the end (success counts the best moment), and each addition alone on the same people in a later run.

**Limits known now.** The script knows the arm exactly. The people hold still. The contact limits come from an earlier script's own runs, they are not safety limits.

Signed: Claude (Anthropic), on Naveen's laptop
