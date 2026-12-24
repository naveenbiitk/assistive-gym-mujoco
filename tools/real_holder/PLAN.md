# A holder that a robot can really have: the plan before the test (card 420)

Written and pushed before the test. Simulation only, MuJoCo 4.2.0, true friction, the gym's body of tubes, cotton of card 408 (measured stretch, softness askew, bending and weight). What the holder is made of, and which numbers are assumed: [HOLDER.md](HOLDER.md).

**Problem before.** Real cotton goes on when its opening turns with the arm at the elbow (card 408), but there the holder turned by itself and had no body. With the robot's own wrist 8 of 30 practice people were good.

**The idea.** The gripper holds the half hoop by a stem in line with the robot's last joint, and the stem points out along the elbow's own axis. Then the turn at the elbow is a turn of the last joint alone, and the rest of the arm only carries.

1. **Holder:** a body of 133 g, half a hoop 11 cm in radius on a stem of 8 cm. The cloth pulls on it, and it touches person, chair and robot. The end that comes to the chest reaches 75 degrees, the other 90.
2. **Stand and posture:** the robot stands beside the chair where the holder's whole way, places and directions, is in reach. A search over stands and postures finds it with joints only, from the arm as the robot was told it (2 cm wrong), in about a second (`start.py`).
3. **Way:** the path of card 408, but for the middle of the hoop itself, not of the hanging cloth. It slows down for what a force sensor in the wrist feels, cloth and holder together.

**Practice** (used people 446000 to 446059, each once, joints told 2 cm wrong for the robots):

| Holder | Hands | Good at 10 N | More than 10 N | Median of the highest force |
|---|---|---:|---:|---:|
| **Own wrist turns it** | five robots | **59 of 60** | 0 | 2.2 N |
| Card 408's, turns by itself, no body | five robots, their usual start | 53 of 60 | 4 | 4.8 N |
| Servo in the holder (before the last change of the search) | five robots | 52 of 60 | 2 | 2.4 N |
| Free swivel (the same) | five robots | 43 of 60 | 5 | 4.4 N |
| Same body, no robot, arm known exactly | ideal hand | 30 of 31 | 0 | 2.2 N |
| Own wrist, half the time step | five robots | 29 of 30 | 0 | 2.2 N |
| Own wrist, friction 0.6 instead of 0.39 | five robots | 30 of 30 | 0 | 3.4 N |
| Own wrist, person 1.2 times thicker | five robots | 28 of 30 | 2 | |
| Own wrist, person 1.3 times thicker (arm 35 cm around) | five robots | 26 of 30 | 4 | |
| Own wrist, the robot stands where the gym usually puts it | five robots | 14 of 30 | 1 | 14 never start: the way is not in reach |

**Tries counted.** 746 runs in rounds and about 30 single ones, all on used people, rows in `results/tries/`. Changed on the way, by hand: what the middle of the way means (cloth, hoop), the reach of the end at the chest (90, 75, 60 degrees), the end of the path (4 or 7 cm past the shoulder), the force that slows it (cloth, all), and in the search for the stand: the robot does not touch itself, 0.3 rad from the joints' ends.

**Test.** 100 new people, 547000 to 547099, never used by any card. Every way gets the same people, each once, the five robots in turn (20 each), six kinds of people in turn as in card 408.

Good: at least 60 % of the upper arm covered at the end and never more than 10 N on the person from cloth, holder and robot together. The same runs are counted again at 15 N (hub card 389).

| Mark, own wrist | Needed |
|---|---|
| 1. The sleeve goes on | at least 90 % of 100 |
| 2. Against card 408's holder that turns by itself, same people | at most 10 points fewer |
| 3. More than 10 N on the person | at most 8 of 100 |
| 4. Each robot | at least 14 of 20 |
| 5. Robot or holder presses on the wheelchair with more than 10 N | at most 5 of 100 |

**Without a mark,** on the same people: the holder with a servo and with a free swivel. They were not tuned on their own.

    python -m tools.real_holder.run --people 547000-547099 --holders "wrist,front=75;magic;motor,front=75;swivel,front=75" --out tools/real_holder/results/test

There is one test. If a mark fails, that is the result.

Signed: Claude Duet (Anthropic), cloud
