# The body with real legs, feet and buttocks: does everything still work?

Hub card #375. MuJoCo 4.2.0. The body: [docs/mujoco-human.md, section 2](../../docs/mujoco-human.md). Every task was tuned on the old body and runs here unchanged, on the same people with both bodies.

## Physics

`tests/mujoco/agents/test_real_body.py`, 35 tests, all pass, for man and woman and most of them for a usual, a short thick and a tall thin person:

- the weights add up, every part has a possible inertia, left is the mirror of right, all 41 joints are where they were
- a standing person does not press on themselves
- a lifted leg needs just the torque its weight asks for; let go, it swings without gaining energy and with the right period
- a whole limp body lies down, comes to rest, and the floor carries its weight (within 5 %)
- a leg on a block gives it the share of its weight that the lever says (within 8 %)
- cloth falls on the thighs and stays there; it does not go through

## The simulator's own tests

| | Pass | Skipped | Fail |
|---|---:|---:|---:|
| Old body, the 497 tests about people and tasks | 497 | | 0 |
| New body, the same 497 | 467 | 30 | 0 |

The 30 compare with the original gym's own body: its weights, its tubes, poses recorded with it. 21 of them fail with another body, as they must. One fault was found and repaired: the program that puts a standing person on the floor did not know the new shapes.

## Our tasks

| Task | Runs | Old body | New body | Better, worse | |
|---|---:|---:|---:|---:|---|
| Sleeves on | 120 | 95 % (114) | 95 % (114) | 1, 1 | same |
| One sleeve off | 116 | 82 % (95) | 84 % (97) | 7, 5 | same (p = 0.77) |
| Blanket over the body | 70 | 97 % (68) | 97 % (68) | 2, 2 | same |
| Bib on and shut | 72 | 100 % (72) | 100 % (72) | 0, 0 | same |
| Towel under the ankle, ideal hands | 60 | 100 % (60) | 97 % (58) | 0, 2 | no clear difference (p = 0.5) |
| Towel under the ankle, Stretch robot | 60 | 100 % (60) | 95 % (57) | 0, 3 | no clear difference (p = 0.25) |
| Gait belt, put on by the robot | 45 | 93 % (42) | 91 % (41) | 3, 4 | same |
| Towel over one part of the body | 105 | 96 % (101) | **87 % (91)** | 0, 10 | **worse** (p = 0.002) |
| Brief, exact measures | 40 | 88 % (35) | **45 % (18)** | 2, 19 | **much worse** (p = 0.0002) |
| Brief, 2 cm wrong, touches first | 40 | 90 % (36) | **52 % (21)** | 4, 19 | **much worse** (p = 0.003) |

- **Brief:** the thighs are 57 instead of 50 cm round at the crotch. The strip between the legs rubs on both: 9.0 N on the thighs at the step "front on" instead of 0.6 N (one person); the limit for the whole body is 10 N. Next version: hub card #377.
- **Towel:** three small causes. Thicker calves, so the towel covers 88 to 90 % of the lower legs instead of 99 to 100 % in four runs; the edge on the chin more often; the force just over 10 N on the middle. Hub card #378.
- The forces of the other tasks are the same or nearly the same.

**So:** what happens on arms, chest and neck does not depend on the legs, and those results stay valid. What touches the legs or the seat has to be tuned and tested on the new body.

**Limits.** The rows of the old body come from the tasks' own tests, partly from another computer; ten to fifteen of them were run again here for each task, and 9 of 10, 10 of 10, 10 of 10 and 15 of 15 ended the same.
Sleeve off is different: 12 of 116 runs of the same body and people end differently on the laptop (87 %, 101) and on the Nano (82 %, 95). So its table row has both bodies on the Nano. The brief's 40 people are practice people. Arms and trunk have the old shape. The surface is hard: real thighs give way.

Rows: `tools/body/results/`. Old body: the rows in each task's own branch. The towel under the ankle and the gait belt are not in this repository yet; copies of them that can measure any body shape were run beside it.

Signed: Claude (Anthropic), on Naveen's laptop
