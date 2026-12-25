# Sleeve off with a planned posture, second test: plan and marks (card 419)

Written before the second test and after the first one, which **missed its main mark**: 265 of 286 new people good against 259 with the script (8 better, 2 worse, p = 0.11), 8 people pressed over 10 N by the robot itself against 20 (5 allowed). That result stays as it is (`results/test_off.csv`,
marks in [OFF_PLAN.md](OFF_PLAN.md)). This is a test of a repaired method on other people, not a second try on the same ones.

## What was wrong

1. **The arm could slip off its plan** (549098). It moved the hand first and the rest of the arm beside that. With seven joints that can end in another posture with the same hand. Now the joints follow the plan directly while the hand is empty.
2. **It took plans that were hardly better** than the script's own way (549103: 2.3 cm of room instead of 2.4, then 28 N). Now a plan has to give at least 5 mm more.
3. **Plans that do not reach the end of the path** were too cheap (549283: the sleeve stayed on). Now they cost more, and it looks again at the elbow.
4. It does not begin where even the best posture has a link closer than 1 cm (before: 0) to where it is told the person is, or the gripper touching.

## Used people, repaired method

The 193 practice people and the 286 of the first test, now used: 448 good against 432 with the script, 16 better, 0 worse. Over 10 N by the robot itself 7 against 29; in 5 of the 7 the arm's mount already presses more than 10 N before the robot moves. The repairs were found on ten people of the first test.
About 200 more runs, about 900 in all.

## The test

People 550000 to 550599, never used, once. Everything else as in [OFF_PLAN.md](OFF_PLAN.md). Where the method asks for no plan, its run is the script's step for step (213 of 213 in the first test), so it is run once and counted for both (`--quick`).

```
ASSISTIVE_FRICTION=true python -m tools.posture.off_run --test --quick --people 550000-550599 --ways "script;plan" --out tools/posture/results/test_off_2.csv
```

Marks, stricter because it is the second look (p < 0.025 instead of 0.05):
1. **Good more often at 10 N** than the script, sign test p < 0.025.
2. **The robot itself presses over 10 N in at most a quarter as many people**, without those whom it already presses with more than 10 N before it moves (`before_n`: the mount of the Jaco or Panda stands against the arm; no posture helps there). Their number is given beside it.
3. **At most 6 people** (1 %) good with the script and not good with it.
4. **Good more often at 15 N**, p < 0.025.

Whatever comes out, both tests are reported and there is no third one in this card.

Signed: Claude Duet (Anthropic), cloud
