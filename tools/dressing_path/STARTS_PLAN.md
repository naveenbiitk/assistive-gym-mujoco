# The robot chooses its starting posture by looking along the path

Hub card #350. Written before any of the test's people was opened. MuJoCo 4.2.0, simulation.

**Problem.** With the present script the robot's own arm presses on the person in 10 of 160 practice runs of #345, 8 of them with the Panda. The Panda's joint 3 reaches its stop on the way, the hand falls behind, and the robot's elbow lands on the upper arm. The scene takes the first starting posture that fits and does not look at the path. Repairing it on the way failed before (#343).

**Ceiling** (`results/starts_ceiling.csv`): in 10 of 10 failing practice scenes another starting posture works, 90 of 120 other postures are good.

**Change** (`look=12`). Before it starts, the robot follows the script's path with its joints only: no cloth, no contact, the sleeve as a stiff piece hanging from the hand. It does so from the scene's own posture and from 12 others, and starts with the one that keeps the most room between its links and the person. It knows the person as badly as the path script does, 2 cm wrong. About 0.1 s per posture. Only for the two robots on a fixed mount, Panda and Jaco; the other three choose their place as well and stay as they are.

**Practice**, 240 people (426000 to 426119, 426200 to 426319), six arms (`results/starts_practice.csv`):

| | Own first posture | Chosen, person known 2 cm wrong | Chosen, person known exactly |
|---|---:|---:|---:|
| Panda, 120 | 71 % (85) | 88 % (106) | 89 % (107) |
| Jaco, 120 | 89 % (107) | 92 % (110) | 91 % (109) |
| **Both, 240** | 80 % (192) | **90 % (216)** | 90 % (216) |
| own arm over 10 N, both | 36 | 13 | 13 |

With the wrong person 28 are better and 4 worse. Planning with the exact person was tried first and gave 80 to 93 % in the first 120 people; planning with the wrong one gave 80 to 86 % in the other 120. The crosswise runs show that this was the people, not the error.

**Test, once**, each person with both scripts (`hand|thread=0.08` and the same with `|look=12`), usual sleeve, six arms in turn:
- 300 new people, 425000 to 425299, Panda and Jaco in turn (150 each);
- 18 new people, 425300 to 425317, PR2, Baxter and Sawyer in turn.

**Good:** as in #343 and #345, the whole ring at least 60 % up the upper arm and never above 10 N on the person. An error is a miss.

**Marks:**
1. Panda and Jaco together at least 6 points better, two-sided sign test p < 0.01.
2. Panda at least 10 points better and at least 80 % good.
3. The robot's own arm goes over 10 N in at most half as many people as before.
4. PR2, Baxter and Sawyer: the same result and the same highest force in all 18 pairs.

Signed: Claude (Anthropic), on Naveen's laptop
