# The robot's base fitted to the person: limited movement 62 to 90 %

Hub card #353. Plan and marks: `MOUNT_PLAN.md`, committed in `e729ffb` before the test. MuJoCo 4.2.0, simulation, laptop, one run of the test.

**Problem before.** With half the range in every joint, people were dressed less often because "the robot's own arm presses". For the Jaco this was not the moving arm but its **base on the wheelchair**: the forearm sticks out further and the hand rests on the base before the robot moves. Choosing among 13 starting postures changed nothing for these people (#351).

**What changed.** The base goes 5 cm forward if the person's arm at rest is closer than 8 cm to it. That moves it for 131 of the 240 people with limited movement and for nobody with a healthy arm (counted afterwards by placing everyone once more; 3 and 4 people have no starting posture). The robot also chooses its starting posture (#350).

**Correction (found in card #357).** The robot judges the room along an approximate path that is often incomplete: the look ahead moved the joints by the whole asked step at once, while the servos make about 0.3 of it. The measured results stay as they are, and so does the finding about the mount, which the robot does not look ahead for.

**How it works now.** 240 new people, Panda and Jaco in turn, six arms, the same people in every column. Good: the sleeve's middle at least 60 % up the upper arm at the end, by the whole ring, and never above 10 N on the person.

| | Limited, nothing | Limited, chosen posture | Limited, posture and mount | Healthy, chosen posture |
|---|---:|---:|---:|---:|
| Panda, 120 | 60 % (72) | 79 % (95) | **84 % (101)** | 92 % (110) |
| Jaco, 120 | 63 % (76) | 63 % (76) | **95 % (114)** | 97 % (116) |
| **Both, 240** | 62 % (148) | 71 % (171) | **90 % (215)** | 94 % (226) |
| robot over 10 N, both | 87 people | 64 | **20** | 9 |

Fitted mount against posture alone: 45 people better, 1 worse, two-sided sign test p = 1e-12. Both changes against nothing: 70 better, 3 worse.

| Arm, 40 people each | Limited, nothing | Posture | Posture and mount | Healthy, posture |
|---|---:|---:|---:|---:|
| usual | 78 % (31) | 98 % (39) | 98 % (39) | 95 % (38) |
| small | 88 % (35) | 100 % (40) | 100 % (40) | 100 % (40) |
| large | 62 % (25) | 78 % (31) | 82 % (33) | 100 % (40) |
| raised more | 90 % (36) | 98 % (39) | 98 % (39) | 75 % (30) |
| lower | 38 % (15) | 40 % (16) | **98 % (39)** | 100 % (40) |
| elbow bends during the pull | 15 % (6) | 15 % (6) | **62 % (25)** | 95 % (38) |

| Mark | Result | |
|---|---|---|
| 1. limited movement: at least 12 points better than the posture alone, p < 0.01 | 18.3 points, p = 1e-12 | pass |
| 2. limited movement: robot over 10 N in at most half as many people | 64 to 20 | pass |
| 3. limited movement at most 5 points below the healthy arm | 4.6 points | pass, narrowly |
| 4. healthy arm: costs at most 2 points | all 240 pairs the same | pass |

**What still fails** (25 people): 20 times the robot's own arm presses, 13 of these with the Panda when the person bends the elbow during the pull. 3 times the scene finds no starting posture, once the cloth presses, once the sleeve is not up.

**Limits**
- "Healthy, chosen posture" and mark 3 say the two groups are close, not that they are equal: 13 people do better with limited movement, 24 worse.
- The rule uses the exact room between arm and base before the start. Someone who mounts the robot can measure that; the robot does not see it here.
- One other place, 5 cm forward, and one distance, 8 cm, both read from practice. For the Panda alone the mount's gain is small (7 better, 1 worse, p = 0.07).
- The base's place came from the original scene. On a real wheelchair the mount would be fitted anyway; the point is how much depends on it.

Reviewed once by Codex (gpt-6.3-astra, medium effort): holds with caveats, all numbers and marks recomputed; its corrections are in this text.

Rows: `results/mount_places.csv`, `results/mount_practice.csv`, `results/mount_test.csv`.

Signed: Claude (Anthropic), on Naveen's laptop
