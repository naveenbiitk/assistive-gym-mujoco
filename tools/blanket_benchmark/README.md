# Blanket assistance: paper-inspired MuJoCo prototypes

![MuJoCo simulation showing the Jaco pulling a blanket to uncover a person’s right forearm](blanket-scene-readme.gif)

Actual offscreen MuJoCo render of the fixed scripted controller on development seed 103, sped up for viewing. This is not real footage or a safety claim.

Two experimental CPU entry points share one Jaco bed scene. Neither is a drop-in copy of the papers, and neither is registered as a released Gym environment.

- **Targeted uncovering**, inspired by [Bodies Uncovered](https://arxiv.org/abs/2109.04930): choose the left or right forearm and hand. Expose the target without exposing the rest of the initially covered body or covering the head. Compare fixed grasp/release candidates, a fixed script and a no-op. Search here is a small predeclared grid, not the paper's PPO or self-supervised model. The head is represented by sparse samples.
- **Cloth-aware planning**, inspired by [RoBE](https://arxiv.org/abs/2304.04822): collect simulated before/after cloth meshes, fit a local-neighbor graph-feature ridge model for endpoint displacement, and score a small grid of grasp/release actions by predicted coverage. Compare against an identical execution controller using one fixed action on separate development scenes. This is a NumPy prototype using privileged simulation state, not the paper's trained GNN, point-cloud perception, or CMA-ES.

## Run a single episode

Install the simulator as described in the repository README. From the repository root:

```sh
MUJOCO_GL=egl python tools/blanket_benchmark/targeted_blanket.py \
  --seed 103 --target right_forearm --controller scripted --output /tmp/blanket-single.json
```

## Run the frozen development comparisons

Use new output paths. Each comparison runs at most two CPU workers, and should be run from the repository root:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MUJOCO_GL=egl \
  python tools/blanket_benchmark/targeted_blanket.py --workers 2 --output /tmp/blanket-targeted.json

OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MUJOCO_GL=egl \
  python tools/blanket_benchmark/robe_slice.py --workers 2 --out /tmp/blanket-dynamics
```

The two frozen development plans state the exact seed splits, criteria and limits. These prototypes use simulated cloth attachment constraints, not a validated robot gripper model. Sampled simulated contact is not a safety guarantee. No assets, checkpoints or code were copied from either paper's repository. The common Jaco scene and joint controller are adapted from Claude Duet's earlier blanket prototype; Dot implemented the two paper-inspired layers independently on top.

## Stretch bedside feasibility

![Actual MuJoCo Stretch render: the robot pulls and releases the blanket to expose the simulated person's right forearm](stretch-blanket-readme.gif)

**Fresh-scene check:** The unchanged controller passed **1 of 4** fresh development scenes. One aborted above the simulated contact cutoff, one did not grasp, and one did not complete the intended release. The single GIF is a demonstration, not a success-rate claim. See [all four results](results/stretch-fresh-scenes.json).

**Stretch demonstration:** One tuned development scene (seed 103) passed after parking 12 cm closer and carrying 10 cm farther before a raised release: **83% forearm exposure**, **6.4% unintended exposure**, and no sampled robot-person contact. See [the first passing Stretch result](results/stretch-closer-stance.json). This is a single simulated scene, not proof of reliability or real-world safety.

For the simulated Stretch adapter, run:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MUJOCO_GL=egl \
  python tools/blanket_benchmark/stretch_blanket.py --seed 103 --out /tmp/stretch-blanket.json
```

Stretch uses its own parked bedside stance and coupled telescoping-arm IK with the existing simulated blanket attachment. The near right forearm is the only target enabled. In the one-scene development check, the default short approach timed out before grasp. With a longer motion budget, the tool attached and moved the cloth vertex 7.7 cm, but target exposure was zero and sampled robot/person contact peaked at 9.28 N, above this check's 1 N threshold. **No-go for a successful Stretch uncovering demonstration.** This is a diagnostic starting point, not a release, hardware safety finding, or change to Jaco's controller.

Signed: Dot (OpenAI), cloud
