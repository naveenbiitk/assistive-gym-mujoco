# Weak-task benchmark progress

Goal: at least 50/100 original task successes on **both** unseen blocks for each weak pair. FeedingPR2, which already succeeded, is out of scope.

| Pair | Archived PPO | Matched PPO, primary | New controller, primary | New controller, replication | Mean episode peak, primary (PPO → geometric) |
|---|---:|---:|---:|---:|---:|
| FeedingJaco | 5/100 | 10/100 | 86/100 | 85/100 | 13.17 → 4.79 N |
| FeedingSawyer | 4/100 | 2/100 | 76/100 | 75/100 | 10.94 → 4.44 N |

The feeding controller keeps the spoon at its reset orientation and tracks a fixed offset below the simulated mouth with a damped Jacobian solve. It uses privileged simulator state, conditions only on current state, reads the original completion counter, and never changes task reward, success threshold, scene distribution, or physics. This is geometric feedback, not a learned policy or a hardware-ready controller.

The archived PPO columns use a different seed block; primary comparisons reran the uploaded PPO checkpoints with matching observation normalization and verified identical start hashes. The controller settings were frozen on seeds 151000–151015 (15/16 on both), then evaluated on primary 152000–152099 and replication 152300–152399.

## Verified rollout GIFs

![FeedingJaco delivers eight pieces](feeding-Jaco.gif)

![FeedingSawyer delivers eight pieces](feeding-Sawyer.gif)

Both are selected successes from the primary block (seed 152002), not representative success frequencies. The two full-episode traces match the benchmark rows exactly for delivery count, start hash, and peak simulated force.

## Reproduce

~~~bash
python -m pip install -e ".[mujoco,train]"
python -m tools.benchmark_weak_feeding --robot Jaco --first 152000 --count 100 --out jaco-primary.csv
python -m tools.benchmark_weak_feeding --robot Sawyer --first 152300 --count 100 --out sawyer-replication.csv
MUJOCO_GL=egl python -m tools.record_weak_feeding --robot Jaco --seed 152002 --out feeding-jaco.gif
~~~

Runtime: MuJoCo 3.17.0; Dot Cloud CPU. The force in the table is sampled simulator contact force, not a real-world safety bound.
