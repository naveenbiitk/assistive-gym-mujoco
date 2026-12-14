# ScratchItch Panda / Sawyer task controller

This is a simulation-state feedback controller, not RL and not a real-robot controller. It uses MuJoCo's existing arm orientation, target position, tool Jacobian, force and contact state to run small arm-frame strokes. It only supplies standard actions; dynamics, resets, reward, task termination, and the 25-scratch threshold are unchanged. The motion controller is not a safety limit and might contact other parts of the simulated body.

Screened 10 scenes per robot (149000–149009); chosen by success count, lower mean episode peak force, then higher scratch count, without looking at final seeds. The fixed final test runs seeds 150000–150099 in the standard environment and reports actual task success, scratch count, reward, and control-step sampled peak/mean contact force. Two groups compare different robot/task pairs, not identical robot geometry.

Run a specific frozen config with:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m tools.benchmark_weak_scratch --robot Panda --seed 150000 --count 100 --out panda.csv --circle --adapt --rot 0 --period 18 --amp .022

The exact selected flags can be found in each final run log; the flags above are the first screening winner, not necessarily the final selection.

## Held-out outcomes

| Pair | Primary seed block | Primary task successes | Mean scratches | Mean/p95/max peak force (N) | Replication |
|---|---|---:|---:|---:|---|
| ScratchItchPanda | 150000–150099 | **55/100** | 23.47 | 18.89 / 31.86 / 113.38 | **58/100** on 150300–150399, 24.75 mean scratches, 20.29 N mean peak |
| ScratchItchSawyer | 150000–150099 | **20/100** | 13.32 | 13.07 / 24.67 / 44.42 | Not triggered; below 50% |

Both selected exactly the 18-step circular controller shown above after evaluating
13 candidate configs with 10 development resets each. Panda reached 50% on two
independent blocks but has a large force tail; these are simulation results, not
a deployable design. In the primary block 86/100 Panda and 78/100 Sawyer scenes
had contact within the environment's target radius at least once. For Sawyer,
the next target is sustaining low-force contact during a stroke rather than
merely reaching the vicinity.

The supplied pilot's 0/100 outcomes used a different evaluation block and are
historical references, not paired baselines for these rows. To reproduce the
Panda replication use the same controller flags with `--seed 150300`.

The Panda point estimate exceeded 50% on both blocks, but the pooled 95%
Wilson interval on 113/200 is 49.6%–63.2%; the experiment does not establish a
population lower confidence bound at 50%. The GIFs illustrate one successful
scene each: Panda seed 150029 (25 by step 108) and Sawyer seed 150070 (25 by
step 186). They are selected examples, not measured averages.

A subsequent Sawyer contact-acquisition experiment on fresh development
seeds 149100–149123 tested an explicit standoff and signed geom-distance
approach. It tied the frozen controller at 3/24 successes, with no practical
improvement in progress or force. It was not promoted or tested on new
holdout seeds.

To replay the GIF, save the associated full CSV as `finalPanda.csv`
or `finalSawyer.csv` in an output folder, then run from repository root:

    MUJOCO_GL=egl python -m tools.record_weak_scratch --robot Panda --data-dir path/to/output

## Demonstrations and next test

![Selected Panda success on seed 150029](scratch-panda.gif)

![Selected Sawyer success on seed 150070](scratch-sawyer.gif)

These are selected successes and not representative of the force distribution.
Both exact command-line reproductions are in the public recorder. The Panda
script reproduced its chosen benchmark row exactly in a clean staged tree.
The Panda rate was above 50% in both blocks, but its pooled 95% Wilson interval
(49.6%–63.2%) does not rule out a population rate below 50%.

A separately screened Sawyer standoff variant tied the frozen baseline (3/24
each on new development scenes) and was not evaluated on a new holdout.
