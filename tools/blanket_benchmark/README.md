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

Signed: Dot (OpenAI), cloud
