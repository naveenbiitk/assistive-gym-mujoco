# Two robots fold a towel back, lay it again and take it off: result

Plan and marks: `CYCLE_PLAN.md`, pushed before the test. 70 new people (6000 to 6069) in seven poses, three body parts each, MuJoCo 4.2.0, laptop, one run. Runs: `results/cycle_test.csv`; numbers: `python -m tools.towel.cycle_check tools/towel/results/cycle_test.csv`.

**Before.** Two Stretch robots could lay a towel over one body part (`RESULTS.md`), but that was all. A towel that lies there has to be taken again, and its edge lies on the skin or on the bed. Driving the laying path backwards works in 1 % of the runs: in 195 of 210 the robots do not get both hands on the edge where they let go (in 61 of them there is no place for a hand at all).

**Changed.**
- The robots look for a place where the edge hangs free, like a tent between body and mattress, and take it only there. The first hand lifts the edge, then the second hand gets under the lifted edge.
- One edge leads and the towel follows it. The lower legs' towel is drawn up to the hips, the others towards the feet.
- The robots look while they move: they stop when the part is bare or covered, and correct the edge before they let go.
- The set-up: the robots stand 10 cm closer to the bed, so that both reach its middle. The table at the foot end touches the mattress.

**Result: positive against the simple way, but one of the five marks is missed.** By our marks **72 % (151 of 210)** are good. The towel presses with more than 10 N a little too often.

| Good in all steps | Backwards | **Ours** | Same moves, ideal hands | Ours, edge 1 cm wrong | Ours, edge 2 cm wrong |
|---|---:|---:|---:|---:|---:|
| Chest | 0 % (0 of 70) | **69 % (48)** | 81 % (57) | 63 % (44) | 59 % (41) |
| Middle (waist, hips, thighs) | 3 % (2) | **67 % (47)** | 69 % (48) | 66 % (46) | 56 % (39) |
| Lower legs | 0 % (0) | **80 % (56)** | 91 % (64) | 79 % (55) | 66 % (46) |
| All | 1 % (2 of 210) | **72 % (151)** | 80 % (169) | 69 % (145) | 60 % (126) |

| Mark | Asked | Got | |
|---|---|---|---|
| 1. all runs | at least 70 % | 72 % (151 of 210) | met |
| 2. each body part | at least 60 % | 69, 67, 80 % | met |
| 3. better than backwards, per person | p < 0.01 | 65 better, 0 worse, p = 5e-20 | met |
| 4. over 10 N | at most 8 % | 8.6 % (18 of 210) | **missed** |
| 5. a robot touches the person | at most 3 % | 2.4 % (5 of 210) | met |

**How mark 4 was counted.** 16 runs (7.6 %) went over 10 N while the towel was folded back, laid again or taken off. Two more, both with person 6023, stopped in the first laying with 43 and 40 N on the person. My runner calls them "error" and first did not count them. The plan says "all the time", so they count.

**A stricter count after the review.** Codex counted all 1,050 rows again and found every number right, but three gaps in what "good" asks. The 210 runs were done once more with three more measures; all other numbers came out the same (`results/cycle_strict.csv`). Asked now as well: the first laying is good by its own marks, the part stays covered until a hand really holds the towel again, at least half of the folded towel lies over the mattress and not beside the bed, at least half of the towel ends over the table. **150 of the 151 good runs pass this too (71 %).** The one that does not covered only 86 % at the first laying.

**How it works now.** The towel presses with 6 N (median). The whole task takes about 2.5 minutes of simulated time, without the washing. 94 % of the takes are done with two hands (580 of 614). People on their back: 82 % (98 of 120). On the side or curled up: 59 % (53 of 90). Worst is the left side, 43 % (13 of 30). In 150 of the 151 good runs the first laying was good too, by the marks of `TOWEL_PLAN.md`.

**What goes wrong** (59 runs, some for more than one reason)
- 30 times less than 90 % of the part is covered the second time; in 18 of them it is still 80 to 90 %.
- 16 times over 10 N, up to 49 N: 8 times while the towel is laid again, 4 times while it is taken off, 3 times while it is folded back, once while it is taken.
- 8 times the towel slides to the floor, 7 times the towel covers more than 2 % of the head at some moment, seen from above (4 to 45 %).
- 5 times a robot touches the person, with 12 to 38 N. Two of these are in the first laying, by the fingers: in the one case that was looked at, in practice, the cause is that the robots stand closer.
- **Real hands cost something.** The same moves with ideal hands are better in 24 people and worse in 9 (p = 0.014). In practice there was no difference. Ideal hands also fail in 20 %, so the grip alone does not explain the misses. They also reach farther and choose their places differently, so the difference is not the cost of real fingers alone.

**Touching was checked twice**, by contact at every physics step (all robot parts, the first laying included) and by distance at every control step (gripper and wrist, after the first laying). In all 151 good runs no robot part touched the person, after the first laying no force on the bed was recorded, and the grippers stayed at least 3 mm away from both.

**The robots have to see the edge.** 1 cm wrong costs little (69 %). 2 cm wrong costs clearly (60 %; p = 0.006), and a robot then touches the person in 7 % of the runs (15 of 210).

**What the set-up brings** (after the test, on the 40 practice people, 120 runs each, no marks; `results/cycle_parts.csv`, `results/cycle_friction.csv`)

| | Good in all steps |
|---|---:|
| Ours | 76 % (91 of 120) |
| Robots at the old distance | 64 % (77); 17 people worse, 5 better, p = 0.02 |
| Table with the old gap of 14 cm | 72 % (87); no clear difference, but the towel is on the floor 9 times, not 3 |
| MuJoCo's usual friction, without the extra steps | **3 % (4)** |
| Three times as many extra friction steps | 78 % (94) |
| More slippery towel (friction 0.3, not 0.45) | 71 % (85) |

**The towel has to lie still, or nothing works.** With MuJoCo's usual friction a towel that nobody touches creeps 2 to 21 cm in 20 seconds (six cases) and is soon on the floor. That is why the row above says 3 %. A real towel on a bed hardly creeps, so we switch on ten extra friction steps (`noslip_iterations`), for all versions. With three times as many the rate is nearly the same (76 and 78 %), but 29 of the 120 single runs end differently. **The extra steps also act on the robots' motors**, because our simulator models a motor as joint friction (found after the test, card #381); so we ran the 210 test runs once more with the right friction at the contacts only (elliptic cone, `impratio` 100) and the usual motors: **73 % (154 of 210) instead of 72 % (151)**, 27 runs better and 24 worse, p = 0.78 (`results/cycle_true_friction.csv`, MuJoCo 4.2.0). The result does not come from the motors. The earlier towel test (`RESULTS.md`) keeps its rate with these steps: 96 % (101) without, 95 % (100) with them, the same 105 runs (card #381).

**Tried in practice and dropped:** leading the other edge (1 good of 16); a towel of 70 or 90 cm for the middle (45 and 57 %; 80 cm: 68 %); letting the folded towel come back farther from the foot end (45 to 48 %); slower hands (chest 45 against 60 %); a line near the chin that the hands may not cross (chest 60 against 78 %); an edge 2 or 4 cm closer to the chin (52 and 5 %); taking the edge once more after the second laying; carrying higher; folding back farther.

**Not real**
- The robots know exactly where the edge is and how much room is under it (the two "wrong" columns show what an error does).
- What a gripper holds does not slip. It is held at the nearest point of the towel's mesh, up to 5 cm to the side. The fingers are not opened or closed in the model.
- The fingers open along the bed. A real Stretch needs its turning wrist (DexWrist) for that; the turn is not in the model.
- The person lies still, the towel passes through the robots and through itself, the washing is 3 seconds of waiting.
- The robots brake for a caught towel only when they lift its edge, and they stop when a robot starts to tip over.

**Not checked:** other towels (size, weight, wet), other beds, a real robot, a person who moves. Before anybody tries this with a real person, the hands need a force limit: in the worst run the towel pressed with 49 N.

Signed: Claude (Anthropic), on Naveen's laptop
