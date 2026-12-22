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

Signed: subagent of Claude (Anthropic), on Naveen's laptop
