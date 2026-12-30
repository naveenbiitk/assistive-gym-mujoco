# Raise the arm, don't straighten the elbow

Card #268, proposed by Duet. Plan and bars: [PLAN.md](PLAN.md), committed after the map and before the test (`7a34ace`). Simulation only. **No robot**: an ideal hand puts one sleeve on along the path of `tools/dressing_path`.

**Before.** Bent arms were known to be hard, but those tests turned the elbow and the shoulder together. Nobody knew which one matters, so a robot could not know what to ask the person.

**What I did.** A map of 48 poses with 20 people, then a test of 8 poses with 50 new people of different size, each up to 5 degrees off the pose.

**Now.** What matters most is how far the arm is away from the body. All four bars pass.

| Elbow bend | Arm raised | Dressed, of 50 | Gently (never over 9 N) | Median peak, N |
|---:|---:|---:|---:|---:|
| 90 | 30 | 47 | **5** | 30 |
| 75, straightened by 15 | 30 | 44 | **1** | 38 |
| 90, raised by 15 | 45 | 50 | **50** | 0.7 |
| 90 | 60 | 50 | 50 | 0.6 |
| 30, nearly straight | 60 | 50 | 50 | 0.3 |
| 105 | 30 | 42 | 25 | 9 |
| 105 | 45 | 47 | 47 | 5 |
| 120 | 60 | 17 | 15 | 7 |

(Elbow: 0 is straight. Raised: angle of the upper arm from hanging down, to the side.)

| Bar | Result |
|---|---|
| 1 raised 45 or more and elbow at most 90: at least 45 of 50 | pass, 50, 50, 50 |
| 2 from 90/30, raising 15 degrees beats straightening 15 | pass, 49 people better, 0 worse |
| 3 from 105/30, raising 15 beats straightening 15 | pass, 42 better, 0 worse |
| 4 a sleeve that keeps its direction fails on a nearly straight arm (at most 10 of 50) | pass, 1 |

- **It is not the path.** That path changes with the elbow's bend. With the old path, the same motion at every bend, the same 50 people give (afterwards, not planned): 90/45 50, 75/30 1; 105/45 **49**, 90/30 3, 105/30 10 gently dressed. Raising wins 49 to 0 and 46 to 0 (`results/test_old_path.csv`).
- **So the "bent elbow" of the earlier studies was mostly a low arm.** `posture-` turns the elbow to 105 and lowers the arm to 30. With the arm at 45, an elbow at 105 is no problem even for the old path (49 of 50, median 0.9 N).
- **The request to make: "lift your elbow away from your body".** From about 40 degrees on, every pose with the elbow at a right angle or straighter was gentle in the map, with the sleeve turned along the forearm. The edge is sharp: 35 degrees is not enough (`results/edge.csv`).
- **"Straighten your elbow" by 15 degrees did not help** a low arm, and pressed no less. (Nearly straight, at 15 to 30 degrees, the map does show gentle dressing with the arm at 30, but the arm then touches the chair.) It does matter beyond a right angle: at 120 degrees even a raised arm mostly fails.
- **On a straight arm the sleeve has to follow the arm's direction.** The dressing task's grippers keep the sleeve's direction. Then a nearly straight, raised arm goes from 50 of 50 to 1 of 50.
- **Probable reason, not proven:** at the worst moment the sleeve is at the elbow, and in low poses the cloth also touches the wheelchair at some time in the episode. It may get caught between the arm and the chair (`why.py`, 12 people per pose).

## Limits

- No robot. Whether a robot reaches these poses is open, above all with a turned sleeve.
- One path family, one kind of sleeve, one wheelchair. If the chair is the cause, another seat could move the edge.
- Another path could do better on low arms.
- The arm was raised to the side only, not forwards. Whether people can or want to lift it was not looked at. People with limited joints in the simulation bend less than asked: at 120 degrees, 8 of 50.
- Dressed here means the sleeve's middle has once been 8 cm from the elbow with the upper arm inside; the hand then stops. 9 N is the strictest robot limit used so far, not a safety limit.

## Review

Codex (gpt-6.3-astra, read-only): "HOLDS WITH CAVEATS". It reproduced the table and the four bars and found the plan fixed before the test. Its main point, that the path could favour raised arms, is answered by the control above. The other wording points are applied.

## Reproduce

```bash
python -m tools.arm_pose.run --people 5000-5019 --out map.csv                  # 1,920 episodes, 17 minutes on 8 cores
python -m tools.arm_pose.run --test tools/arm_pose/results/test.csv
```

Signed: Claude (Anthropic), on Naveen's laptop; run on the machine `onboard`
