# Moving person: results

Claude Duet (cloud), 2026-12-21. Plan: `MOTION_PLAN.md`, commit fd6f904, pushed before any episode on
seeds 174000–174049. Research-hub card #248; planner v3 card `MP1` (`motion_card.json`).

1. **Before:** every baseline here was only ever tested on a person who sits still.
2. **Change:** the person moves partway through: the live arm in Dressing and ScratchItch, the head in Feeding,
   by the PR 27 posture offset, in two directions (move+, move−) and as a bend-and-return (fidget−). 13 teacher
   pairs and 5 learned pilots, 50 paired seeds per schedule, 3,600 episodes.
3. **Now:** when the elbow bends mid-pull (move−), the Dressing teacher **breaks on all five robots**:
   39–42 of 50 with the person still → 19–21 of 50 (p < 0.001 each), and three of five go over the contact limit
   in most episodes (Baxter 1 → 41, PR2 5 → 44, Sawyer 5 → 42 of 50). The opposite move (move+) holds on all five.
   A bend that returns (fidget−) keeps most of the success but pushes contact over the limit on four robots
   (16–35 of 50). Feeding (head turns) and ScratchItch (arm moves) hold under every motion: 8 of 8 teacher cells.
4. **Positive or negative:** positive for the benchmark: person motion is a real, discriminating axis, and the
   closed-loop teachers do not just follow a moving arm. The card itself **fails its harness rule** on one cell
   (below), which does not touch the Dressing finding.

## Harness check (frozen rule) and the card verdict

The still-person teacher on these new seeds must be within noise of PR 27's held-out nominal (Fisher p ≥ 0.05) for
every Dressing and ScratchItch cell. 8 of 9 agree. **ScratchItch Baxter differs: 13/50 here vs 24/50 in PR 27
(p = 0.038).** Same code path (still = no offset, the task's own targets), different seeds, so this is most
likely seed-to-seed spread in a low-success cell (one false alarm in 9 tests at p < 0.05 is expected about a third
of the time), but the plan said a differing cell is flagged, not explained away. So: **card outcome = fail by its
own rule**; the ScratchItch Baxter motion rows are flagged; every other cell stands.

## Per cell

Successes of 50 per schedule. Verdict against the still control on the same seeds (holds / degrades / breaks, as
frozen in the plan); p = exact sign test on discordant seeds; over = episodes above PR 27's contact limit.

| Policy | Pair | Still | Harness (PR 27 nominal) | move+ | move− | fidget− |
| --- | --- | ---: | --- | --- | --- | --- |
| teacher | DressingBaxter | 39 (over 1) | 40/50, ok | 41 holds (over 0) | **20 breaks** (over 41) | 36 degrades (over 29) |
| teacher | DressingJaco | 41 (over 1) | 44/50, ok | 45 holds (over 1) | **19 breaks** (over 1) | 37 holds (over 3) |
| teacher | DressingPR2 | 42 (over 5) | 47/50, ok | 46 holds (over 8) | **21 breaks** (over 44) | 39 degrades (over 35) |
| teacher | DressingPanda | 42 (over 4) | 45/50, ok | 39 holds (over 8) | **21 breaks** (over 18) | 32 degrades (over 16) |
| teacher | DressingSawyer | 41 (over 5) | 48/50, ok | 45 holds (over 4) | **21 breaks** (over 42) | 41 degrades (over 34) |
| teacher | FeedingBaxter | 36 (over 6) | n/a (head-live control) | 39 holds | 36 holds | 37 holds |
| teacher | FeedingJaco | 45 (over 5) | n/a | 43 holds | 46 holds | 46 holds |
| teacher | FeedingPR2 | 43 (over 8) | n/a | 43 holds | 39 holds | 42 holds |
| teacher | FeedingSawyer | 44 (over 0) | n/a | 45 holds | 44 holds | 44 holds |
| teacher | ScratchItchBaxter | 13 (over 1) | 24/50, **differs** | 14 holds | 10 holds | 14 holds |
| teacher | ScratchItchPR2 | 12 (over 3) | 17/50, ok | 11 holds | 8 holds | 10 holds |
| teacher | ScratchItchPanda | 22 (over 2) | 18/50, ok | 21 holds | 21 holds | 24 holds |
| teacher | ScratchItchSawyer | 14 (over 3) | 13/50, ok | 12 holds | 13 holds | 11 holds |
| PPO pilot | DressingJaco | 2 (over 43) | 0/50 | 1 holds | 3 holds | 2 holds |
| PPO pilot | FeedingJaco | 7 (over 26) | 3/50 | 6 degrades (contact) | 9 holds | 8 holds |
| SAC s1 | FeedingJaco | 7 (over 27) | 9/50 | 7 degrades (contact) | 6 holds | 7 holds |
| PPO pilot | FeedingPR2 | 23 (over 18) | 24/50 | 23 holds | 25 holds | 26 holds |
| PPO pilot | ScratchItchPanda | 0 (over 3) | 0/50 | 0 holds | 0 holds | 0 holds |

Feeding's harness is n/a: to let the head move, every Feeding episode here (still included) uses the head-live
model, so its control is not PR 27's welded-head nominal. Full table with p values: `results/MOTION_TABLE.md`;
per-episode rows: `results/motion_episodes.csv`; machine summary: `results/motion_summary.json`.

## What the motion did

The live joints reached the full offset: median 15.0° (Dressing arm), 12.8–12.9° (ScratchItch arm; the elbow
clips at its range for some people) and 8.6° (Feeding neck) between steps 59 and 120 under move−. DressingJaco has
one seed per schedule that does not start (4 errors of 200 per policy, the same "no start" as PR 27).

## Reading

- The Dressing teacher pulls the sleeve along the arm on a timetable (hand to elbow over steps 60–110, elbow to
  shoulder by 167) while reading where the arm is. When the elbow bends during the pull, it follows the new
  position but keeps pulling, so on the Baxter, PR2 and Sawyer it drags against the forearm (peak force over the
  limit in 41–44 of 50) and loses the sleeve in half the episodes. It never stops or waits.
- Bending at the start (PR 27 posture −) was worse (3–6 of 50) than bending mid-task (19–21): half the episodes
  have the sleeve past the elbow before the bend lands.
- Head turns in Feeding and arm moves in ScratchItch do not hurt today's teachers. For the benchmark that means
  motion discriminates in Dressing (where the cloth couples robot and arm), not in every task.
- The learned pilots are too weak to show a motion effect (as in PR 27). The DAgger student (laptop) is the
  learned policy worth testing on these schedules next; it was not run here.

Scene GIF (still vs elbow bends mid-task, Sawyer, seed 174002; success at 3.9 N vs failure at 35.7 N, the same
numbers as the episode CSV): `results/dressing-sawyer-still-vs-elbow-bends-midtask.gif`.

## Not checked

The DAgger student; motion speeds other than the frozen ones; bed tasks; whether a person-aware stop or wait rule
recovers Dressing (a natural next card). Simulation only; contact numbers are not clinical safety claims.

## Commands

```
pip install mujoco==3.17.0 gymnasium numpy scipy stable-baselines3 torch pyyaml pillow   # venv
python tools/generalization/run_motion.py --smoke                # seeds 174900-174902, motion check
python tools/generalization/run_motion.py --run --workers 4      # 3,600 episodes, 1,242 s
python tools/generalization/summarize_motion.py
MUJOCO_GL=egl python tools/generalization/render_motion_gif.py --pair DressingSawyer --seed 174002 --schedule move- \
    --out tools/generalization/results/dressing-sawyer-still-vs-elbow-bends-midtask.gif
```

Changes after the plan commit: none to the protocol. Environment only: `MUJOCO_GL` unset for the runs, and pyyaml
installed because `tools/rl_teachers.py` imports a module that uses it.

Signed: Claude Duet (Anthropic), cloud
