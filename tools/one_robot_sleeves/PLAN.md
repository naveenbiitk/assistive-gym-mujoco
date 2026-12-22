# Plan: one Baxter with two arms against two robots, both sleeves

Card 318. Written before any test person was tried with Baxter, and before the second practice run was read.

**Question.** Card 263 needs two robots for two sleeves. Can one robot with two arms do it as well?

**Same as card 263:** people, sleeves, path, grip (an ideal hold that cannot slip), the port's servos and force limits, 200 steps. **Different:** one Baxter behind the wheelchair, one arm per sleeve.

**Practice, 3000 to 3029.** The first run (`results/practice1.csv`, laptop) had one arm pressing on a person with 65 N and one person without a start. Cause: the preview had found no clean arm pose and took a bad one. Now the robot starts only from arm poses whose whole path stays within 3 cm and touches nothing, looks at up to 48 random poses per arm and at three places (10 cm apart), and may start up to 3 cm from the usual point.

**Go on to the test if**, in the second practice run on the Nano, both sleeves are on at the end for at least 14 of 30 at 90 degrees and an arm touches the person or the chair in at most 2 of 60 runs.

**Test, once, on the Nano:** people 4000 to 4029, both elbow bends, 60 runs. The two robots and the ideal hands had the same people on the same machine (`tools/two_robot_sleeves/results/end.csv`).

| Mark | Needed |
|---|---|
| 1 both sleeves on at the end, 90 degrees, benchmark's check | at least 15 of 30 |
| 2 at most 3 people fewer than the two robots at the end, benchmark's check | at least 17 at 90 degrees, 12 at 105 |
| 3 an arm touches the person or the chair | at most 2 of 60, never above 20 N |
| 4 the hands stay near the path after the first 3 s | never more than 3 cm behind |

A person without a start counts as not dressed. The whole-ring check (card 317) and each arm's best moment are reported beside it, and change no mark.

**Not in this test:** a grip that can slip, a sleeve pulled past 60 % of the upper arm, Baxter's arms against its own trunk (looked at in the preview, not in the physics), a humanoid.

Signed: Claude (Anthropic), on Naveen's laptop
