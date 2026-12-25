# Thick arms and bodies: plan and marks, written before the test (card 411)

MuJoCo 4.2.0, simulation, `ASSISTIVE_FRICTION=true`, at most 10 N on the person. Sleeve on the body of tubes, blanket on the body with real legs. The robots take the person to be 2 cm from where the person is.

## What practice showed (used people only)

**Sleeve on. The cause is our own rule for thick arms.** Card 358 made a rule for arms from 5 cm radius on: the robot's mount goes out, the sleeve starts further in front of the hand, and the turn at the elbow comes later by 1.5 times the excess. That rule was made for a script that turned at the elbow itself. Card 382 then let everybody turn 15 cm later. The rule is written behind that number and **replaces** it: thick arms get 2 to 4 cm instead of 15. So the robot turns 11 to 13 cm too early, only for thick arms.

| Used people, the same in each row | As it is | Turn kept at 15 cm | 15 cm and 1.5 times the excess |
|---|---:|---:|---:|
| 1.6 times thicker, 446000 to 446009 | 1 of 10 | 7 of 10 | 6 of 10 |
| 1.3 times thicker, 446000 to 446009 | 5 of 10 | 8 of 10 | 8 of 10 |
| 1.6 times thicker, 446010 to 446024 | not run | 12 of 15 | 13 of 15 |

- **It is possible within 10 N:** an ideal hand with the repaired rule gets the sleeve on for 28 of 30 arms from 5 cm radius on (card's gate: 70 %).
- **The card's own idea** (take the narrow end round the elbow by itself) got 0 of 4 in a first version with an ideal hand. It was not worked on, because plain pulling works once the turn is right.
- **Tried on 13 men, 1.6 times thicker, and dropped** (repaired rule 7 of 13): waiting already at 6 N: 2. A sleeve that fits better: 4. Mount out by 2 or 6 times the excess: 7 and 9; on 20 other cases 6 times gave 13, 4 times 14.
- **What is left there is mostly the robot:** an ideal hand gets 12 of the same 13, the robots 9 when told the exact place.
- **Nothing changes for arms under 5 cm:** the rule does not touch them. 10 of 10 usual people give the same numbers before and after.

**Blanket.** At 1.6 times thicker the usual blanket (0.32 kg per square metre, 7.3 N) presses with more than 10 N, also with ideal hands: 1 of 7 good, with the robots 1 of 7. A lighter one (0.20) gives 6 of 7 with both. 0.20 is a real weight: a cotton hospital bath blanket of 1.75 lb for 70 x 90 in has 0.195.

Tries: 208 runs of the sleeve with robots, 91 with an ideal hand, 63 of the blanket, and 36 runs that only checked the tools. All tries are in `results/practice_*.csv`.

## The change

1. `keep=1` in the common script (`tools/compare/sleeve.py`): the rule for thick arms no longer touches the turn at the elbow. Without it everything is as before.
2. A blanket of 0.20 instead of 0.32 kg per square metre. The movement stays.

## The test, once

New people, never used by anybody: 541000 to 541099 for the sleeve, 541100 to 541169 for the blanket (ten in each of the seven poses). Every person is in every group.

- Sleeve on: 1.3 and 1.6 times thicker, before, after, and an ideal hand (2 cm wrong too); usual arm after.
- Blanket: usual, 1.3 and 1.6 times thicker, with 0.32 and 0.20; ideal hands (told exactly) at 1.6 times with both.

| Mark | |
|---|---|
| 1. Sleeve, 1.6 times thicker | at least 60 % good and at least 40 points more than before, p < 0.001 |
| 2. Sleeve, 1.3 times thicker | at least 70 % good and at least 15 points more than before, p < 0.01 |
| 3. Sleeve, usual arm | at least 80 % good |
| 4. Sleeve, ideal hand | at least 85 % good at 1.3 and at 1.6 times: possible within 10 N |
| 5. Lighter blanket, 1.6 times thicker | at least 65 % good and at least 40 points more than the usual blanket, p < 0.001 |
| 6. Lighter blanket, 1.3 times thicker and usual people | at least 85 % good in both, and usual people at most 3 points worse than with the usual blanket |
| 7. Usual blanket, 1.6 times thicker, ideal hands | at most 35 % good: whoever moves it, it does not fit under 10 N |

p: sign test on the same people. If the computer stops, only the people without a row are run, and the results say so.

Good is said "in the robot's hand" for the sleeve: after letting go this loose sleeve slides off (card 397). No sleeve rate here holds for real fabric (card 395).

Signed: Claude Duet (Anthropic), cloud
