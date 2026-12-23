# A drink by sight: nobody tells the robot where the person is (research-hub card 364)

Written and committed before any test person was run. MuJoCo 4.2.0.

## Question

The drinking robot of card 360 was told the mouth, the way the face looks and the person's whole body. Can the same arm
give the drink when it only has its own depth camera, to people whose faces it has never seen, also when they turn the
head in the middle of the drink? And what does it have to do for that: look once, keep looking, correct its camera?

## People

- **Faces.** Every person gets a head of their own from the ICT Face Model Light (100 ways in which scanned faces differ,
  jaw open by different amounts, small smiles, closed eyes), a smooth 1 mm change on top, and hair for three in four.
- **Still people** (`still`): the gym's own people with such a head, tremor and weakness included.
- **People who turn** (`turning`): the same, and once, 7 to 12 s after the start, the head turns 12 to 25 degrees to the
  side within 0.7 to 1.5 s and stays there.
- **The gym's own two heads** (`gym-heads`): not from the face model, so the robot knows nothing of how they were made.
- Practice: seeds 800000 to 800379. Every setting was chosen there. **Test: seeds 810000 to 810299, used once.**

## The robot

- **Arm, gripper, cup and sips** are those of card 360: a wheelchair-mounted Jaco, a slanted cup held with its own three
  fingers. New: the cup stands 18 mm in front of the lips instead of 10, because real faces differ more than the gym's
  two, and it tilts back after 3 g instead of 5.
- **Camera:** one depth camera on a bent holder at the left armrest, where people have a tablet or a talker. No colour, so
  nobody's photo is taken. Noise, holes at edges and missing readings as Intel gives them for its D400 cameras; it sits
  3 mm and 0.3 degrees (standard deviation per axis) from where the robot believes it sits.
- **Finding the face:** it lays an average head, which it may reshape in 25 known ways and in size, into the measured points. After a
  few pictures it follows this person's own measured surface, so that the cup may hide the mouth.
- **Correcting itself:** arm, cup and wheelchair have known shapes. Where they appear in the picture tells the robot how
  far its camera has shifted and how the cup sits in its fingers.
- **Keeping clear:** the arm plans round the points it has measured. For the side of the body that the camera cannot see
  it takes the mirror image of the side it sees.
- When the head moves away, or the face is lost, it tilts the cup back, waits until the head is still, and goes on.
- When it is not sure of the face it tries six times, a second apart. After that it does not move at all.
- It is still told: its own joint angles, the shape and place of the wheelchair, how heavy the cup is and how hard
  something pushes on it.

## Ways compared, on the same people

| Name | What | People |
|---|---|---|
| told | the same arm, told face and body exactly | 300 still, 300 turning |
| **sight** | the one that counts | 300 still, 300 turning |
| once | looks before it starts, then never again | first 100 still, 100 turning |
| uncorrected | believes that camera and cup are where they should be | first 100 still, 100 turning |
| no-cup-watch | corrects the camera, but not how the cup sits in the fingers | first 100 turning |
| average | never looks: gives the drink where the average person's mouth is | first 100 still |
| hand-told, hand-sight | an ideal hand instead of the robot | first 100 still, 100 turning |
| told, sight | on the gym's own two heads | first 100 |
| feeding: script, told, sight, average | a second task with the same eyes, not changed: the gym's Jaco with a spoon (`feed.py`). `script` is the gym's own feeding script, told the mouth; the others stop 2 cm in front of the lips and move at half the speed | first 100 still; told and sight also 100 turning; script and told also on the gym's two heads |

## Measures

- **Good drink**, as in card 360: at least 48 of 64 g drunk (the gym's rule), never more than 10 N on the person at any
  physics step, at most 6 g lost, at most 25 g in any 2 s.
- An episode lasts 30 s for every way, not the gym's 20 s, because the robot first looks and because people who turn need a
  pause. How many drank within the gym's 20 s is reported beside it.
- Errors of the found mouth against the true one, for the record; the robot never gets them.

## Pass marks

Rehearsal is the last 40 practice people (800340 to 800379) with the final settings.

| | Mark | Rehearsal |
|---|---|---|
| 1 | sight, still people: at least 80 % good drinks | 92 % (37 of 40) |
| 2 | sight, people who turn: at least 75 % good drinks | 88 % (35 of 40) |
| 3 | sight at most 7 points below told, on still people and on people who turn | 0 below; 3 above |
| 4 | sight: at least 90 % of people never feel more than 10 N, in both groups | 98 %; 92 % |
| 5 | People who turn: sight at least 40 points better than once, paired test p < 0.001 | 88 against 2 % |
| 6 | People who turn: sight at least 8 points better than uncorrected, paired test p < 0.05 | 88 against 72 %, p = 0.11 on 40 people |
| 7 | sight on the gym's own two heads: at least 70 % good drinks | 88 % (35 of 40) |
| 8 | Feeding: with sight at most 10 points less of the food is eaten than when told | 60 against 61 % |

"The robot can give the drink without being told where the person is" needs marks 1 to 4. "It has to keep looking" needs
mark 5. All other ways and groups are reported without a mark. In the rehearsal one look was enough for still people
(90 %, 36 of 40), so no gain is claimed there.

## Will not be changed after this commit

Code of the people, camera, ways, measures, marks and seeds. If a bug turns up, it is reported and the test is not
repeated on the same people.

Signed: Claude Duet (Anthropic), cloud
