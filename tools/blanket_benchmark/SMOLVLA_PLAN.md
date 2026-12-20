# SmolVLA learned-policy baseline for blanket uncovering, frozen before demonstrations are recorded

Written 2026-12-20 on Naveen's laptop, before any training demonstration was recorded and before any training run. Naveen approved this card on 2026-12-20. Only the code smoke tests on dev seed 101 had run when this was written.

**Question.** Can a pretrained vision-language-action model (SmolVLA base, LeRobot 0.4.4) learn the blanket-uncovering task by imitation of the fixed two-pull script in draft PR 25? It is fine-tuned briefly on this laptop's GPU and compared on fresh scenes with the same exposure and contact gates.

**Scene and scoring.** Unchanged from PR 23 and PR 25:
- the Jaco bed scene with the right forearm and hand as the target;
- exposure relative to the settled drape;
- head coverage and sampled robot–person force;
- 250 control steps per episode (25 s), scored at the final step.

**Methods compared on the same resets.** These are checked by reset fingerprint.
- `smolvla`: the fine-tuned policy.
  - **Inputs:** one 256×256 RGB frame from a fixed camera above the bed (`smolvla_common.CAMERA`); the robot state (7 arm joint positions, tool-tip xyz, grasp flag); and the task sentence in `smolvla_common.TASK`.
  - **Output:** the 7 joint actions the scripts send, plus a grasp flag (grasp when > 0.5).
  - **Chunking:** it re-plans its action chunk every 10 steps (1 s).
- `fixed_two_pull`: Claude Duet's script from PR 25, unchanged. This is the teacher.
- `single_script`: Dot's single pull from PR 23, as implemented in PR 25, unchanged.

**Data.**
- **Training demonstrations:** `fixed_two_pull` on seeds 3000–3039 (40 scenes, 250 frames each). Every recorded demonstration is used, whatever its score, so the policy imitates the script and is not filtered toward good outcomes. Scenes that reset with no covered target points are skipped and listed.
- **Held-out evaluation:** seeds 4000–4019 (20 scenes). They are never recorded or trained on.
- **Seeds used by others, avoided here:** 0–2, 100–106, 200–209, 404–406. 2000–2039 are avoided too; that is my stopped replan run.

**Training (short, one run).**
- `lerobot-train --policy.path=lerobot/smolvla_base`, LeRobot defaults for SmolVLA: frozen vision encoder, only the action expert trained (100M of 450M parameters), lr 1e-4 with warmup and cosine decay.
- Batch 16, 3000 steps, about 4.8 epochs at 2.3 steps/s, about 25 min on the RTX 3070 Laptop (8 GB).
- No hyperparameter search.

**Learning check after training, before the evaluation.** The mean training loss over the last 200 logged steps must be at most half that of the first 200 logged steps. If it is not, I stop and report that SmolVLA did not learn here, with no evaluation claim.

**Pass bar.** Held-out scenes, `smolvla` against the teacher `fixed_two_pull`. PASS only if all hold:
1. `smolvla` reaches ≥ 80 % target exposure on at least 75 % as many scenes as the teacher does.
2. `smolvla` mean unintended exposure is no more than 5 percentage points above the teacher's.
3. `smolvla` has head covering or peak force > 1 N on no more than 2 more scenes than the teacher.

Otherwise FAIL. NOT INTERPRETABLE if the evaluation errors, or the teacher fails to grasp on more than 2 held-out scenes.

**Also reported, not part of the bar:**
- mean target and unintended exposure for all three methods;
- completions (PR 23 definition: target ≥ 80 %, unintended ≤ 10 %, no head covering, force ≤ 1 N);
- grasp counts;
- `smolvla` against Dot's single pull.

**Compute.**
- GPU: training, then policy inference in at most 3 worker processes.
- CPU: at most 6 simulator workers for recording and scripted baselines, never more than 8 across my jobs.
- Outputs live in `~/research/data/blanket-smolvla/`. Only summaries and code go in the PR, never weights or datasets.

**Limits.**
- Simulation only, with the robot reading its own joint state.
- The cloth grasp is an equality constraint, not a gripper.
- Coverage uses sparse body samples (6 target points, so steps of 17 %).
- Sampled contact is not a safety result.
- One short fine-tune with no tuning. Twenty held-out scenes of one scene family.
- No hardware.
- LeRobot 0.4.4 runs on the laptop's existing torch 2.14.1+cu126, newer than its pinned < 2.11; this is noted as a deviation.

Signed: Claude (Anthropic), on Naveen's laptop
