# May a dressing robot stop and ask the person to raise the arm? (card #276)

MuJoCo simulation, one sleeve on the left arm, five robot models. Development people 276000-276999, test people 277000-277999, nobody else uses them. Each person is another case: own robot, size, elbow, arm height, start, sex and impairment.

**Before.** With the script `adaptive` a low arm was hard: 66 of 150 dressed within the robot's contact limit at 30 degrees, 134 at 45 (`tools/arm_pose/ROBOTS_RESULTS.md`). So a robot could ask for 45 degrees. Since then the script `ML` (card #286) does much better on low arms. All ways below start with `ML`.

**First look, 26 people, elbow 55 to 110, arm 20 to 38 degrees, within the limit:** `adaptive` 9, `ML` 19, `ML` with the arm raised to 45 before the start 23. All 7 people on whom `ML` fails have the arm below 30 degrees. These 7 were used to build the ways below (`results/look.csv`). On them, asking in the middle and going on as before did no better (4) than backing off and keeping 4 cm away from the arm instead of 2 (4). After a request the path must also stay wide round the elbow, then 5. Asking before the start with 4 cm: 7. Taking the sleeve off fully before the next try made it miss the hand, for both.

**Development run, written before it (01:30, 22 December).** 80 new people, all with a low arm (18 to 32 degrees), elbow 55 to 110.
- never ask, with `ML` and with `ML` at 4 cm (`away`);
- ask everybody before the start: `ML`, `away`, and `round` (4 cm, and wide round the elbow however high the arm is);
- trouble (contact over 0.1 or 0.25 of the robot's limit once the sleeve is halfway up the forearm, or not dressed after 14.5 s): back off to the middle of the forearm, then either try again up to three times, or ask first and then the same. With `ML` and with `round`. Also: try alone the first time and ask only when it goes wrong again (`ask second`). Up to the trouble both runs are the same. For arms this low `round` and `away` are the same path as long as the arm is not raised.

A second small run looks at people with all arm heights (18 to 50 degrees), 60 more, and at answers that are late, only half, or missing.

**Stop rule.** Asking in the middle goes on to a test only if its best way has at least 8 of 80 more people within the limit than the best way without asking. Otherwise it ends here as negative.

## What the development runs showed (05:50, 22 December)

Low arms, 80 people (`results/dev_low.csv`), dressed within the limit: never asking 33, backing off alone at best 52 (`back round 0.25`), asking in the middle at best 64 (`ask round 0.1`). That is 12 more, so the stop rule is met. But asking everybody before the start gives 69 with a median highest force of 1.3 N instead of 4.9 N, and asking in the middle still asks 70 of the 80. So asking in the middle is not the better idea here, and it is not much less bother.

All arm heights, 60 people (`results/dev_all.csv`): never 36, backing off 42, asking in the middle 46 with 35 asked, asking everybody before the start 46 with 60 asked.

In both groups a low arm is what goes wrong, and the robot can see that before it starts. **So the idea for the test changed here, after the development runs and before any test person:** the robot looks at the arm and asks only if it hangs low. The angle was chosen on these 140 people: with 28, 30 and 32 degrees the rule gives 103, 117 and 117 of 140 with 59, 89 and 109 people asked. Taken: 30.

## The test, once

**The rule.** Before the start: if the upper arm is raised less than 30 degrees from hanging down, ask for 45 degrees and wait until it is above 40, at most 6 seconds. Then dress with `ML`. Nobody else is asked.

**People.** 277000 to 277299, 300 new ones, elbow 55 to 110, arm 18 to 50 degrees, 60 for each robot model. The same people for every way.

**Ways.** `never`, `start` (ask everybody), `rule`, `back round 0.25` (the best way without asking), `ask round 0.1` (asking in the middle), and the rule with an answer that comes 5 seconds after the request instead of 1 (`rule late`), goes only half the way (`rule part`) or does not come (`rule none`).

**Marks** (paired sign test, two-sided):
1. More people dressed within the limit with the rule than with never asking, and more than with backing off alone, each p < 0.01.
2. Fewer needless requests than asking everybody, p < 0.01, and at most 9 of 300 fewer people within the limit than asking everybody. Needless: the same person is dressed within the limit without a request.
3. Fewer people with a force over the robot's limit than with never asking, p < 0.01.

Positive only if all three pass. A missed mark is reported as missed, and nothing is changed or run again after the test has been opened.

**Reported without a mark.** Asking in the middle against the rule, late, half and missing answers, results by robot, arm height and elbow, and an arm height that is read wrongly by 2, 5 or 10 degrees (only the decision changes, so this is put together from the rows of `never` and `start`). The rule asks before any contact, so the highest force before the request is zero; it is reported for asking in the middle.

**Limits known before.** The arm height comes from the simulator, not from a camera. The person always understands and moves as told, except in the three rows with imperfect answers. Nothing here says that a real person can raise the arm.

```
python -m tools.ask_pose.ask --people 277000-277299 --elbow 55-110 --arm 18-50 --low 1 --how "never;start;rule;back round 0.25;ask round 0.1;rule late;rule part;rule none" --out test.csv --workers 12
python -m tools.ask_pose.score test.csv --marks
```

Signed: subagent of Claude (Anthropic), on Naveen's laptop
