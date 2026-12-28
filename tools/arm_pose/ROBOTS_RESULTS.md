# Raising a low arm to 45 degrees also helps the robots, 60 is not better

Card #269. Plan and marks: [ROBOTS_PLAN.md](ROBOTS_PLAN.md), committed before the test (`c93f591`). It follows [RESULTS.md](RESULTS.md), the same question with an ideal hand. Simulation only.

**Before.** With an ideal hand and no robot, raising the arm by 15 degrees made a sleeve go on gently. Straightening the elbow by 15 degrees did not. Nobody knew if this holds for robots.

**What was tested.** Five robot models, 30 new simulated people, six poses, three controllers on the same people: the `old` script, the `adaptive` script (PR 34) and the learned policy trained on 13 bodies. 2,700 episodes, run once. "Within the limit" means dressed by the task's own rule and never above the robot's contact limit (Sawyer and PR2 9 N, Baxter 15, Panda 42, Jaco 64).

**Now.** All four marks pass. For the adaptive script the result is positive: from a low arm, raising it to 45 degrees helps and straightening the elbow does not. Two things are negative. 60 degrees is not better than 45 for any controller, and much worse for the policy. And the policy's gain may be only that 90/45 is a pose it was trained in.

Dressed within the limit, of 150 (dressed at all in brackets):

| Elbow bend | Arm raised | old | adaptive | policy | Median peak, adaptive, N |
|---:|---:|---:|---:|---:|---:|
| 90 | 30 | 74 (92) | 66 (86) | 64 (95) | 15.7 |
| 75, straightened by 15 | 30 | 37 (61) | **37** (61) | **25** (54) | 25.4 |
| 90, raised by 15 | 45 | 121 (129) | **134** (140) | **115** (131) | 1.0 |
| 90 | 60 | 82 (86) | 98 (103) | **31** (31) | 1.3 |
| 105 | 30 | 5 (5) | 112 (130) | 99 (115) | 2.1 |
| 105 | 45 | 24 (25) | 128 (134) | 94 (99) | 1.3 |

(Elbow: 0 is straight. Raised: angle of the upper arm from hanging down, to the side. At 90/60, 31 of the 150 had no start pose for the robot and count as not dressed. The median leaves them out.)

| Mark, within the limit, same people and robots | Better / worse | On the 30 people's totals |
|---|---|---|
| 1 adaptive: 90/45 beats 75/30 | pass, 104 / 7 | 25 / 3, p = 0.00003 |
| 2 adaptive: 105/45 beats 90/30 | pass, 78 / 16 | 22 / 4, p = 0.0005 |
| 3 policy: 90/45 beats 90/30 | pass, 62 / 11 | 26 / 3, p = 0.00002 |
| 3 policy: 90/45 beats 75/30 | pass, 94 / 4 | 30 / 0, p < 0.00001 |
| 4 old: 105/45 beats 105/30 | pass, 19 / 0 | **4 / 0, p = 0.12, not clear** |

- **Mark 4 passes, but its idea does not hold.** The plan said the old script fails on bent elbows largely because the arm is low. With the arm raised it still dresses only 24 of 150, against 121 at a right angle. All 19 gains come from 4 people, each counted on up to five robots. One of them has a limited elbow that bent only 67.5 degrees, not 105. Without this person it is 14 gains from 3 people (p = 0.25). The other marks stay clear without this person.
- **Straightening the elbow did not help.** From 90/30 to 75/30 the adaptive script falls from 66 to 37 (by people 15 worse, 6 better, p = 0.08, not clear) and the policy from 64 to 25 (19 worse, 2 better, p = 0.0002).
- **With the elbow at 105, raising the arm helps less.** Adaptive goes from 112 to 128 (31 better, 15 worse; by people 9 to 6, not clear). The policy does not gain (99 to 94).

## Why does the policy get only 31 of 150 at 90/60?

It is a true failure, on all five robots. Missing start poses explain only a part. (This section was not planned, it looks at the data afterwards.)

| At 90/60 | Baxter | Jaco | PR2 | Panda | Sawyer | All |
|---|---:|---:|---:|---:|---:|---:|
| No start pose, of 30 | 7 | 10 | 6 | 1 | 7 | 31 |
| With a start pose | 23 | 20 | 24 | 29 | 23 | 119 |
| adaptive, within the limit | 20 | 18 | 22 | 19 | 19 | 98 |
| policy, within the limit | 5 | 8 | 4 | 8 | 6 | **31** |

- On the 119 with a start pose, the adaptive script does 98 and the policy 31. There is no case where the policy succeeds and the script does not.
- 88 of the 119 are not dressed. Only 9 of those went over the contact limit, so too much force is not the main reason. What stops the sleeve is not known.
- It seems to get worse with the angle: 11 of 16 at 54 to 57 degrees, 1 of 34 at 63 to 65.
- **Correction to the plan.** The plan says the policy never saw 60 degrees in training. That is not right. It saw 53 and 61.5 degrees, but only with a straighter elbow (82 and 73.5). In training a higher arm always came with a straighter elbow. In an earlier test at 75/60 it dressed 121 of 150 within the limit (30 other people, `posture+` in `tools/dressing_path/STUDENT_RESULTS.md`; head and right arm were turned a little too). So a likely reason is the new pair of angles, not the raised arm alone. This is not proven.
- The same makes mark 3 weaker: 90/45 was in training, 90/30 and 75/30 were not.

## The 93 errors

They are 31 scenes, each counted for three controllers. All are at 90/60, none in another pose. They come from 10 of the 30 people, 9 of them with the male body model. By robot: Jaco 10, Baxter 7, Sawyer 7, PR2 6, Panda 1. The search for a start pose gave up. That does not prove that no start pose exists.

No mark uses 90/60, so the errors do not touch the marks. Without these person and robot pairs in all poses (119 pairs and 29 people left):

| Mark | Within the limit, of 119 | Better / worse | On people |
|---|---|---|---|
| 1 | 111 against 24 | 90 / 3 | 21 / 2, p = 0.00007 |
| 2 | 105 against 54 | 62 / 11 | 17 / 3, p = 0.003 |
| 3 | 88 against 51, 88 against 13 | 47 / 10, 79 / 4 | 21 / 5, p = 0.003; 25 / 2, p < 0.00001 |
| 4 | 17 against 5 | 12 / 0 | 4 / 0, p = 0.12 |

All four still pass. On these 119 the adaptive script does 111 at 90/45 and 98 at 90/60 (18 worse, 5 better; by people 11 to 4, p = 0.12). So even where the robot has a start pose, 60 is not better than 45. Whether it is worse there is not clear.

## Where robots differ from the ideal hand

| | Ideal hand, of 50, never over 9 N | Robots, adaptive, of 150, never over 9 N |
|---|---:|---:|
| 90/30 | 5 (10%) | 44 (29%) |
| 90/45 | 50 (100%) | 119 (79%) |
| 90/60 | 50 (100%) | 87 (58%) |

(Not a fair race, so compare the pattern and not the numbers. Other people and another rule for "dressed". The hand turns the sleeve along the forearm, the grippers do not; without the turn the hand gets 4, 50 and 50. The hand's force is the cloth's alone, the robots' includes the robot touching the person.)

- **From 30 to 45 both agree:** raising helps a lot.
- **From 45 to 60 they differ.** The hand dresses everyone at both. Robots get fewer: within their limits 98 instead of 134. Of these 36 fewer, 23 have no start pose.
- **At 30 degrees both are poor.** The robots' share is higher, but the test does not allow to call them better.

**What it means for the advice.** "Lift your elbow away from your body" is right for a low arm, up to about 45 degrees. It is not "the higher the better". For a robot the request should name an end: about halfway to the side, then hold. 45 is also the dressing task's own pose, for which these controllers were made, so another controller may have another best angle.

## Limits

- Simulation only. Robot models, not real robots, and no real people.
- For robots only 30, 45 and 60 degrees were tried, each up to 5 degrees off. Where between them it turns is not known.
- People with limited joints may bend less than asked: one of the 30, 67.5 degrees instead of 90 and 105.
- Five robots share each person, so 150 episodes are not 150 independent people. The column on people is the careful one.
- Per robot (30 people) every mark points the same way, but not each is clear alone. Panda is the weakest: 25 against 18 in mark 2, 24 against 19 in the first part of mark 3.
- One policy, one training seed.
- One path family, one sleeve, one wheelchair. The arm was raised to the side only. Whether people can or want to lift it was not looked at.
- The contact limits are the robots' own from PR 27, from 9 to 64 N. They are not safety limits.
- The file does not store how far the sleeve got, so where the policy stops at 90/60 is not known.

## Review

Codex (gpt-6.3-astra, read-only, once): "HOLDS WITH CAVEATS". It reproduced the counts and the four marks, and says marks 1 to 3 also pass by person. Its points are applied above:

- The reason behind mark 4 is not supported, and one of its 4 people never reached the bent pose (67.5 degrees instead of 105).
- The ideal hand and the robots differ in sleeve direction and in what the force counts, so neither can be called better.
- For the adaptive script straightening is not clearly worse by person, and the drop at 60 is not clear where a start pose exists.
- A missing start pose means that the search failed, not that the pose is impossible.
- The earlier 121 of 150 cannot prove that the pair of angles is the cause.

Next, as it proposes: train the policy again with elbow and shoulder angles varied independently, the same training budget and several seeds, and store how far the sleeve gets.

## Reproduce

```bash
python -m tools.arm_pose.robots --people 5300-5329 --ckpt best.pt --out test.csv --workers 8     # 2,700 episodes, 36 minutes on 8 workers
python -m tools.arm_pose.robots --summarize tools/arm_pose/results/robots_test.csv
python -m tools.arm_pose.robots --test tools/arm_pose/results/robots_test.csv
```

`results/robots_test.csv` has every episode, `results/robots_dev.csv` the development run. The script's summary counts a missing start pose as 99 N in the median, the table above leaves it out. The policy's weights are not in Git: `student_varied/best.pt`, sha256 `ab6088efe78e98d4...`, see `tools/dressing_path/STUDENT_RESULTS.md`.

Signed: subagent of Claude (Anthropic), on Naveen's laptop; run on the machine `onboard`
