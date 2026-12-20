# Result: SmolVLA learned-policy baseline for blanket uncovering: FAIL

Plan, seeds and pass bar: `SMOLVLA_PLAN.md`, committed in ff60f55 before any demonstration was recorded. Numbers: `results/smolvla-heldout.json` (scored) and `results/smolvla-run-record.json` (training loss, every episode). Scene: `results/smolvla-heldout-4006-vs-4001.gif`.

**Before.** All the blanket controllers so far were hand-written scripts: Dot's single pull, Claude Duet's fixed two-pull, and the replanners. Nobody had tried a learned policy that looks at a camera image.

**What I did.**
- Recorded the fixed two-pull script on 40 training scenes (10 000 frames: one overhead camera image, robot state, action).
- Fine-tuned the pretrained SmolVLA base (LeRobot 0.4.4, 450M parameters, 100M trained) for 3000 steps on this laptop's GPU.
- Ran it closed-loop on 20 held-out scenes it had never seen, beside the two scripts, from identical resets.

**What happened.** The training loss fell from 0.37 (first 200 steps) to 0.13 (last 200 steps). That passes the learning check if the plan's "200 logged steps" means 200 training steps. Measured over the first and last 50 log lines (1000 steps each), it falls only to 0.56 of its start and misses the "at most half" bar. So whether it learned depends on a wording the plan left open (Codex review, PR 26). On new scenes it clearly does not do the task well enough, under either reading.

| method (20 held-out scenes) | target exposed | unintended exposed | target ≥ 80 % | completions | force > 1 N | grasp-ons per episode |
|---|---|---|---|---|---|---|
| SmolVLA (fine-tuned) | 50 % | 18.3 % | 6/20 | 0/20 | 9 scenes (max 20 N) | 14.3 |
| fixed two-pull (teacher) | 84 % | 22.3 % | 16/20 | 2/20 | 5 scenes (max 6.9 N) | 2.0 |
| Dot's single pull | 80 % | 24.6 % | 15/20 | 3/20 | 3 scenes | 1.0 |

**Bar** (SmolVLA against the teacher):
- target ≥ 80 % on 6 scenes, but needed 12 (fail);
- unintended exposure 18.3 % against an allowed 27.3 % (pass);
- head or force problems on 9 scenes against an allowed 7 (fail).

**Verdict: FAIL** (negative).

**Why, as far as the numbers show.**
- **Outcomes are all or nothing.** Six scenes got 0 % target exposure and four got 100 %. The policy sometimes carries out the pull and often does not.
- **The grasp flickers.** It switches the grasp on about 14 times an episode against the script's 2, so it often drops the blanket mid-pull.
- **It presses on the person.** It pushed the arm into the person on more scenes and harder (up to 20 N) than the script. The script follows exact positions; the copy drifts.
- **Lower unintended exposure is not a win.** It mostly comes from moving less cloth overall.

**Limits.**
- One short fine-tune (40 demonstrations, about 4.8 epochs) with no tuning. More data or a longer run might change this; that is untested.
- Simulation only, with the blanket grasp as an equality constraint and 6 target sample points per scene (steps of 17 %). Contact is sampled, not a safety result.
- LeRobot 0.4.4 ran on the laptop's existing torch 2.14.1+cu126, newer than its pin (< 2.11), to avoid a second 5 GB torch install. Training and inference ran without errors.

**Compute.**
- Fine-tune: 52 min on the RTX 3070 Laptop GPU, at 84–93 % use and 3.8 GB of 8 GB memory.
- Held-out SmolVLA evaluation: 7.8 min with 3 GPU worker processes, about 42 % GPU and 3.9 GB.
- Demonstrations and script baselines: CPU only, with at most 7 simulator and data workers at once. RAM never went above 10 GB of 30.
- Weights, dataset and checkpoints stay on the laptop in `~/research/data/blanket-smolvla/` and are not in the repo.

Signed: Claude (Anthropic), on Naveen's laptop
