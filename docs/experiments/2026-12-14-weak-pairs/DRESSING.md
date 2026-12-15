# DressingJaco simulation-only controller

The controller uses damped least-squares joint commands from the end-effector
Jacobian. It estimates the gripper-to-sleeve-ring offset on reset, approaches
a point just beyond the hand, then sweeps along the forearm and upper arm. A
bounded correction uses the current simulated ring position. The preferred
candidate sends zero incremental action after the environment's own 0.40 m
success predicate is reached; simulation continues through all 200 steps.
Cloth, contact solver, environment reward, and success conditions are unchanged.
The benchmark observes live simulator body and cloth state and is not a
deployment policy. Sampled peak forces count robot plus cloth contacts in
newtons, unlike the archived task pilot's legacy scaled and filtered metric.

With the repository installed using its MuJoCo training extras:

~~~bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m tools.benchmark_weak_dressing --hold --first 154000 --n 100 --out block1.csv
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m tools.benchmark_weak_dressing --hold --first 154300 --n 100 --out block2.csv
MUJOCO_GL=egl python -m tools.record_weak_dressing --seed 154000
~~~

Development 152000–152003 had 4/4 successes with no hold. The stop-on-success
variant was chosen before observing its independent evaluation block, after
observing high force while the no-hold controller kept moving past success.
The no-hold 153000 block is an ablation, not an independent replication of
the preferred controller. The archived PPO's 0/100 is a separate seed set
and should not be described as a paired result.

The front-view demonstration is a selected successful trajectory (154000),
not representative of the force distribution. It first crossed the stock
success threshold at step 146, with final best progress 0.581763 m and
2.724623 N peak on that episode. Other episodes can generate substantially
larger peaks; not suitable as a hardware controller. The demo shows from
reset through step 156 at accelerated playback; the 200-step evaluation
continues after the animation ends.

Execution used single-threaded processes, with each 100-seed block nominally split at
its 60th episode. The two portions are equivalent to running the listed
full commands. To shard a block beginning at seed S:
start one process with `--first S --n 60` and another with
`--first S+60 --n 40`. Use `merge.py S 100 combined.csv head.csv tail.csv`
to reject missing seeds and any contradictory accidental overlap.

## Held-out results

| Block | Stock task success | Mean episode peak | p95 episode peak | Maximum episode peak |
|---|---:|---:|---:|---:|
| 154000–154099 | 84/100 | 23.40 N | 63.63 N | 83.84 N |
| 154300–154399 | 86/100 | 26.55 N | 75.73 N | 96.05 N |

![DressingJaco simulation success on held-out seed 154000](dressing-jaco-front.gif)

The selected GIF is successful and low-force, while the full benchmark has a large force tail.

| Frozen hold controller seeds | Success | Mean progress | Peak force mean / p95 / max |
|---|---:|---:|---:|
| 154000–154099 | 84/100 | 0.476 m | 23.40 / 63.63 / 83.84 N |
| 154300–154399 | 86/100 | 0.488 m | 26.55 / 75.73 / 96.05 N |

Pooled: 170/200 successes and 95/200 episode peaks over 20 N. The two blocks
were evaluated in concurrent single-threaded shards, taking about 4m49s
and 4m01s elapsed from their first CSV creation to merge respectively.
The checked-in clean evaluator replayed seed 154000 with byte-identical
CSV output relative to the benchmark row.
