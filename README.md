# Assistive Gym on MuJoCo

A MuJoCo port of [Assistive Gym](https://github.com/Healthcare-Robotics/assistive-gym), the
simulation of robots helping people (Erickson et al., ICRA 2020): scratching an itch, bed bathing,
feeding, drinking, dressing and moving a person's arm, with six robots. The tasks stay Assistive
Gym's; the physics engine, the code in `assistive_mujoco/` and the trainer (Stable-Baselines3) are
new. The PyBullet package it started from is kept in [`legacy/`](legacy/README.md).

This is research code. No trained policies are shipped. Plain PPO does not learn ScratchItchJaco on
this port (card #73); imitation of scripted teachers does learn 14 task and robot pairs (see
[Learned policies](#learned-policies)).

![The six tasks, each with a different robot, as the port renders them after a reset](docs/images/tasks.jpg)

The six tasks, each shown with a different robot, in the state `reset(seed=1)` returns.

![The six robots in the ScratchItch task](docs/images/robots.jpg)

The six robots in ScratchItch. The Baxter, Sawyer, Panda and Stretch are drawn with visual meshes
from [MuJoCo Menagerie](https://github.com/google-deepmind/mujoco_menagerie) and
[robosuite](https://github.com/ARISE-Initiative/robosuite), simplified; each robot's asset folder
has the source and its licence (`VISUALS_SOURCE.md`, `VISUALS_LICENSE`). Only the pictures use them:
joints, masses and collision shapes are still the original's, and a test requires the same episode
with and without them. The PR2 is drawn by its collision shapes, the Jaco by the original's
meshes. The branch `original-robot-models` keeps the port as it was before these meshes.

![Feeding, Drinking and Dressing for ten seconds under random actions](docs/images/random_actions.gif)

Ten seconds of Feeding, Drinking and Dressing under random actions, in real time. No trained
policy is involved.

All three pictures come from `ASSISTIVE_BODY=real MUJOCO_GL=egl python tools/render_readme_images.py`. Its camera is
closer than the one `env.render()` uses, which is the original's GUI camera
([docs/mujoco-rendering.md](docs/mujoco-rendering.md)).

## Cloth tasks

Steps of dressing somebody and of caring for them in bed, with everything soft simulated as cloth. They are sorted by what the
cloth has to do, because tasks in one row need the same skill:

| The cloth | Tasks here | What makes it hard |
| --- | --- | --- |
| goes round the body and is closed | sleeves, hospital gown, bib, gait belt | the narrow way behind the back or the neck; it has to stay on after the robot lets go |
| goes under the body | towel under the ankle | the person lifts the leg for a few seconds only |
| goes under the body, then round it | brief with tabs, [not solved yet](#not-solved-yet) | it has to come up between the legs and sit close, without pressing |
| goes over the body | blanket | the edge has to stop at the chin |
| comes off again | blanket off one forearm | the rest has to stay where it is |

Each picture includes a run that worked; the success rates are next to it. The controllers are scripted, not learned, and read the
simulator's state. Nothing here has been tried on a real robot or a real person. The pictures show the
[body with real legs](#the-persons-body) on MuJoCo 4.2.0; the rates were measured before, most of them with the older tube body.

![Two Stretch robots pull a blanket over a person lying in bed](docs/images/cloth/cover-in-bed.gif)

**Covering a person in bed.** Two Stretch robots pull a blanket up to the chin and stop there, in seven sleeping poses. At least 90 % of
the body covered, the head free and no hard pressing: 89 % (62 of 70 new people), the first version of the script 9 % (6). With the weight of
a real cotton blanket and the friction of dry skin: 94 % (66), first version 16 % (11)
([PR 59](https://github.com/naveenbiitk/assistive-gym-mujoco/pull/59),
[real values](https://github.com/naveenbiitk/assistive-gym-mujoco/blob/card-328-real-cloth/tools/blanket_cover/REAL_CLOTH_RESULTS.md)). These are
old numbers: the cloth slid too easily and felt a mattress friction of 2.5, meant to hold the person. With the corrected cloth friction and 1.0 for cloth on
the mattress, which all new bed experiments use: 93 % (65 of 70 other new people). All these allow the blanket up to 20 N on the person; with 10 N, the limit
of our other tasks, the last one is 77 % (54)
([PR 101](https://github.com/naveenbiitk/assistive-gym-mujoco/pull/101)).

![Two Stretch robots lay a bib on a seated person and close it behind the neck](docs/images/cloth/bib-closed-behind-neck.gif)

**Putting on a bib.** Two Stretch robots lay a bib on a person in a wheelchair and close its straps behind the neck with small magnets. At
least 90 % of the chest covered, the face free and little pressure on the neck: 100 % (72 of 72 new people), without the closure 67 %
(48). When the robots are 4 cm wrong about where the person is: 90 % (65). It does not yet fit very thick necks
([PR 62](https://github.com/naveenbiitk/assistive-gym-mujoco/pull/62)).

![A Panda with a wrapping gripper puts a belt with handles round the waist of a person in a wheelchair](docs/images/cloth/gait-belt-round-waist.gif)

**Putting on a belt round the waist.** A gait belt has handles that a carer holds to help somebody stand up. It is worn over the
clothes, and putting it on takes the same steps as the ties of a gown or a waistband: in between the back and the backrest, round
the waist, closed, pulled tight. One Panda does it with a gripper that wraps round the waist. The belt is on and holds a pull of 150 N on
its handles, with at most 10 N on the person while it goes on: 97 % (87 of 90 new people), ideal hands without a robot 73 % (66). The robot is
told the person's exact shape and pose, the gripper exists only in simulation, and nobody is lifted. MuJoCo 4.2.0; the code is not
in this repository yet.

![A Stretch slides a towel under the ankle while the person lifts the leg, then pulls its tray out](docs/images/cloth/towel-under-ankle.gif)

**Cloth under a lifted leg.** The person lifts one leg, a Stretch slides a small towel under the ankle on a thin smooth tray, the leg
comes down and the tray slides out. Trousers and briefs need the same teamwork: the person lifts, the cloth goes under, the robot gets
out without pulling it along. The leg rests on the towel, and the robot never pressed the person: 100 % (300 of 300 new people, some with
a leg that shakes or gets tired); the first version, made for one person, 21 % (62). With the foot lifted only 3 cm it is 58 % (23 of 40),
and in a failed run the robot can press the leg. MuJoCo 4.2.0; the code is not in this repository yet.

![One Baxter behind a wheelchair pulls a sleeve onto each arm of a seated person, front and side view](docs/images/cloth/baxter-both-sleeves.gif)

**One robot, both sleeves.** A Baxter stands behind the wheelchair and uses one arm per sleeve (front and side view). Both sleeves
on at the end for 60 % (18 of 30 new people); two separate robots reach 67 % (20)
([results](https://github.com/naveenbiitk/assistive-gym-mujoco/tree/card-318-baxter-two-sleeves/tools/one_robot_sleeves)). When it
pulls on, both sleeves end at least 60 % up the upper arm, with at most 15 N, for 68 % (41 of 60 other people); with elbows bent to about
105 degrees for 23 % (14) ([PR 58](https://github.com/naveenbiitk/assistive-gym-mujoco/pull/58)).

![Old robot stuck on a low arm, new robot asks for a higher arm and dresses it](docs/images/cloth/asks-for-arm-pose.gif)

**Asking for a better arm pose.** The new robot (right) asks a person whose arm hangs low to raise it, then dresses. Sleeve well up the arm without pressing too hard: 65 % (312) of 480 new people and eight kinds of sleeve, old robot 41 % (199) ([PR 53](https://github.com/naveenbiitk/assistive-gym-mujoco/pull/53)).

![Old and new sleeve path on a bent arm](docs/images/cloth/bent-arm-old-vs-new.gif)

**A bent arm.** A sleeve path that goes wider round the elbow: 88 % dressed (220 of 250 runs) instead of 3 % (8), at any force ([results](tools/dressing_path/RESULTS.md)).

| | |
| --- | --- |
| ![A Jaco and a Sawyer pull one sleeve each](docs/images/cloth/two-robots-both-sleeves.gif) | ![Two ideal hands put both arms into a hospital gown](docs/images/cloth/hospital-gown.gif) |
| **Two robots, two sleeves.** A Jaco and a Sawyer dress both arms at once. Both sleeves on at the end for 67 % (20 of 30 new people), the same as ideal hands ([PR 35](https://github.com/naveenbiitk/assistive-gym-mujoco/pull/35)). | **Hospital gown.** Two sleeves joined by a front panel, held by two ideal hands; no robot yet. Still hard: both arms in for 30 % (9 of 30 people) ([first look](https://github.com/naveenbiitk/assistive-gym-mujoco/tree/card-263-two-robot-sleeves/tools/two_arm_gown)). |
| ![A Jaco pulls the blanket, beside two ideal grips that fold it](docs/images/cloth/blanket-one-arm-vs-two-grips.gif) | ![A Stretch pulls the blanket off the right forearm](docs/images/cloth/blanket-stretch.gif) |
| **Blanket: uncover only the forearm.** Left one robot arm, which bares the forearm here but does not let go, 13 % (4 of 30 scenes); right two ideal grips without a robot, 33 % (10 of 30) ([PR 38](https://github.com/naveenbiitk/assistive-gym-mujoco/pull/38)). | **Blanket with a Stretch.** The forearm is fully uncovered here. An early demonstration: 1 of 4 new scenes worked ([details](tools/blanket_benchmark/README.md#stretch-bedside-feasibility)). |

"On" and "dressed" are the benchmark's own rule: the sleeve has passed the elbow. In the two-sleeve runs it ends about half way
up the upper arm. "Well up the arm" means at least 60 % of the way. The benchmark's check sometimes misses a sleeve that is
on, so the rates are being scored again with a corrected one. The rates for asking robots, for the Baxter that pulls on and for the blanket
already use the corrected check or do not need it.

### Not solved yet

![Four ideal grippers bring a brief under a lifted foot and up, then close a tab on each side; front and back view](docs/images/cloth/brief-with-tabs.gif)

**Putting on a brief with tabs.** Adults who cannot hold their urine wear one, and changing it is daily work for carers. The person
stands with support and lifts one foot, the brief goes under the foot and up between the legs, then round the waist, and a tab closes it on
each side. This needs both skills from above: under the body as with the ankle towel, round the body as with the belt. The run shown works: both tabs
closed, at most 9.5 N, it stays on by itself, and the strip between the legs ends 2 cm below the body. It is the best of our practice
runs, not a usual one.

- **It holds but does not fit.** On the older tube body it stayed on for 95 % (95 of 100 new people), but in most of these runs the strip hung
  8 to 19 cm too low, and our rule did not look at that.
- **On the body with real legs it is harder.** With the corrected friction of cloth 44 % (58 of 133 practice runs, several versions) stayed on, and
  only 2 % (3) also sat within 5 cm of the body.
- **Why:** what brings the strip up also pulls the cloth over the hips, and then it presses with more than 10 N.
- **No robot yet:** four ideal grippers that float in the air.

Code and results so far: [PR 93](https://github.com/naveenbiitk/assistive-gym-mujoco/pull/93). Next idea: two tabs on each side.

## Install

Python 3.11 or newer, Linux. Everything runs on MuJoCo 4.2.0; results from before 22 December 2026 were made with 3.17.0.

```bash
git clone https://github.com/naveenbiitk/assistive-gym-mujoco.git
cd assistive-gym-mujoco
python3 -m venv .venv && source .venv/bin/activate
pip install --upgrade pip
pip install -e ".[mujoco,train]"
```

On a Jetson (JetPack 6), `pip` takes a torch from PyPI that cannot use the GPU. Training here runs
on the CPU, so that works. For the GPU, install NVIDIA's wheel first, and keep NumPy below 2 for it:

```bash
pip install --index-url https://pypi.jetson-ai-lab.io/jp6/cu126 torch==2.8.0
pip install -e ".[mujoco,train]" "numpy<2"
```

Updating a clone from before the PyBullet package moved to `legacy/`: see
[legacy/README.md](legacy/README.md).

## Use

```python
import gymnasium as gym
import assistive_mujoco  # noqa: F401  (registers the envs)

env = gym.make('assistive_mujoco/ScratchItchJaco-v0')
obs, info = env.reset(seed=0)
for _ in range(200):
    obs, reward, terminated, truncated, info = env.step(env.action_space.sample())
env.close()
```

```bash
python -m assistive_mujoco.env_viewer --env assistive_mujoco/ScratchItchJaco-v0   # needs a monitor
MUJOCO_GL=egl python tools/record_mujoco_video.py --out episode.gif               # offscreen, to a GIF
python -m assistive_mujoco.learn --seed 0 --out runs/<name>                       # PPO on ScratchItchJaco
python -m assistive_mujoco.learn --evaluate --model runs/<name>/model.zip
```

`--config <yaml>` trains another env; `configs/ppo_scratchitch_jaco_mujoco.yaml` is the example.

### The person's body

There are two bodies. The default is the original gym's, made of tubes. The other one has real legs, feet and buttocks:

![the tube body on the left, the body with real legs on the right](docs/images/body/whole.gif)

```bash
ASSISTIVE_BODY=real python my_task.py      # every task gets the body with real legs
```

or in code, for one person: `BodySize(shape='real')` from `assistive_mujoco.envs.human_creation`.

- **Use it for new work where cloth or a robot touches legs, feet or the seat.** On arms, chest and neck our tasks give the same results with both ([numbers](tools/body/RESULTS.md)).
- Say which body a result was made with, and never compare results across the two. All pictures in this README show the body with real legs.
- Joints, heights and arms are the same, so existing scripts run unchanged. Only a program that reads the size of a leg's geom as a radius has to change: a mesh has no radius.
- Shapes, weights and tests: [docs/mujoco-human.md](docs/mujoco-human.md#a-second-body-with-real-legs-feet-and-buttocks-card-375).

### The friction of cloth

MuJoCo's usual contacts let cloth slide far too easily when it is pressed and pulled slowly, as a sleeve is. With this switch it has the friction it is given:

```bash
ASSISTIVE_FRICTION=true python my_task.py      # scenes with cloth only; all others stay as they are
```

- **Use it for all new work with cloth.** It decides who succeeds: with the same scripts, a sleeve goes on in 50 % instead of 95 % of runs, a blanket covers 70 % instead of 97 %, a towel 72 % instead of 96 %. A bib (100 %) and taking sleeves off (90 %) hold ([numbers](tools/friction/RESULTS.md)).
- Say which friction a result was made with, and never compare results across the two.
- Results on this page and in the tables from before 23 December 2026 were made without it.

## Environments

The ids are `assistive_mujoco/<Task><Robot>-v0`. "+ Human" means there is also
`assistive_mujoco/<Task><Robot>Human-v0`, in which the person moves their head. In every env an
episode is 200 steps.

| Task | Jaco | PR2 | Baxter | Sawyer | Stretch | Panda | Status beside the original |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ScratchItch | yes | yes | yes | yes | yes | yes | Original physics. Jaco: arm response within 0.0028 rad; its peak forces on the person run higher. Other robots: kinematics compared, dynamics not |
| BedBathing | yes | yes | yes | yes | yes | yes | Ported; differences listed in section 11 of the migration notes |
| Feeding | yes, + Human | yes, + Human | yes, + Human | yes, + Human | yes, + Human | yes, + Human | Ported; reset observations match. Under random actions the Stretch and the Panda keep less food than the original's |
| Drinking | yes, + Human | yes, + Human | yes, + Human | yes, + Human | yes, + Human | yes, + Human | Ported; reset observations match. Under random actions the Stretch loses water faster than the original's |
| Dressing | yes | yes | yes | yes | yes | yes | A rebuild, not a physics port: the gown's left sleeve alone, as a MuJoCo flex. Forces are not comparable |
| ArmManipulation | yes | yes | yes | yes | no | yes | Ported. The original's Stretch env fails at its first step, so it is left out |

`assistive_mujoco/HumanTesting-v0` is a controllable person alone, without a robot. Under random
actions a controllable arm with a tremor can produce very large forces, here and in the original.

Not ported: the `*Mesh` envs (SMPL-X people), the cooperative `*Human` envs of ScratchItch,
BedBathing, ArmManipulation and Dressing, and camera observations. The cooperative envs that do
exist have not been trained (the trainer is single-agent). There is no GPU physics backend.

## Handover poses

`python tools/optimize_handover.py --object cup` searches for a comfortable arm pose in which a person
in bed can take a pill, cup or cane from a Stretch, with the port's human or with SMPL bodies (bring your own
SMPL files): [docs/handover.md](docs/handover.md).

![The arm moves to the pose found and the Stretch brings a cane, a cup and a pill](docs/images/handover.gif)

The search gives the first and the last pose. The motion between them is drawn in: it is not planned, not
simulated and not checked for collisions. Made with
`ASSISTIVE_BODY=real MUJOCO_GL=egl python tools/optimize_handover.py --object all --gif`.

## Learned policies

One network (12.7 M parameters) trained by DAgger from scripted teachers (`tools/rl_teachers.py`,
`tools/distill_dagger.py`) on 14 task and robot pairs, tested on 50 held-out seeds per pair
(130000–130049). Two training seeds:

| Task | Robots | Success, seed 0 / seed 1 |
| --- | --- | --- |
| Dressing | Baxter, Jaco, PR2, Panda, Sawyer | 74–88 % / 78–88 % |
| Feeding | Baxter, Jaco, PR2, Sawyer | 70–90 % / 70–90 % |
| ScratchItch | Baxter, PR2, Panda, Sawyer | 14–24 % / 12–34 % |
| ArmManipulation | Baxter | 52 % / 52 % |
| **All 14** | | **60.0 % / 61.3 %** |

Earlier RL runs on the same pairs and seeds (PPO and SAC seeded with demonstrations) reached 21.0 %.
Pairs with no working teacher (BedBathing, Drinking, most Stretch and ArmManipulation pairs) are not
covered. Force on the person is not part of the training objective; ArmManipulation's peak forces
are high (about 300 N mean peak). Details:
[docs/experiments/2026-12-15-dagger-generalist/RESULTS.md](docs/experiments/2026-12-15-dagger-generalist/RESULTS.md).

## Tests

```bash
pip install -e ".[mujoco,train,test]"
python -m pytest -q tests/mujoco            # without the long seed sweeps; see tests/README.md
python tools/env_sweep.py --out runs/sweep  # load, reset and step every env: API, space, seed counts
```

The tests that compare with PyBullet need `pip install -e ".[pybullet]"` and are skipped without it.
GitHub Actions runs `tests/mujoco` on Python 3.11 (with PyBullet, and `legacy/tests` too) and 3.12
(without).

## More processors: Google Colab and Grok

[`tools/colab`](tools/colab/README.md) runs an experiment on Colab machines and brings the rows back. Two machines with 8 processors each
run in parallel (checked on 28 December 2026); 98 % of 104 repeated sleeve runs gave the same answer as on the laptop.

[`tools/grok`](tools/grok/README.md) does the same on Grok cloud machines (4 processors each, four in parallel checked). An AI agent starts the
job there under strict rules, and rows are refused if it typed anything but our three commands. Within 10 N, 95 % of the same 104 runs gave the laptop's answer.

## Layout

| Path | What |
| --- | --- |
| `assistive_mujoco/` | the package, laid out like the original: [docs/mujoco-structure.md](docs/mujoco-structure.md) |
| `tests/mujoco/`, `tools/`, `configs/` | tests, check and report scripts, training configs |
| `docs/` | [what differs and why](docs/mujoco-migration.md), [contact](docs/mujoco-contact.md), [human model](docs/mujoco-human.md), [rendering](docs/mujoco-rendering.md), [handover poses](docs/handover.md) |
| `legacy/` | the PyBullet package, its tests and examples, and upstream's README |

The port still reads a few files from `legacy/assistive_gym` (the arm-limit model; the URDFs and
meshes its assets are built from), so use it from a checkout or an editable install.

## Credits

Assistive Gym is by Zackory Erickson and colleagues, MIT license ([LICENSE](LICENSE)). The tasks,
robot settings, human model and assets here are theirs or derived from theirs.

Z. Erickson, V. Gangaram, A. Kapusta, C. K. Liu, and C. C. Kemp, "Assistive Gym: A Physics
Simulation Framework for Assistive Robotics", ICRA 2020. <https://arxiv.org/abs/1910.04700>

```
@article{erickson2020assistivegym,
  title={Assistive Gym: A Physics Simulation Framework for Assistive Robotics},
  author={Erickson, Zackory and Gangaram, Vamsee and Kapusta, Ariel and Liu, C. Karen and Kemp, Charles C.},
  journal={IEEE International Conference on Robotics and Automation (ICRA)},
  year={2020}
}
```
