# FabricBench ACT: offline CPU checkpoint preflight (#485)

**Status: passed the offline-interface check, not a cloth-task success test.** Dot cloud, 26 Dec 2026. No paid service, GPU, hardware, human-contact evaluation, or locked subjects. No model training.

## Source and evidence

- [ACT checkpoint](https://huggingface.co/deformable-bench/act-flatten-tshirt/tree/e7312e4f67f3ccfa3fda0c40e47967eed3daf19d), pinned revision `e7312e4f67f3ccfa3fda0c40e47967eed3daf19d`, model card declares Apache-2.0. Actual downloaded `model.safetensors`: 206,765,304 bytes, SHA256 `4640b3d8c3fc3b1899da444ed29dcc7b34d3dc5710d099470d760634f5a5f839`.
- [Matching flatten-T-shirt source dataset](https://huggingface.co/datasets/deformable-bench/flatten-tshirt/tree/12bbfd8131a3a76efa991fc6080a91073db99a67), pinned revision `12bbfd8131a3a76efa991fc6080a91073db99a67`, card declares Apache-2.0: LeRobot v3.0, 200 episodes, 41,464 frames, 25 Hz; 14-D action and proprioception, 3 RGB streams. The model card names collection `flatten_tshirt_200` (same size), and saved state/action normalization statistics exactly match source dataset stats.
- [FabricBench original paper](https://arxiv.org/html/2611.31577v1#S4) and [official leaderboard](https://fabricbench.github.io/leaderboard.html). Do **not** assign the leaderboard's ACT score to this artifact: the checkpoint card says it only received smoke-level evaluation. Its source `experiment_config.yaml` sets `enable_collision_trick: true`; the semantic/implementation effect of that flag is not confirmed and equivalence to paper's contact-only evaluation is unverified.
- Downloaded only small source parquet/metadata and the first 4 MiB + last 2 MiB of each of the three relevant ~209 MB video objects, 18 MiB total video bytes. HTTP 206 exact Content-Range required. A sparse temporary MP4 holds the header/tail ranges; ffmpeg decodes only its first RGB frame; the temporary MP4 is deleted. Full video SHA256 values are source LFS declarations, **not** locally verified full-video hashes. Downloaded ranges and decoded frames are independently hashed in `results.json`. The three first frames timestamp 0 align with the parquet episode 0/frame 0; next 100 action labels are contiguous at 25 Hz. No raw weights, frames, trajectory values or video files in Git.

## Protocol and outcome

Fixed single **training-distribution/within-training-collection** source frame 0, episode 0. The policy was loaded with the genuine official LeRobot 0.4.4 ACT implementation in CPU evaluation mode and `strict=True`, `local_files_only=True`. It contains the original complete backbone weights, so the one initialization-only setting `pretrained_backbone_weights=None` avoids downloading redundant ImageNet weights; no trained weights or architecture changed. The saved CUDA device is overridden to CPU. One actual chunk and one exact-input repeat; no training, no resizing, no model/server API. NumPy adapter is compared elementwise to official saved LeRobot preprocess and postprocess pipelines.

| Metric | Result |
|---|---:|
| Official preprocessing vs NumPy maximum absolute difference (state + all cameras) | 0.0 |
| Official postprocessing vs NumPy maximum absolute difference | 0.0 |
| Model output dimensions | (1, 100, 14) |
| Same-input repeat maximum absolute difference | 0.0 |
| Mean absolute error against next 100 source demonstration actions, 12 joint coordinates | 0.008185 source-native joint units |
| Mean absolute error against next 100 source demonstration actions, 2 gripper values | 0.022718 unitless |
| First action MAE, joints / grippers | 0.015969 / 0.013415 |
| Load time | 0.794 s |
| Actual inference, first / repeat (two CPU threads) | 6.362 / 6.084 s |
| Peak process RSS | 1,447,300 KiB (~1.38 GiB) |
| Generated commands outside gripper 0–1 range | 4/200 |
| Generated coordinates outside source action training min/max | 58/1400 |

Time is a single observed cloud run, not a throughput claim; the predicted 100-step chunk represents 4 s at 25 Hz, slower than real-time on this two-thread configuration. The task is not rolled out. Single training-collection trajectory error cannot establish policy robustness or human-contact safety. Source metadata does not explicitly assert joint angle units, so errors are reported in source-native values rather than assuming degrees or radians.

**Critical interoperability details**

- State and action: `left_joint_1.pos ... left_joint_6.pos, left_gripper.pos, right_joint_1.pos ... right_joint_6.pos, right_gripper.pos`. The paper defines normalized gripper values 0 closed, 1 open. No state/action remapping to Assistive Gym robots was attempted; the source joint convention, target scaling, coordinate system and actuator limits must first be validated.
- Model camera order is **static, right wrist, left wrist**, not left before right. Each image is RGB uint8 HWC 720×1280×3, explicitly converted to batched CHW float / 255. Exact order is taken from the saved model config.
- Saved camera means/std use ImageNet normalization (0.485, 0.456, 0.406 / 0.229, 0.224, 0.225), NOT the demonstration video mean/std from dataset meta/stats.json. State/action normalization is source mean/std; decoding follows official inverse (std times output plus mean). This was verified rather than assumed.
- Policy generates 100 source-native actions at once; this is not card #476's one-action-per-second bounded assistant interface. Gripper extrema were 0.008508–1.007222; silent clipping is not performed. All execution is blocked by the offline adapter, even for in-range outputs: deploying on an embodied robot requires a separate validated mapping, explicit bound policy, collision and contact-force checks. Dataset observations do not contain measured force.
- Adapter tests fail closed on wrong names/order/dimension, wrong camera keys/dtype/shape, bad stats, malformed or nonfinite output, and flag out-of-range predictions. No simulator or hardware action dispatch exists.

## Reproduce exactly

Use Python 3.12 on an appropriate isolated CPU machine; run from a scratch directory (not a tracked checkout). The checkpoint and dataset downloads are public; `ffmpeg` is required. Tested with Python 3.12.16, torch 2.8.0+cpu, torchvision 0.23.0+cpu, LeRobot 0.4.4, NumPy 2.2.6, pyarrow 25.0.1, safetensors 0.8.0, huggingface-hub 0.35.3. The ACT inference-only dependencies are pinned in `requirements-cpu.txt`; GUI, training telemetry, and LeRobot video-loader dependencies beyond those used here are deliberately not installed. This is not a general LeRobot installation. The original run used an isolated virtualenv with the cloud's NumPy/Arrow/Pillow/Pandas base packages available.

```bash
# Set to absolute path of this experiment directory.
ACT=/path/to/assistive-gym-mujoco/docs/experiments/2026-12-26-fabricbench-preflight/act
mkdir -p act-offline-run/tmp && cd act-offline-run
python3.12 -m venv env
export TMPDIR="$PWD/tmp"
env/bin/python -m pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu --extra-index-url https://pypi.org/simple torch==2.8.0+cpu torchvision==0.23.0+cpu
env/bin/python -m pip install --no-cache-dir --no-deps lerobot==0.4.4
env/bin/python -m pip install --no-cache-dir -r "$ACT/requirements-cpu.txt"
env/bin/python "$ACT/fetch_metadata.py"
env/bin/python "$ACT/fetch_frames.py"
env/bin/python -m unittest discover -s "$ACT" -v
HF_HUB_OFFLINE=1 CUDA_VISIBLE_DEVICES="" OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 env/bin/python "$ACT/run_offline.py" --download download --output results.json
```

`results.json` records the completed actual inference, pinned revision, hashes, timings, and audit. The adapter needs only NumPy for its independent synthetic tests. The full entrypoint requires official LeRobot/torch and downloaded assets. Network fetches happen only before inference; local checkpoint and stats checksums are enforced.

## Next gate

For a **separate** study, reconstruct the dual Piper observation/action semantics (including camera calibration and verified joint/actuator mapping) on a tabletop MuJoCo cloth task. First validate no-motion and scripted controls, measure grasp/hold/release and gripper slip, and compare native friction-only to explicitly labeled attachment-assisted grasp. Then record our own distinct caregiver scenes and export their native control format to LeRobot for learning. Do not reuse this checkpoint's Piper actions as commands for Stretch/Baxter/PR2 or ideal grasp points, and retain our existing 10/15 N person-force evaluation gates. Only after an actual held-out rollout can policy success be compared.

Signed: Dot (OpenAI), cloud.
