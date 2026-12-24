# Sleeve and blanket by the robot's own camera: plan (research-hub card 394)

Written and pushed before any test person was run. MuJoCo 4.2.0, `ASSISTIVE_FRICTION=true` (cone=1, impratio=100), cloud computer.

## Question

In all our cloth tasks the robot is told where the person is, with an error of 2 cm that we made up. How much success does it cost when the robot finds the person with a depth camera instead, with the script unchanged?

## Can a camera see enough at all? (used people, before anything was built)

| Sleeve: share of pictures during a run in which upper arm and forearm both show at least 150 pixels | |
|---|---:|
| Baxter, camera on its own head | 31 % (its own arm is in the way) |
| PR2, camera on its own head | 56 % |
| Sawyer, camera on its own head | 71 % |
| **a holder in front of the person's left hand (0.75, -0.75, 1.15 m), the five robots** | **90 to 94 %** |

Of nine places the holder is the best for all five robots, so all five use it. For the blanket the two Stretch robots use the cameras they have on their heads: the one at the person's right sees the chin but its gripper hides the blanket's edge, the other one sees the edge.

## The camera

Card 364's model of an Intel depth camera (`tools/sight/camera.py`, not changed): 424 x 240 points, Intel's noise, no reading at edges, on flat surfaces and where the second lens is blocked, and a mount that is 3 mm and 0.3 degrees (standard deviation for each axis) from where the robot believes it is. New: the colour picture says which points are cloth. One picture every 0.2 s.

## What comes from the camera, and how

- **Sleeve:** shoulder, elbow, wrist, how far up the arm the sleeve is, and the body the robot's links keep away from. An average arm (two bars and a ball, one number for its size) and an average trunk are laid into the points. Bones keep their length, so a hidden joint is where the rest of the arm says.
- **Blanket:** the chin line (from the crown of the head and the step from jaw to neck), the distance from the blanket's edge to it, the body's highest point on the way, the body's middle.

Hand-written, no learning. The average arm, trunk and head are averages of this gym's own bodies, so the robot knows the family that the test people come from.

## What the robot is still told

As every method of card 389: its own joints, wheelchair or bed, where the sleeve is, how thick arm and hand are, the force of the cloth. The sleeve's starting posture is chosen as in card 389, with the arm told 2 cm wrong. The told ways know the exact body that the links have to avoid; the camera way does not.

## Compared on the same 100 new people, 514000 to 514099, once

| Way | Sleeve on (body: tubes) | Blanket (body: real legs) |
|---|---|---|
| exact | told exactly | told exactly |
| 2 cm | told, 2 cm wrong in a random direction | told, 2 cm wrong; the distance from edge to chin 1 cm wrong |
| **camera** | the one that counts | the one that counts |
| one look | looks before the start, then never again | not run |

Good is each task's own rule with at most 10 N on the person: sleeve's middle at least 60 % up the upper arm at the end, in the robot's hand (card 397: it slides off after letting go); blanket over at least 90 % of the body and off the face. The blanket's 20 N count stands beside it. Cloth: sleeve 0.146 kg/m2, friction 0.39, far softer than a measured fabric (card 395); blanket 0.32 kg/m2, friction 0.45, on the mattress 1.0.

## Marks

| | Mark | Practice |
|---|---|---|
| 1 | Sleeve on by camera: at least 80 % good | 90 % (54 of 60) |
| 2 | Sleeve on by camera: at most 5 points below 2 cm | 90 against 83 % |
| 3 | Blanket by camera: at least 75 % good | 83 % (29 of 35) |
| 4 | Blanket by camera: at most 5 points below 2 cm | 83 against 83 % |
| 5 | Shoulder, elbow and wrist: each at most 2 cm off (middle of a run) in at least 90 % of the people | 97, 97, 95 % |
| 6 | Blanket: distance from edge to chin at the stop at most 4 cm off in at least 80 % | 83 % |
| 7 | Sleeve on: looking all the time better than one look, paired sign test p < 0.05 | 7 better, 1 worse, p = 0.07 |

"The camera can take the place of the told position" needs marks 1 to 4.
Also reported, without a mark: the error before the start and during the run, how often the elbow cannot be seen, how far off it is then and what becomes of those people, highest forces, which robots and people fail.

## Tries used for tuning

Used people only: sleeve 446000 to 446059, blanket 3100 to 3193.

| | Runs with the camera | Recorded runs looked at again |
|---|---:|---:|
| Sleeve | about 210 (four versions of the arm finder) | 30 |
| Blanket | about 115 (five versions; three constants fitted on 3100 to 3123, the body's height on 3124 to 3158) | 24 |

Practice in this folder: `results/practice_sleeve.csv`, `results/practice_blanket.csv` (the last version of each).

## Will not be changed after this commit

Code, ways, people, marks. If a bug turns up it is reported and the test is not repeated on the same people.

Signed: Claude Duet (Anthropic), cloud
