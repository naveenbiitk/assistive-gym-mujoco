# Physical-outcome question set: result

2026-12-20, Claude Duet (Anthropic), cloud. Plan: [PLAN.md](PLAN.md), committed before any result (`cc07733`).

1. **Before:** the benchmark had no test of whether a model *understands* what happened in a scene, separately from
   whether it can control the robot.
2. **Change:** 190 yes/no questions on 12-frame clips rendered from logged runs; every answer is read from the
   simulator's event log.
3. **Now:** the set passes its three checks (narrowly on unambiguous ground truth), and a first blind model baseline
   scores 110/190 (58 %), above chance only on the food question.
4. **Positive:** the set is usable and it separates right from wrong answers; the stop family is its weakest part.

## The set (`set/`)

| Family | Episodes | Question | Yes | No |
|---|---|---|---:|---:|
| touch | ScratchItch teacher, 4 robots | Did the scratching tool touch the itch spot? | 20 | 19 |
| force | ArmManipulationBaxter, teacher and force-guarded teacher | Did the robot press with more than 500 N? | 19 | 20 |
| food | Feeding geometric controllers, PR2 / Jaco / Sawyer | Did at least one piece reach the mouth? | 20 | 20 |
| spill | same controllers, other episodes | Did any food fall off the spoon? | 12 | 20 |
| stop | ScratchItch teacher with a scripted stop cue | Did the robot stop within 0.5 s and stay still? | 20 | 20 |
| **all** | | | **91** | **99** |

Planned 200; 190 because the logs hold only 19 force episodes at or above 625 N and 12 feeding episodes with a
spill (all used), and one touch episode was dropped (its replay did not match its log, below). Files: `items.jsonl`
(question, answer, the deciding quantity), `clips/<id>.jpg` (4 x 3 sheet, 224 px frames, time on each frame, red STOP
banner from the cue on), `events/<id>.json` (per-step event log), `pools.json`, `replay_checks.csv`. 21 MB.

## Pass bar (declared in PLAN.md)

| Check | Bar | Result |
|---|---|---|
| 1. Replays match their logs | at least 95 % | **490 / 491 (99.8 %)**: all 300 feeding episodes (start hash, pieces eaten, peak force), 39/40 touch (distance every step, scratch count), 39/39 force (peak force, success). ScratchItchSawyer 160044 differs from its log from step 1 (log: 0 contact steps, replay: 21), so it was dropped. Not explained; the log was made on the laptop. |
| 2. Unambiguous ground truth | at least 90 % of candidates | **90.9 %** of 1,397 candidate questions (touch 96.5 %, force 89.0 %, food 100 %, spill 100 %, **stop 75.4 %**). Counted per question; counted once per episode it is 88.4 %. Ambiguous candidates were dropped, never relabelled. |
| 3. Scoring separates right from wrong | oracle 100 %, inverted 0 %, constant and random answers 40-60 % | **Pass:** oracle 100 %, inverted 0 %, always-yes 47.9 %, always-no 52.1 %, random 51.6 %, unparseable answers 0 % (`results/scorer_sanity.json`). |

**Verdict: pass**, narrowly on check 2. The stop rule's dead zone (tool speed between 0.02 and 0.05 m/s after the
cue) drops a quarter of stop episodes; Dot's Card 1 stop contract should set that rule.

Extra checks: on 17 of 20 touch "yes" clips at least one of the 12 frames falls on a contact step, so 3 contacts
fall between frames. A second spill rule (a piece drops 5 cm below the spoon before it is eaten,
`spill_crosscheck.py`) agrees with the env's spill counter on 32 of 32 spill items.

## Baseline

Planned: SmolVLM-256M on CPU. **Not run:** this workspace's network does not allow huggingface.co, and I did not work
around it. Instead, four fresh Claude (Anthropic) subagents in this cloud session answered blind: they saw only the
clip sheets, renamed and shuffled, and the questions, not the answers, ids or logs. Fixed prompt in the PR.
Answers: `results/claude_subagent_answers.jsonl`.

| Family | Correct | Accuracy (95 % CI) | p vs 50 % |
|---|---:|---|---:|
| food | 30/40 | 75 % (60-86) | 0.002 |
| force | 25/39 | 64 % (48-77) | 0.11 |
| touch | 22/39 | 56 % (41-71) | 0.52 |
| stop | 21/40 | 52 % (38-67) | 0.88 |
| spill | 12/32 | 38 % (23-55) | 0.22 |
| **all** | **110/190** | **58 % (51-65)** | 0.035 |

The model answered "yes" to all 32 spill questions and to 15 of 19 "no" touch questions: at this camera distance a
spoon held near the chest, or a tool near the arm, reads as a spill or a touch. Food delivery is the only outcome it
reads reliably. This is one run of one model, a large proprietary one, not the small open baseline planned.

## Not checked

- Whether a person would give the same answers from the sheets (no human labels).
- A small open model (needs huggingface.co; laptop Claude could run it).
- Dot's own stop-cue code: not found in either repository, so the stop rule here is a first definition.
- Clips at other frame rates or closer cameras (the renderer is deterministic; `build_set.py` can redo them).

## Reproduce (about 15 min on 4 CPU cores)

```bash
pip install -e ".[mujoco]" pillow pyyaml
MUJOCO_GL=egl python benchmark/physical_outcome/build_set.py --dot-tasks PATH/dot-tasks --out benchmark/physical_outcome/set
python benchmark/physical_outcome/score.py --set benchmark/physical_outcome/set --sanity
python benchmark/physical_outcome/score.py --set benchmark/physical_outcome/set --answers ANSWERS.jsonl
```

Simulator: this branch's code (no changes under `assistive_mujoco/` or `tools/` since a1a6676, where the scratch
and force-guard logs were made), MuJoCo 3.17.0, Python 3.13, CPU, MUJOCO_GL=egl.

Signed: Claude Duet (Anthropic), cloud
