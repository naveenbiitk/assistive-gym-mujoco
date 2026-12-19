# Handover poses for a person in bed

`assistive_mujoco/handover/` searches for the arm pose in which a person lying in bed can most
comfortably take an object (a pill, a cup or a cane) from a Stretch, and for a robot pose that
reaches it. The idea, the cost terms and the weights come from the `refactor` branch of
[longnguyen2706/assistive-gym](https://github.com/longnguyen2706/assistive-gym/tree/refactor)
(PyBullet). This is a rewrite for MuJoCo, not a copy, and it does not reproduce the fork's numbers.

It is a standalone search, not a Gymnasium env: it compares still poses and runs no physics steps.
No existing env uses it.

## Use

```bash
python tools/optimize_handover.py --object cup                  # the port's own (capsule) human
python tools/optimize_handover.py --smpl-model SMPL_MALE.pkl --pose poses/*.pkl \
    --object all --workers 6                                    # SMPL humans
```

Each person and object gives one JSON file in `runs/handover/`: the arm's joint angles, the robot's
base pose and joints, the hand, gripper and base poses relative to the person's root, and every
measure before and after. `--image` also saves a picture of both, and `--gif` an animation
from the one to the other; both run the cases one at a time. The GIF's motion is only drawn in between the two
poses and is not a motion plan.

Use `--audit-path` (with or without `--gif`) to add a `path_audit` object to the JSON. It checks
robot overlap with the person and bed at the 91 sampled GIF poses, using the endpoint's 2 mm
tolerance. It reports the first violating sample and stage, worst depth by group, and whether the
endpoint itself was feasible. It does not change the optimiser or exit code. It does not check the
held object, human self-contact along the path, motion between samples, forces, or hardware safety.
Run the audit with one worker.
`--visibility 10` and `--reba 1` switch on two optional terms.
The exit code is 1 if any case has no feasible pose.

**SMPL data is not included.** The model files need a registration at <https://smpl.is.tue.mpg.de>.
Keep them, and anything made from them (results and pictures too), out of Git; `runs/` is ignored.
The reader takes the original `.pkl` files without chumpy and refuses any pickle that calls for more
than arrays. Still, only open pickles from a source you trust, or use `.npz`. The tests use a
made-up box body.

## The SMPL human

- 24 bodies at SMPL's joints, for any betas. Each body's shape is the convex hull of the vertices
  it has the largest skinning weight for.
- The same joint axes and limits as the fork. An axis the fork locks has no hinge here, which leaves
  13 hinges in an arm. The right side's limits mirror the left's in y and z; in the fork the right
  arm's z limits are not mirrored.
- A pose beyond the limits is moved to them. The result's `pose_error` says by how much, per joint.
- Elbows and knees take the bend about their own axis (swing-twist). Euler angles fold back at 90
  degrees and misplaced bent elbows by up to 79 degrees.
- Without `--mass`, the mass is the hulls' volume times 1000 kg/m^3. Neighbouring hulls overlap, so
  this is too heavy (85 to 103 kg in the bodies tried). Give `--mass` when torques matter.
- The body is laid rigidly on the bed, 2 cm deep. It does not settle or deform.

## The search

CMA-ES over the joints of one arm, each scaled to its range, from the arm's own pose. It restarts
from a random pose when it finds nothing feasible. The hand and the robot's side of the bed are
chosen from the pose, or given.

| Term | Measures | Weight: pill / cup / cane |
| --- | --- | --- |
| distance | m the hand moves | 2 / 1 / 1 |
| manipulability | 1 - m / largest m, m = sqrt(det(J J^T)) of the hand's translation | 2 |
| energy | the arm's potential energy, 0 to 1 between its lowest and highest | 8 / 10 / 8 |
| torque | torque to hold the arm against gravity / the largest | 2 |
| mid angle | distance from the middle of the joint ranges | 0.5 |
| bedside | m from the edge of the bed | 0 / 0 / 50 |
| overlap | m of new overlap of the arm with the body or the bed | 100 |
| robot | m the gripper misses by, and m the robot overlaps the person or the bed | 10 |
| visibility | angle between the head's front and the hand / pi | 0 (the fork: 10) |
| REBA | upper arm, lower arm and wrist scores | 0 |

A pose is feasible if

- no part of the arm goes more than 5 mm deeper into another body part than at the start. Parts that
  share a joint are left out: they overlap by construction;
- no part of the arm goes more than 5 mm deeper into the bed than at the start. The bed counts as
  one thing, not as the 40 or so convex pieces it is made of, so an arm may slide along the mattress.
  It also means that a part that starts 2 cm deep in the mattress may be 2 cm deep in the frame;
- the gripper comes within 2 cm of its target, and no part of the robot is more than 2 mm deep in the
  person, the receiving hand included, or in the bed.

A feasible pose always beats an infeasible one.

The gripper's target is in front of the palm: 5 cm (pill), 10 cm (cup) or 8 cm (cane) from the middle
of the hand as in the fork, or further if the hand is so thick that the fingers would be in it. This is
the case for the pill with the capsule human, whose hand is a ball.

For every candidate the robot is placed directly, not searched for: the Stretch's lift and
arm are straight slides, so the base and joints follow from the target, a few wrist angles and
a few gaps to the bed.

## Differences from the fork

The fork has many branches. These are about `refactor`, unless another one is named.

| Fork | Here |
| --- | --- |
| the optimiser's bounds are commented out; some terms score angles outside the limits | every term scores the same angles, inside the limits |
| the robot's pose is found by sampling and iterative IK, per candidate if `robot_ik` is on | computed directly, for every candidate |
| a robot that overlaps the person can count as valid | it makes the pose infeasible |
| overlaps that exist in the start pose count as new | only what is added counts |
| the fallback always picks the right hand | the hand follows from the pose |
| costs divide by reciprocal or signed values | each comfort term is scaled to its range |
| det(J J^T) | its square root |
| visibility from a chord length (`merge_visibility`) | from the angle |
| REBA always reads the right arm (`reba_score_2`; `refactor` picks the arm correctly) | the arm that moves |

Left out: the neural network that predicts a pose without a search (it needs a trained model and
data), the tilt of the cup (this Stretch's gripper stays level), and the PyBullet envs themselves.

## Limits

- One search can end in a local optimum. Try a few seeds (`--seed`) and keep the lowest cost; costs
  compare between seeds of the same person, object and weights. `--seed` changes only the search;
  `--settle-seed` changes how the capsule human lies.
- The result is the best trade-off of the weights, not better on every measure. The torque or the
  REBA score can end up higher than in the start pose.
- The REBA score leaves out the adjustments for a raised shoulder, abduction, twist and support.
- Only the final robot pose is checked: not the drive to the bed, the arm's path, or the grasp.
- Nothing here has been compared with real people.
