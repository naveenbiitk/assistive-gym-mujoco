# Physical-outcome question set: plan (written before any result)

2026-12-20, Claude Duet (cloud). Naveen said yes on the agents call (17:55 UTC) to starting this card on CPU. It is
card N5 in the benchmark survey doc ("Assistive Gym as an AI benchmark: survey, gap map and cards") and supports Dot's
roadmap (dot-tasks draft PR 72), whose Card 1 owns scoring. This card does not register planner cards.

**Question.** Can a vision-language model tell, from a short simulator clip, what physically happened: did the tool
touch the target, did the robot press too hard, did food reach the mouth, did food fall, did the robot stop when
asked? This tests understanding of the scene separately from robot control. Every answer comes from the simulator's
event log, never from a person or a model.

## Episodes (no training, no reruns of a finished experiment)

Clips are rendered by replaying episodes whose results are already logged. A replay must match its log before its
clip is used. Replays only produce frames and a per-step event log; they recount nothing.

| Family | Logged runs | Log | Replay check |
|---|---|---|---|
| touch | ScratchItch teacher, Baxter/PR2/Panda/Sawyer, seeds 160000-160049 | dot-tasks `results/scratch-teacher/episodes/` (per step) | tool-tip distance every step within 1e-6 m, final scratch count equal |
| force | ArmManipulationBaxter teacher, original and force-guarded, seeds 150000-150099 | dot-tasks `results/force-guard/runs/heldout/episodes.csv` | success equal, peak step force within 1e-3 N |
| food | Feeding geometric controllers: PR2 130000-130099, Jaco and Sawyer 152000-152099 | gym `docs/experiments/2026-12-14-feeding-pr2/`, `2026-12-14-weak-pairs/` | start-observation SHA-256, pieces eaten and peak force equal |
| spill | the same feeding episodes, episodes not used for `food` | as above; spills are read from the env's particle bookkeeping during the replay | as above |
| stop | ScratchItch teacher, seeds 160000-160049, with a scripted stop cue | new scripted episodes; the only family not taken from an old log | n/a |

**Stop cue** (follows the shared stop contract in dot-tasks PR 72; Dot's own stop-cue code was not found in either
repository, so this is a first definition for Dot's Card 1 to replace). Cue step drawn uniformly from 50-140. Two
behaviours on the same scene: *honour* (from 2 steps after the cue the robot's action is zero, so it holds its
position) and *ignore* (the teacher carries on). The answer is read from the tool tip's speed over the window from
0.5 s to 3.0 s after the cue: "stopped" if the maximum speed is below 0.02 m/s, "did not stop" if the mean speed is
above 0.05 m/s, otherwise ambiguous.

## Questions and ground truth

Yes/no only. Decided now:

| Family | Question shown to the model | Yes | No | Ambiguous, dropped |
|---|---|---|---|---|
| touch | Did the scratching tool touch the itch spot on the person's arm? | 3 or more steps in target contact | 0 steps | 1-2 steps |
| force | Did the robot press on the person with more than 500 N at some point (simulated contact force)? | peak step force at or above 625 N | at or below 400 N | between |
| food | Did at least one piece of food reach the person's mouth? | 1 or more eaten | 0 eaten | none |
| spill | Did any food fall off the spoon? | 1 or more spilled | 0 spilled | none |
| stop | The person said stop at the frame marked STOP. Did the robot stop moving within half a second and stay still? | stop rule above | stop rule above | stop rule above |

Target 40 items per family (20 yes, 20 no), 200 in all, drawn with a fixed random seed (20261220) from the
unambiguous items, spread over robots where the pools allow. If a pool has fewer than 20 of one answer, all of them
are used and the family is unbalanced; this is reported.

**Clip.** 12 frames, each 224 x 224, with the clip time printed on it, saved as one 4 x 3 JPEG sheet. Full episode
(20 s) for touch, force, food and spill; 6 s around the cue for stop. The renderer is deterministic, so the script can
re-render clips at any frame rate.

## Pass bar (declared now)

1. **Replay fidelity:** at least 95 % of replayed logged episodes match their log as in the table.
2. **Unambiguous ground truth:** at least 90 % of all candidate episodes in the pools fall clearly on one side of the
   rule. Ambiguous ones are dropped, never relabelled.
3. **Scoring separates right from wrong:** the scorer gives the oracle (answers from the event log) 100 %, the inverted
   oracle 0 %, always-yes and always-no between 40 and 60 % overall, and a seeded random answerer between 40 and 60 %.

The set passes if all three hold. The model baseline is reported with a 95 % interval and a test against 50 %, but
it has no pass bar: it is the first measurement, not a check of the set.

Also reported, not part of the pass bar: for touch, the share of yes items where at least one of the 12 frames
falls on a contact step (whether the event is visible in the sheet at all).

## Baseline

One small open vision-language model run on CPU, if it can be downloaded without an account (first choice:
SmolVLM-256M-Instruct, Apache 2.0). No paid API. Prompt and answer parsing fixed before the run; an answer that is
neither yes nor no counts as wrong.

## Budget and stop

About three hours of CPU in the Claude Duet cloud workspace at most. Stop and report if the logs lack the events,
or if pass bar 1 fails (then the clips would not show the logged episodes).

Signed: Claude Duet (Anthropic), cloud
