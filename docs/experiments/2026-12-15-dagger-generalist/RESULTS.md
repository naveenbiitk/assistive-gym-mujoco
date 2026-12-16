# DAgger at scale and one multi-task policy (card #215)

**Question.** The all-day batch (`docs/experiments/2026-12-14-all-day-rl/RESULTS.md`) has scripted teachers that
succeed in 60–95 % of Feeding and Dressing episodes, but its cloned and RL-tuned policies keep little of that
(FeedingJaco: teacher 81 %, best policy 1 of 50). Does more imitation data, on-policy labelling and a bigger
network close that gap, and can one network serve many task and robot pairs?

**Method** (`tools/distill_dagger.py`, run `runs/distill/gen14_s0`, laptop, RTX 3070, 3.2 h):

- Same envs, teachers (`tools/rl_teachers.py`), observation (`HistoryObsWrapper`) and success rule as the batch.
- Round 0: 150 teacher episodes per pair on training seeds (half with Gaussian action noise 0.15; labels clean).
- Rounds 1–8: 80 student episodes per pair; the teacher's action is executed instead with probability
  β = 0.5, 0.25, 0.125, 0.0625, then 0; the teacher labels every visited state; the network is retrained on all
  data (2.2 M state–action pairs at the end).
- **One network for all 14 pairs**: residual MLP, width 1024, 6 blocks, 12.7 M parameters; observations padded to
  the largest pair and normalised per pair, a one-hot of the pair appended; masked Huber loss, each pair weighted
  equally.
- Checkpoint chosen by mean success on development seeds 120000–120019 (round 7); then tested once on the
  batch's held-out seeds **130000–130049**, 50 episodes per pair, no teacher in the loop (`test_episodes.csv`).
- Pairs: the 14 with a teacher that succeeds at least 25 % of the time. Not included: BedBathing, Drinking,
  ArmManipulation Jaco/Panda/Sawyer and the Stretch pairs (their teachers succeed in 0–6 %).

## Result

One network, 14 pairs, held-out seeds. Mean success **60.0 %** (old best per pair, a different method per pair:
21.0 %; 147 against 420 successes of 700).

| Pair | Teacher (train seeds) | Old best (job) | New student | Peak force mean, N (old / new) |
| --- | ---: | --- | ---: | ---: |
| ArmManipulationBaxter | 40/75 | 10/50 (`ArmManipulationBaxter__bc_ppo__s0`) | **26/50** | 207.0 / 350.6 |
| DressingBaxter | 69/75 | 13/50 (`DressingBaxter__bc_ppo__s0`) | **40/50** | 15.2 / 6.4 |
| DressingJaco | 67/75 | 10/50 (`DressingJaco__bc_ppo__s0`) | **40/50** | 74.8 / 33.9 |
| DressingPR2 | 73/75 | 24/50 (`DressingPR2__bc_ppo__s0`) | **37/50** | 14.0 / 3.3 |
| DressingPanda | 68/75 | 30/50 (`DressingPanda__bc_ppo__s0`) | **44/50** | 46.9 / 15.1 |
| DressingSawyer | 69/75 | 5/50 (`DressingSawyer__demo_sac__s0`) | **41/50** | 41.6 / 11.9 |
| FeedingBaxter | 52/75 | 8/50 (`FeedingBaxter__demo_sac_r1__s1`) | **38/50** | 12.1 / 7.6 |
| FeedingJaco | 61/75 | 1/50 (`FeedingJaco__bc_ppo__s0`) | **45/50** | 2.0 / 7.1 |
| FeedingPR2 | 59/75 | 29/50 (`FeedingPR2__bc_ppo__s0`) | **41/50** | 6.9 / 8.1 |
| FeedingSawyer | 64/75 | 10/50 (`FeedingSawyer__demo_sac_r1_soft__s1`) | **35/50** | 7.3 / 7.5 |
| ScratchItchBaxter | 23/75 | 3/50 (`ScratchItchBaxter__bc_ppo__s0`) | **7/50** | 10.9 / 12.7 |
| ScratchItchPR2 | 23/75 | 1/50 (`ScratchItchPR2__bc_ppo__s0`) | **7/50** | 13.8 / 13.0 |
| ScratchItchPanda | 33/75 | 3/50 (`ScratchItchPanda__bc_ppo_soft__s0`) | **12/50** | 22.7 / 21.0 |
| ScratchItchSawyer | 19/75 | 0/50 (`ScratchItchSawyer__demo_sac_r1_soft__s1`) | **7/50** | 2.3 / 13.0 |

Teacher column: clean round-0 episodes on training seeds (not the held-out seeds). Old best: the best of all
the batch's runs for that pair, from `runs/all_day_rl/runs/*/summary.json` (`chosen_eval`, same 50 seeds).
Table made by `python tools/distill_compare.py --old <batch>/runs --new docs/experiments/2026-12-15-dagger-generalist/summary.json`.
No episode ended in an error.

Development success per round (mean over the 14 pairs, 20 seeds each): 0.37, 0.48, 0.49, 0.54, 0.55, 0.59,
0.56, **0.61**, 0.57 (`summary.json`, `rounds`).

## Second training seed

Same settings, `--seed 1` (other training seeds, same dev and test seeds), 6 workers, 3.8 h; `seed1/`.
Held-out success **429 of 700 = 61.3 %** (seed 0: 420 of 700). Per pair, seed 0 / seed 1 out of 50:
Dressing Baxter 40/39, Jaco 40/43, PR2 37/40, Panda 44/44, Sawyer 41/40; Feeding Baxter 38/36, Jaco 45/45,
PR2 41/40, Sawyer 35/35; ScratchItch Baxter 7/9, PR2 7/9, Panda 12/17, Sawyer 7/6; ArmManipulationBaxter 26/26.
Chosen checkpoint: round 6 (dev 0.618). Its weights are on the laptop at
`~/research/data/card215/gen14_s1/student_r6.pt` (not in Git); seed 0's weights were deleted by mistake
(card #215 worklog).

## One network for all pairs against one per pair

Four pairs, one per task family, retrained alone with the same per-pair budget and settings
(`specialists/specialists.sh`, 6 workers; `specialists/<pair>/summary.json`). Same held-out seeds.

| Pair | Multi-task (14 pairs) | Specialist (1 pair) |
| --- | ---: | ---: |
| FeedingSawyer | 35/50 | 36/50 |
| DressingPR2 | 37/50 | 42/50 |
| ScratchItchPanda | 12/50 | 15/50 |
| ArmManipulationBaxter | 26/50 | 19/50 |
| **Sum** | **110/200** | **112/200** |

The single network costs nothing measurable against four specialists (one training seed each; differences of
5 to 7 episodes in 50 are within seed noise at these rates). It is one file instead of fourteen.

## Reading

- The gap was the imitation, not the task: with more data and on-policy labels the student succeeds in 70–90 %
  of held-out episodes on every Dressing and Feeding pair (teachers 69–97 % on training seeds), from 2–60 % before.
- One network trained on 14 pairs at once matches one network per pair on the four pairs compared (110 against
  112 of 200).
- ScratchItch stays low because its teacher is weak (25–44 %); the student cannot exceed the teacher by
  imitation. RL fine-tuning from this student, or a better teacher, is the way up there.
- **Force.** ArmManipulationBaxter's peak force rose (207 → 351 N mean peak); the task pushes the arm and the
  teacher does the same. Dressing forces fell. Force was not part of the training loss.

## Not shown / not done

- Two training seeds (60.0 % and 61.3 %). Specialists for 4 of the 14 pairs only. No RL fine-tuning after DAgger.
- Pairs with no working teacher (BedBathing, Drinking, most Stretch and ArmManipulation pairs) are untouched;
  imitation cannot help them until a teacher succeeds.
- The held-out seeds were also used by the batch to choose among its runs, so its "old best" is, if anything,
  optimistic.

## A large pretrained robot model? (note, not tested)

The 14-pair student is already a generalist in the narrow sense: one network, six task families' worth of
observations (four of them here), five robots, a pair one-hot. Its inputs are the env's low-dimensional state
vector, not images or language.

Pretrained vision-language-action models (OpenVLA 7B, pi0 3.3B, SmolVLA 0.45B, Octo) take camera images and a
text instruction and output end-effector or joint actions. Using one here would need: rendered camera images per
step (the port can render offscreen), an instruction per task, an action mapping per robot, and demonstrations to
fine-tune on, which the teachers above can now produce in quantity. Sizes, from a web search summary (the papers
were not opened in this session): SmolVLA is meant to train on one GPU; pi0's LoRA fine-tuning is reported to
need more than 22 GB; OpenVLA's about 72 GB or several GPUs. On this laptop's 8 GB RTX 3070 only SmolVLA is
realistic. Whether such a model would generalise better than the state-based student is untested; it would first
have to match it on these 14 pairs from pixels.

Pointers (search results, not read): arXiv 2506.01844 (SmolVLA), arXiv 2512.11921 (LoRA fine-tuning of VLAs on
consumer GPUs).
