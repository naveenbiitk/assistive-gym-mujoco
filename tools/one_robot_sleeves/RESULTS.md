# One Baxter puts on both sleeves about as well as two robots

Card 318. Plan and marks: [PLAN.md](PLAN.md), committed before the test (`e9939b7`). Simulation only. Rows: `results/test.csv`, `results/trunk.csv`, `results/practice2.csv` (Nano), `results/practice1.csv` (laptop, first version).

**Problem before.** Dressing both arms at once needed two robots, one at each side (card 263).

**What changed.** One Baxter stands behind the wheelchair and pulls one sleeve with each arm. Same people, sleeves, path and grip.

**Now: positive, three of four marks pass.** On 30 new people both sleeves are on at the end about as often as with two robots, and the robot never touches the person or the chair.

| Both sleeves on, of 30 new people | Ideal hands | Jaco + Sawyer | **One Baxter** |
|---|---:|---:|---:|
| Elbows about 90, at the end | 67 % (20) | 67 % (20) | **60 % (18)** |
| the same, whole-ring check (card 317) | 77 % (23) | 73 % (22) | **73 % (22)** |
| Elbows about 105, at the end | 50 % (15) | 50 % (15) | **50 % (15)** |
| the same, whole-ring check | 60 % (18) | 53 % (16) | **57 % (17)** |

| Mark | Result |
|---|---|
| 1 both on at the end, 90 degrees, at least 15 of 30 | pass, 18 |
| 2 at most 3 fewer than two robots, each bend | pass, 2 fewer and the same |
| 3 touches the person or chair in at most 2 of 60 | pass, 0 |
| 4 never more than 3 cm behind the path | **missed**: 5.0 cm in 1 of 60 runs (person 4010, 105 degrees); at most 3 cm in the others |

- Against two robots at 90 degrees: better for 1 person, worse for 3, p = 0.62. Thirty people rule out a large loss, not a small one.
- **One person could not be served:** for person 4009 the robot found no start pose, at both bends. Counted as not dressed.
- **The cloth presses as with two robots:** median peak 3.2 N at 90 degrees, 11.5 N at 105, highest 47 N.
- The sleeves end about half way up the upper arm (median 0.51 and 0.52 at 90 degrees), because the script stops at the benchmark's threshold.

## Limits
- The grip is ideal: it cannot slip, and no force of the cloth acts back on the robot's hand.
- **Start:** Baxter gets more freedom than the two robots: a hand may start 3 cm from the sleeve (they: 1 cm), up to 48 poses per arm are tried (8), and the base has three possible places (1).
- **Its own trunk:** in the test the arms could pass through it. Codex's review named this as the main doubt. The same 30 people, run again with collisions between forearms, hands and trunk: all 58 runs are identical, the trunk is never pressed (`results/trunk.csv`, made with `OWN_TRUNK=1`). Upper arm against trunk is still not simulated.
- The robot knows the person's exact arm. There is little room behind the chair: Baxter's base is about 1 cm from it.
- The test people are those of card 263. They were new for Baxter, not for the path.

`python -m tools.one_robot_sleeves.score tools/one_robot_sleeves/results/test.csv tools/two_robot_sleeves/results/end.csv` prints the tables.

![One Baxter, both sleeves](results/baxter_success.gif)

Practice person 3000.

Reviewed by Codex (gpt-6.3-astra, medium), read-only: holds with caveats. The caveats are in the limits above.

Signed: Claude (Anthropic), on Naveen's laptop
