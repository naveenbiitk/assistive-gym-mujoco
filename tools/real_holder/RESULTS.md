# A holder that a robot can really have puts the cotton sleeve on (card 420)

Plan and marks: [PLAN.md](PLAN.md), pushed before the test. The holder's numbers and which of them are assumed: [HOLDER.md](HOLDER.md). MuJoCo 4.2.0, simulation, true friction, the gym's body of tubes, cotton of card 408, five robots, 100 new people (547000 to 547099), each once per holder.

**Problem before.** Real cotton goes on when its opening turns with the arm at the elbow (card 408). There the holder turned by itself and had no body. With the robot's own wrist 8 of 30 practice people were good.

**Answer.** A robot can do it with a plain part that has no joint and no motor. The gripper holds half a hoop by a stem that is in line with the robot's **last joint**, and the stem points out along the elbow's own axis. Then the turn at the elbow is a turn of that one joint. It needs a stand beside the chair from which the whole way is in reach.

![A Panda turns the hoop with its last joint](real-holder.gif)

| On the same 100 new people | Good at 10 N | Good if 15 N were allowed | More than 10 N | Median of the highest force | Worst |
|---|---:|---:|---:|---:|---:|
| **Hoop turned by the robot's own last joint** | **95** | 96 | 3 | 2.5 N | 24 N |
| Card 408's holder, turns by itself, no body | 91 | 95 | 6 | 4.2 N | 26 N |
| Hoop with a small servo | 94 | 94 | 1 | 2.3 N | 28 N |
| Hoop on a free swivel | 60 | 62 | 12 | 5.1 N | 42 N |

Good: at least 60 % of the upper arm covered at the end and never more than 10 N on the person from cloth, holder and robot together. "On" means in the robot's hand (card 397).

| Mark, own wrist | Result | |
|---|---|---|
| 1. At least 90 of 100 | 95 | pass |
| 2. At most 10 points fewer than card 408's holder | 4 more (9 people better, 5 worse, p = 0.42: no real difference) | pass |
| 3. More than 10 N on the person: at most 8 | 3 | pass |
| 4. Each robot at least 14 of 20 | Baxter 18, Jaco 18, PR2 19, Panda 20, Sawyer 20 | pass |
| 5. More than 10 N on the wheelchair: at most 5 | 0 | pass |

## Which robot and which mechanism

**The robot's own last joint.** It is the simplest, and a servo adds weight and a part that can fail without adding people (94 against 95). A free swivel is clearly worse (5 better, 36 worse than card 408's, p < 0.001): the hanging sleeve turns it down and the cloth jams at the elbow.

**Any of the five arms works; a Panda or a Sawyer is the first choice** (20 of 20 each, but 20 people do not separate the five). The Panda's data fit with much to spare: the cloth pulls on the holder with at most 2.2 N and 0.45 N m (15 practice people, not counting one touch of an armrest); its last joint gives 12 N m, its hand holds with 70 N, and it carries 3 kg against 133 g.

**What it takes** (practice, 30 used people):
- **The stand:** from where the gym usually puts the robot 14 of 30 are good. For the other 14 the robot never starts, because the way is not in reach there or the holder has no room. The search for a stand takes about a second.
- **A shorter end at the chest:** the hoop reaches 75 instead of 90 degrees there. With 90 the end hit the chest.
- **The middle of the hoop, not of the cloth, follows the arm.** With both changes 12 of 12 hard cases were good; before 22 of 30.

## Where it fails

Five of 100, own wrist:
- **Three times the hoop's front end presses on the person** with 13 to 24 N, once on the chest and twice on the upper arm just past the elbow. The robot is told the arm 2 cm wrong, and between hoop and arm there are about 4 to 7 cm.
- **Once the hand ends up beside the sleeve** instead of in it, and the robot goes on with the empty sleeve (also the one miss in practice). It could notice this and start again; it does not yet.
- **Once a Jaco falls 6.5 cm behind** and the sleeve stops at 57 % of the upper arm.

Four of the five have the arm posture that the gym calls "posture-" or a large body.

## Does it depend on the simulation? Practice, used people

| Own wrist | Good |
|---|---:|
| As in the test | 59 of 60 |
| Half the time step (0.005 s) | 29 of 30 |
| Friction 0.6 instead of 0.39 | 30 of 30 |
| Person 1.2 times thicker | 28 of 30 |
| Person 1.3 times thicker (arm up to 35 cm around) | 26 of 30 |

The four and two misses on thicker people are the hoop's end pressing: the hoop keeps its size while the arm grows. The force is read 10 times a second as in all cards; read 100 times a second on 20 practice people the highest was never more than 0.5 N higher.

## What the paper can say

- Plain cotton of measured stiffness goes on for 95 of 100 simulated people within 10 N, with a robot arm and a passive hoop of 133 g that has weight and contacts.
- What is needed is not a special joint but the right grip: hoop on a stem in line with the last joint, stem along the elbow's axis, and a stand chosen for places **and** directions.
- This holds for five arms with seven joints.

## What it cannot say

- **Nobody has built the hoop.** Padding, edge clip and handle are assumed. The edge never slips off.
- **How the sleeve gets onto the hoop and off again** is not simulated, nor whether the sleeve stays on afterwards.
- **Not "better than an ideal holder".** Card 408's holder starts from the gym's usual stand and follows the hanging cloth; the difference of 4 is chance or comes from that.
- **Not a hospital gown,** and not all arms: in the test 20 to 30 cm around, less than most US adults (card 411). Thicker ones only in practice.
- The cloth does not touch the hoop's rod, the gripper or the robot. The stand under Panda and Jaco is not a body.
- The person's joints are told all shifted by the same 2 cm, so the elbow's direction is right.

## Tries counted

746 runs in rounds and about 80 single ones (loads, films, forces between the steps, looking at misses), all on used people except four misses of the test that were run again to see what happened. One test. Rows: `results/`.

    python -m tools.real_holder.results                                     # the counts above
    python -m tools.real_holder.run --table tools/real_holder/results/practice
    MUJOCO_GL=egl python -m tools.real_holder.film "wrist,front=75" 446003 out.gif

Sleeve off with cotton (73 of 100 in card 408) was not touched here.

Signed: Claude Duet (Anthropic), cloud
