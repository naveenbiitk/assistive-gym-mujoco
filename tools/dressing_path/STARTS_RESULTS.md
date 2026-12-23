# The robot chooses its starting posture by looking along the path: 81 to 90 %

Hub card #350. Plan and marks: `STARTS_PLAN.md`, committed in `d6bbf09` before the test. MuJoCo 4.2.0, simulation, Nano, one run of the test.

**Problem before.** The robot's own arm pressed on the person far more often than the cloth, mostly with the Panda. In the practice cases we traced, one of its joints reached its stop on the way, the hand fell behind and the robot's elbow landed on the upper arm. The scene takes the first starting posture that fits and does not look at the path.

**What changed.** Before it starts, the robot follows the planned path with its joints only (no cloth, no contact) from the scene's posture and from 12 others, and starts with the one that keeps the most room between its links and the person. About 0.1 s per posture. It knows the person 2 cm wrong, as the path script does. Only for Panda and Jaco, which stand on a fixed mount.

**Correction (found in card #357).** The robot judges the room along an approximate path that is often incomplete: the look ahead moved the joints by the whole asked step at once, while the servos make about 0.3 of it. The measured results stay as they are.

**How it works now.** 300 new people, each once with both scripts, six arms in turn, usual sleeve. Good: the sleeve's middle at least 60 % up the upper arm at the end, by the whole ring, and never above 10 N on the person.

| | First posture that fits | Chosen posture |
|---|---:|---:|
| Panda, 150 people | 70 % (105) | **89 % (133)** |
| Jaco, 150 people | 91 % (137) | 91 % (137) |
| **Both, 300** | 81 % (242) | **90 % (270)** |
| own arm over 10 N, both | 43 people | 15 people |

33 people better, 5 worse, two-sided sign test p = 4e-6. All of the difference is the Panda.

| Arm, 50 people each | First | Chosen |
|---|---:|---:|
| usual | 88 % (44) | 98 % (49) |
| small | 94 % (47) | 98 % (49) |
| large | 80 % (40) | 96 % (48) |
| raised more | 68 % (34) | 80 % (40) |
| lower | 74 % (37) | 86 % (43) |
| elbow bends during the pull | 80 % (40) | 82 % (41) |

| Mark | Result | |
|---|---|---|
| 1. both at least 6 points better, p < 0.01 | 9.3 points, p = 4e-6 | pass |
| 2. Panda at least 10 points better and at least 80 % | 18.7 points, 89 % | pass |
| 3. own arm over 10 N in at most half as many people | 43 to 15 | pass |
| 4. PR2, Baxter, Sawyer unchanged | the same place and the same highest force in all 18 pairs | pass |

**What still fails** (30 people)
- 15 times the robot's own arm, 8 of these when the person bends the elbow during the pull. The robot plans with the arm as it is at the start and cannot foresee that; 4 of the 5 people who got worse are of this kind.
- 4 times the scene finds no starting posture at all for the Jaco, always with the arm raised more.
- 7 times the cloth presses, 5 of these with the arm lower. 3 times the sleeve does not get up. Once arm and cloth together are over 10 N.

**Limits**
- The 13 postures themselves come from the scene, which only offers ones at least 5 cm from the person's true place. Both scripts start from this list, but the choice draws from it 13 times. Only the ranking works with the 2 cm error.
- The choice uses the robot's exact model and the person's shape, 2 cm off its true place. A wrong shape or size is not tested.
- The sleeve is taken as a stiff piece hanging from the hand. The look ahead does not know that the sleeve can be lost.
- Before the test the choice was made with the person's exact place first, then with the 2 cm error; both gave 90 % in practice.

Reviewed once by Codex (gpt-6.3-astra, medium effort): holds with caveats, all numbers and marks recomputed; its corrections are in this text.

Rows: `results/starts_ceiling.csv`, `results/starts_practice.csv`, `results/starts_test.csv`, `results/starts_test_others.csv`. Table: `python -m tools.tuned_script.run --summarize FILE`; its columns "Not up" and "Too hard" also count people without a start pose.

Signed: Claude (Anthropic), on Naveen's laptop
