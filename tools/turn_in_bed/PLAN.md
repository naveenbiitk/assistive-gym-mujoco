# Plan: turn a person who cannot move onto their side in bed (card #379)

Written and pushed before the first test person was simulated. The method, its settings (`routine.SET`), the people (`person.draw`) and the marks (`marks.py`) stay as they are in this commit.

## Question

Can two robot arms turn a person who cannot move, lying on the back in bed, about 30 to 45 degrees onto the side, gently, and so that the person stays there when the robots have let go?
People who cannot turn themselves have to be turned every few hours, or the skin over the sacrum breaks down. A carer needs 70 N (person of 50 kg) to 197 N (141 kg) of hand force for one turn
with a sheet (Wiggermann 2021).

## Way

1. The turning arm lays the lower arm aside, about 50 degrees from the trunk, with its bar.
2. The other arm takes a foam wedge from a table.
3. The turning arm takes the rod in the edge of a turning sheet that lies under the person, and draws it up and over until chest and hips are turned about 60 degrees.
4. The wedge goes in behind the back; the rod goes back until the person lies on the wedge.
5. Test: the wedge arm stops holding for three seconds. If chest or hips lie less than 24 degrees over, once more with the wedge 5 cm deeper, at most twice.
6. The wedge arm leaves. The sheet is drawn tight over the wedge and its rod pressed on hook tape behind it. The turning arm leaves.

Robots: two UR30 (rated 30 kg). Tools without motors or fingers: a bar with two snap clips, a fork with two padded prongs.

**Told once, by a camera** (each with an error drawn for each person): place of chest and hips (2 cm), of shoulder, elbow and wrist of the lower arm (2 cm; it looks again after laying the arm
aside), size of the trunk (6 %), place of the rod (5 mm). **Sensed all the time:** tilt of chest and hips by two small sensors on the skin (3 degrees off, trembling by 0.5), force at both wrists
(5 N off). **Never told:** weight, stiffness, how slippery or soft the bed is, how strongly the person stirs.

**The simpler way** (`--way set`): the same steps, but the rod goes a fixed distance for a person of this size and back, and the wedge a fixed distance; no tilt, no force, no test. Its distance was
tuned on practice people as well (0.60 to 0.96 m tried, 0.75 chosen).

## People

Limp bodies with real legs and buttocks (card #375), 40 to 145 kg, five groups in turn: usual, heavy (over 90 kg), light, stiff (trunk 2.5 to 5 times as stiff, bent hips and knees), and restless
(they stir by themselves all the time). Mattress, pillow, friction, place, arm position differ from person to person. Practice: 1400000 to 1400299. Test: 1410000 and up, never looked at before
this commit. **The question is about people who cannot move: the first four groups.** The restless are shown apart.

## Turned well means all of this

- all steps finished;
- 15 s after the robots let go, 4 s of shaking and 5 s more, chest and hips both lie 20 to 50 degrees over;
- press on the sacrum at most 60 % of before;
- the body never presses on the lower arm with more than 50 N on the way, and at most 20 N at the end;
- trunk twisted at most 25 degrees, neck at most 45;
- the robots touch nothing of the person but the lower arm with more than 60 N, and that arm with at most 80 N; they do not bump into each other or the table;
- pull at most 294 N (what the arm is rated for);
- trunk and head at least 5 cm from the edge of the bed.

## Runs

| | who | people | how many of them cannot move |
|---|---|---|---|
| A | robots, by feeling | 1410000 to 1410199 | 160 |
| B | robots, the simpler way | the same | 160 |
| C | ideal hands, by feeling | 1410000 to 1410099 | 80 |
| D | robots, the lower arm not laid aside | 1410000 to 1410099 | 80 |
| E, F | A and B with everything told and sensed twice as wrong | 1410100 to 1410199 | 80 each |
| G, H | wedge half as grippy (0.3): sheet tied over it, or not | 1410000 to 1410049 | 40 each |
| I | as A, watched for ten minutes, shaken every minute | 1410000 to 1410009 | 8 |

## Pass marks

1. A: at least 90 % of the 160 turned well.
2. A: none of the four groups below 80 %.
3. A: at least 95 % finished and lie 20 to 50 degrees over at the end.
4. A: press on the sacrum at least halved in the middle person.
5. A: no bump in any of the 160 runs.
6. The first step matters: in D the lower arm is pressed with more than 50 N in at least half of the people, in A in at most 5 %.
7. Feeling helps: with everything twice as wrong, E turns at least 5 points more people well than F.
8. I: all 8 still lie 20 to 50 degrees over after ten minutes.

Expected from practice: A about 30 of 32; A and B about the same with the usual errors; the restless less than half.
