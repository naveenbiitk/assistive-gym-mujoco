# The robot's base fitted to the person

Hub card #353. Written before any of the test's people was opened. MuJoCo 4.2.0, simulation.

**Problem.** With half the range in every joint the person's forearm sticks out further, and the hand rests on the base of the Jaco on the wheelchair before the robot moves: 0 mm of room with the arm lower, a healthy arm has 14 to 16 cm. No path and no starting posture can repair that. With the Panda 8 to 43 mm are left.

**Practice**
- 60 people, Jaco (`results/mount_places.csv`). Base 5 cm forward: limited arms 62 % (37) to 92 % (55), but healthy arms 95 % (57) to 87 % (52). Outwards or 10 cm did less for the limited arms or more harm. So the place has to depend on the person.
- Rule: the base goes 5 cm forward if the arm at rest is closer than 8 cm to the base or first link. The 8 cm were read from 12 people per arm and robot (healthy arms start at 85 mm).
- 120 other people, Panda and Jaco (`results/mount_practice.csv`), with the starting posture of #350: limited arms 71 % (85) to 92 % (111); without either change 62 % (74). Healthy arms 91 % (109), all runs the same with and without the rule.

**The test, once.** 240 new people (432000 to 432239), Panda and Jaco in turn, six arms. Each person: limited movement (`limits=0.5`) with nothing, with the chosen posture (`look=12`), and with posture and fitted mount (`fit=0.08|look=12`); healthy (`healthy=1`) with the posture, without and with the fitted mount.

Good: the sleeve's middle at least 60 % up the upper arm at the end, by the whole ring, and never above 10 N on the person. An error is a miss.

**Marks**
1. Limited movement: the fitted mount is at least 12 points better than the chosen posture alone, two-sided sign test p < 0.01.
2. Limited movement: the robot is over 10 N on the person in at most half as many people as with the posture alone.
3. Limited movement with both changes is at most 5 points below the same people with a healthy arm.
4. Healthy arm: the fitted mount costs at most 2 points.

Known limit: the rule uses the exact room between arm and base. That is what someone who mounts the robot can measure; it is not what the robot sees.

Signed: Claude (Anthropic), on Naveen's laptop
