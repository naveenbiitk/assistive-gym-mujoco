# A sleeve of measured fabric: the plan before the test (card 408)

Written and pushed before the test. Simulation only, MuJoCo 4.2.0, true friction, the gym's body of tubes. The numbers of the fabric and their sources: [FABRICS.md](FABRICS.md).

**Problem before.** The gym's sleeve is about 20 times as soft along its threads as real cotton, so our sleeve rates say nothing about real cloth.

**What practice showed** (used people 446000 to 446044 and 440000 to 440019, joints told 2 cm wrong for the robots):

| Sleeve | Way | Hands | Good |
|---|---|---|---|
| Usual | today's script | ideal | 30 of 30 |
| Cotton | today's script and grip | ideal | 0 of 30 |
| Cotton | new holder and path | ideal | 30 of 30 |
| Usual | today's script | robots | 26 of 30 |
| Cotton | today's script and grip | robots | 0 of 30 |
| Cotton | new holder and path | robots | 40 of 45 |
| Cotton | today's script and grip, people and eight kinds of sleeve of card 395 | robots | 0 of 20 |
| Usual, taken off | today's script | robots | 26 of 28 |
| Cotton, taken off | today's script, put on first by an ideal hand with the new holder | robots | 24 of 30 |

**What had to change to put it on.** Real cloth does not stretch over a bent elbow, so its opening has to turn with the arm.
- **Holder:** a half hoop that keeps the opening open from the side, 8 cm in front of the gripper. At the elbow the holder turns the opening by itself; the robot's wrist does not have to.
- **Path** (`around.py`): the middle of the opening follows the arm: along the forearm, round the elbow, along the upper arm. It slows down when the cloth presses and goes back a little when it presses hard.

Either alone fails (0 of 6 each, ideal hands). Taking off uses today's script unchanged.

**Tries counted.** 300 runs in a search (ideal hands) and by hand 18 settings of the path besides changes to the code while it was written (908 runs). All of them on used people, all rows in `results/tries/`.

**Test.** 100 new people, 518000 to 518099, never used before. Every way gets the same people, each once, the five robots in turn. Putting on: six kinds of people in turn. Taking off: four arm postures in turn.

Good when putting on: at least 60 % of the upper arm covered and never more than 10 N on the person. Good when taking off: the sleeve is off and never more than 10 N, of those who had it on at the start.

| Mark | Needed |
|---|---|
| 1. Cotton goes on with the new holder and path | at least 75 % of 100 |
| 2. Better than today's script and grip with cotton, same people | at least 50 points, p < 0.001 (sign test) |
| 3. More than 10 N while putting on, new way | at most 12 % |
| 4. Each robot, new way | at least 55 % of 20 |
| 5. Cotton comes off with today's script | at least 65 % of those who had it on |

**Without a mark:** the usual sleeve with today's script, on and off, on the same people. The two sleeves are held differently, so the difference is not an effect of the cloth alone.

    python -m tools.measured_fabric.run --task on --sleeves "usual;cotton" --methods script --people 518000-518099 --out tools/measured_fabric/results/test
    python -m tools.measured_fabric.run --task on --sleeves "cotton,hoop=90,side" --methods around --people 518000-518099 --out tools/measured_fabric/results/test
    python -m tools.measured_fabric.run --task off --sleeves "cotton,hoop=90,side" --methods script/around --people 518000-518099 --out tools/measured_fabric/results/test
    python -m tools.measured_fabric.run --task off --sleeves usual --methods script --people 518000-518099 --out tools/measured_fabric/results/test

There is one test. If a mark fails, that is the result.

Signed: Claude Duet (Anthropic), cloud
