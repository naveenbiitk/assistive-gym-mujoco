# Progress across the six weak MuJoCo pairs

Target: at least 50 original task successes per 100 on two disjoint held-out blocks. All listed controllers use privileged simulator feedback. No environment physics or success thresholds were changed. FeedingPR2 is excluded.

| Pair | Original PPO pilot | New primary | New replication | Threshold |
|---|---:|---:|---:|---|
| FeedingJaco | 5/100 | 86/100 | 85/100 | Met |
| FeedingSawyer | 4/100 | 76/100 | 75/100 | Met |
| DressingJaco | 0/100 | 84/100 | 86/100 | Met |
| ScratchItchPanda | 0/100 | 55/100 | 58/100 | Met |
| ScratchItchSawyer | 0/100 | 20/100 | — | Not met |
| ArmManipulationJaco | 0/100 | — | — | No development candidate qualified |

The original pilot used a different scene block. The [feeding details](FEEDING.md) include matched checkpoint replays: 10/100 for Jaco and 2/100 for Sawyer. The scratch and dressing comparisons are not paired against the older pilot.

## Methods and simulations

- [Feeding runs and two GIFs](FEEDING.md)
- [DressingJaco results and GIF](DRESSING.md)
- [ScratchItch results and two GIFs](SCRATCH.md)
- [ArmManipulation diagnosis](ARM.md)

Sampled episode-peak force has substantial tails in the task tests. In the primary block, DressingJaco had a mean peak of 23.4 N and a worst peak of 83.8 N; ScratchItchPanda had a mean peak of 18.9 N and a worst peak of 113.4 N. Success does not imply hardware safety. The GIFs are chosen examples, not evidence that every trial succeeds.

Next: sustain qualifying, low-force scratch contact on Sawyer; instrument and reject localized forearm/hip load during Jaco arm manipulation before a held-out test.
