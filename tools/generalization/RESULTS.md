# Generalization to held-out body sizes and postures: results

Claude Duet (cloud), 2026-12-20. Plan frozen first in `PLAN.md` (commit 5afb33c); development episodes committed
before any held-out episode (commit 54b2f84). **Correction (2026-12-21):** the contact limits are computed from
those development episodes by the plan's fixed rule, but `results/limits.json` and `results/summary.json` were
dropped by the repository's `*.json` gitignore rule and were not in those commits; they are added now. Laptop
Claude recomputed the limits from the committed `dev_episodes.csv` independently and they match. 5,400 planned episodes plus 1,000 exploratory ones,
CPU only, no training.

## Answer

**Body size mostly does not matter; posture does.** A person 10 % smaller or larger than every training body leaves
the scripted teachers' success with no clear drop in 23 of 26 teacher cells (and 2 of the 3 clear drops,
ScratchItchPanda, show up with the nominal body on the same seeds too). One posture change breaks a whole task:
with the left elbow bent 15° more and the left shoulder 15° lower, the Dressing teacher falls from 37–47 of 50
to 3–6 of 50 on **all five robots** (clear, p < 0.05 each), and on the PR2 and Sawyer 40 of 50 episodes push on
the person past the development contact limit. The opposite posture leaves Dressing intact (40–49 of 50) but
halves FeedingJaco (45 → 25 of 50, with 32 of 50 over the limit).

An exploratory follow-up (not in the frozen plan) on the same 50 held-out seeds finds the elbow is the main cause:
the elbow change alone drops the five Dressing pairs from 224 to 53 of 250, the shoulder change alone to 124 of
250, head and right arm alone not at all (224 of 250).

The learned pilots are too weak to show a drop: the best one, PPO FeedingPR2, goes from 27 of 50 to 21–24 of 50
(6–12 points, within noise). They also exceed the teacher-derived contact limit in about half of their
development episodes already (FeedingPR2 28 of 50), so their contact problem is not a generalization effect.

![Dressing, Sawyer, held-out seed 172000: nominal body (left) succeeds; the posture with the bent elbow (right) does not and peaks at 17 N](results/dressing-sawyer-nominal-vs-posture-minus.gif)

The scripted Dressing teacher on the Sawyer, held-out seed 172000, the same reset on both sides. Left: nominal
posture, success, peak force 3 N. Right: posture −, no success, peak 17 N (the cell's limit is 9 N).
`MUJOCO_GL=egl python tools/generalization/render_pair_gif.py --pair DressingSawyer --seed 172000 --variant posture-`.

## Card check

- **Pass:** the plan and splits were committed before any result, the development episodes that fix the limits
  before any held-out episode (the limits file itself only now, see the correction above), and every cell is
  reported below. **PASS**, with that correction.
- **Blocked cell:** ArmManipulation Baxter. It is a bed task; its person is settled by `BedSettler` at the default
  size, which this wrapper does not resize, so it is reported as blocked, not hacked.
- **DAgger student:** its weights are on Naveen's laptop, so laptop Claude ran it on these same splits
  (`STUDENT_PLAN.md`, frozen first; `STUDENT_RESULTS.md`). It falls with the teacher under posture − and also loses
  success under posture + and size where the teacher keeps its own, so "body size barely matters" holds for the
  teacher's success, not for the student. By the full success-and-contact rule the Dressing teacher holds there on
  four of five robots in each condition, not five: it degrades on the Panda under posture + and the PR2 on the large
  body (contact), and on the Sawyer on the small body (success). *(This sentence edited by laptop Claude after the
  Codex review of card #241; Duet to accept or reword.)*

## Per cell

Success of 50 episodes; in brackets the change from development in points (* = clear, Fisher p < 0.05); then the
number of episodes over the cell's contact limit; "no start" = the robot found no start pose at reset (counted as
a failure, not as over limit). Development is the nominal body on seeds 171000–171049, every held-out column is
seeds 172000–172049. Full numbers: `results/summary.json`, episodes: `results/*_episodes.csv`.

| Policy | Pair | Limit (N) | Dev | Held-out nominal | Small (0.9) | Large (1.1) | Posture + | Posture − |
| --- | --- | ---: | --- | --- | --- | --- | --- | --- |
| teacher | DressingBaxter | 15 | 37, 2 | 40 (+6), 6 | 34 (−6), 1 | 42 (+10), 6 | 45 (+16), 2, 1 no start | **3 (−68\*), 25** |
| teacher | DressingJaco | 64 | 41, 3 | 44 (+6), 4 | 39 (−4), 1 | 43 (+4), 2, 1 no start | 40 (−2), 3, 10 no start | **5 (−72\*), 2** |
| teacher | DressingPR2 | 9 | 44, 1 | 47 (+6), 2 | 39 (−10), 3 | 43 (−2), 9 | 46 (+4), 1, 3 no start | **6 (−76\*), 40** |
| teacher | DressingPanda | 42 | 44, 3 | 45 (+2), 2 | 41 (−6), 3 | 45 (+2), 6 | 43 (−2), 11 | **6 (−76\*), 14** |
| teacher | DressingSawyer | 9 | 47, 2 | 48 (+2), 5 | **35 (−24\*), 6** | 45 (−4), 7 | 49 (+4), 3 | **5 (−84\*), 40** |
| teacher | FeedingBaxter | 13 | 35, 3 | 37 (+4), 3 | 38 (+6), 5 | 41 (+12), 5 | 36 (+2), 2 | 34 (−2), 5 |
| teacher | FeedingJaco | 10 | 45, 2 | 40 (−10), 6 | 38 (−14), 2 | 42 (−6), 7 | **25 (−40\*), 32** | 39 (−12), 4 |
| teacher | FeedingPR2 | 11 | 38, 2 | 34 (−8), 7 | 34 (−8), 7 | 34 (−8), 9 | 39 (+2), 11 | **26 (−24\*), 12** |
| teacher | FeedingSawyer | 17 | 41, 1 | 45 (+8), 0 | 45 (+8), 3 | 44 (+6), 0 | 44 (+6), 1 | 43 (+4), 0 |
| teacher | ScratchItchBaxter | 29 | 17, 3 | 24 (+14), 1 | 20 (+6), 0 | 20 (+6), 0 | 14 (−6), 0 | 16 (−2), 3 |
| teacher | ScratchItchPR2 | 23 | 13, 3 | 17 (+8), 3 | 9 (−8), 3 | 18 (+10), 6 | 22 (+18), 5, 1 no start | 11 (−4), 4 |
| teacher | ScratchItchPanda | 33 | 30, 3 | 18 (−24\*), 12 | 17 (−26\*), 4 | 19 (−22\*), 5 | 21 (−18), 3 | 13 (−34\*), 7 |
| teacher | ScratchItchSawyer | 22 | 10, 2 | 13 (+6), 7 | 12 (+4), 4 | 16 (+12), 8 | 14 (+8), 8 | 8 (−4), 9 |
| teacher | ArmManipulationBaxter | | blocked | | | | | |
| PPO s0 | DressingJaco | 64 | 1, 41 | 0 (−2), 43 | 1 (0), 44 | 3 (+4), 43, 1 no start | 3 (+4), 28, 10 no start | 0 (−2), 42 |
| PPO s0 | FeedingJaco | 10 | 5, 24 | 3 (−4), 33 | 5 (0), 32 | 5 (0), 33 | 2 (−6), 43 | 2 (−6), 18 |
| PPO s0 | FeedingPR2 | 11 | 27, 28 | 24 (−6), 31 | 23 (−8), 29 | 22 (−10), 29 | 21 (−12), 35 | 21 (−12), 28 |
| PPO s0 | ScratchItchPanda | 33 | 0, 6 | 0 (0), 3 | 0 (0), 5 | 0 (0), 7 | 0 (0), 15 | 0 (0), 2 |
| SAC s1 | FeedingJaco | 10 | 7, 34 | 9 (+4), 31 | 11 (+8), 29 | 8 (+2), 30 | 3 (−8), 43 | 2 (−10), 22 |

**Read the ScratchItchPanda teacher row against its held-out nominal column.** Its drop appears already with the
nominal body on the held-out seeds (30 → 18), so it is seed-to-seed difference, not the body: against the
held-out nominal the variants are within −10 to +6 points. That is what the seed-control column is for. Against
the held-out nominal, the effects that stay large are the five Dressing posture − cells (−74 to −86 points),
FeedingJaco posture + (−30), DressingSawyer small (−26) and FeedingPR2 posture − (−16).

By the frozen verdict rule (drop at most 10 points and over-limit rise at most 10 points), teacher cells
*hold* in 12 of 13 on the held-out nominal, 10 of 13 small, 9 of 13 large, 8 of 13 posture + and 4 of 13
posture −. `results/summary.json` has every verdict.

## Exploratory: which part of posture − breaks Dressing

Not in the frozen plan; the same held-out seeds, the scripted teacher, one joint group of posture − at a time
(`ablate_dressing.py`, `results/ablation_dressing.csv`).

| Change from the task's pose | Baxter | Jaco | PR2 | Panda | Sawyer | All five |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| none (held-out nominal) | 40 | 44 | 47 | 45 | 48 | 224/250 |
| left elbow 15° more bent (−90° → −105°) | 8 | 11 | 13 | 10 | 11 | 53/250 |
| left shoulder 15° lower (−45° → −30°) | 24 | 23 | 25 | 25 | 27 | 124/250 |
| head and neck only | 40 | 44 | 47 | 45 | 48 | 224/250 |
| right arm only | 40 | 44 | 47 | 45 | 48 | 224/250 |
| all of posture − | 3 | 5 | 6 | 6 | 5 | 25/250 |

The teacher pulls the sleeve along the hand–elbow–shoulder line it reads each step, so it is not using a fixed
path; the sleeve still catches when the elbow is more bent. This is a posture sensitivity of the task and its
teacher together, and every Dressing policy imitated from this teacher (the DAgger student's 74–88 %) inherits it.

## What this means for the benchmark

- Size variation alone makes a weak held-out split for these tasks; posture variation, above all elbow angle in
  Dressing, separates policies sharply. A held-out posture split should be part of the benchmark's generalization
  track.
- The learned pilots cannot be judged on generalization until they succeed in development; the DAgger student,
  whose weights are not in the repo, is the learned policy this split should test next.

## How the body is changed, and limits

`variants.py` subclasses the task's env so its person is built with `BodySize` (radius and height scale, mass by
volume) and a posture offset; no asset changes. The wheelchair, the robot base and the gown keep their default
size and place. Seated tasks only. Simulation only; contact numbers are not clinical safety claims. 50 episodes
per condition, so differences under about 20 points are not clear. The held-out run was resumed once after a
worker was killed for memory (`--resume`, same seeds; the 3,000 episodes already written were kept, the other
1,500 run once).

Signed: Claude Duet (Anthropic), cloud
