# Sleeve and blanket by the robot's own camera: result (research-hub card 394)

![The scene beside what the robot sees: it finds the arm, also under the sleeve](../../docs/media/by_sight_sleeve.gif)
![Two robots and what each camera looks for: the chin and the blanket's edge](../../docs/media/by_sight_blanket.gif)

*Two practice people. Red is what the robot takes for the person, green the cloth, yellow what it has found.*

**Before.** In all cloth tasks the robot was told where the person is, 2 cm wrong, a number we made up.
**What I did.** Took that away. A depth camera with a real one's faults finds the arm, the chin and the blanket's edge. The scripts are unchanged. Plan and marks: [PLAN.md](PLAN.md), pushed before the test (a50753b).
**Now.** On 100 new people the camera costs no success that this test can show. **Positive, all seven marks met.** It is a simulation: see the limits.

| Good, at most 10 N, 100 new people (514000 to 514099) | Sleeve on, in the robot's hand | Blanket |
|---|---:|---:|
| Told exactly | 87 % (79 to 92) | 90 % (83 to 94) |
| Told 2 cm wrong, as in all our comparisons | 81 % (72 to 87) | 88 % (80 to 93) |
| **Own camera** | **86 % (78 to 91)** | **92 % (85 to 96)** |
| Looks once, before the start | 78 % (69 to 85) | not run |

In brackets the 95 % range (Wilson). Cloth: sleeve 0.146 kg/m2, friction 0.39; blanket 0.32 kg/m2, friction 0.45, on the mattress 1.0. Body: tubes for the sleeve, real legs for the blanket.

- **Camera against 2 cm wrong,** same people: sleeve 7 better, 2 worse (p = 0.18), blanket 8 better, 4 worse (p = 0.39). The camera is not shown to be better, and a loss of more than a few points is unlikely.
- **It has to keep looking:** 9 better, 1 worse than one look (p = 0.02). The difference is people whose elbow bends during the pull: 13 of 15 against 5 of 15.
- **The made-up 2 cm was about right, a little strict:** in the middle of a run the camera is about 1 cm off, but in the worst moments elbow or wrist go beyond 2 cm in about a quarter of the people.

| Force on the person | Middle | 90 % of the people | Highest | Over 10 N |
|---|---:|---:|---:|---:|
| Sleeve, exact / 2 cm / **camera** | 4.7 / 5.0 / **5.3 N** | 9.7 / 9.7 / **9.6** | 94 / 98 / **52** | 7 / 9 / **9** |
| Blanket, exact / 2 cm / **camera** | 8.8 / 8.4 / **8.6 N** | 9.9 / 10.1 / **9.7** | 19 / 12 / **23** | 8 / 10 / **6** |

*Without runs that never started (sleeve 2 in every way) or were stopped because a robot was stuck on the bed (blanket 1, 2, 1). With the stopped blanket runs the highest are 23, 21 and 26 N. With 20 N allowed the blanket is good for 98, 98 and 97 people.*

## How far off the camera is

| Off by (mm) | Middle person | 90 % of the people | Worst |
|---|---:|---:|---:|
| Shoulder / elbow / wrist, first picture | 10 / 12 / 10 | 17 / 23 / 32 | 22 / 45 / 138 |
| Shoulder / elbow / wrist, middle of the run | 10 / 11 / 10 | 16 / 19 / 16 | 26 / 52 / 69 |
| Shoulder / elbow / wrist, worst tenth of the run begins at | 11 / 15 / 14 | 18 / 28 / 32 | 29 / 61 / 82 |
| Chin line, when the robots stop | 11 | 31 | 131 |
| Blanket's edge to chin, when the robots stop | 15 | 50 | 170 |

**When the elbow is lost under the cloth** (fewer than 10 measured points on it; 15 % of a run in the middle person, 99 % in the worst): the known length of the bones and the last picture say where it is, 13 mm off instead of 11. Of the 13 people whose elbow was hidden for more than 30 % of the run, 11 were good, the same 11 of 13 as when told 2 cm wrong.

## Marks

| | Mark | Result | Met |
|---|---|---|---|
| 1 | Sleeve by camera at least 80 % | 86 % | yes |
| 2 | Sleeve by camera at most 5 points below 2 cm | 5 above | yes |
| 3 | Blanket by camera at least 75 % | 92 % | yes |
| 4 | Blanket by camera at most 5 points below 2 cm | 4 above | yes |
| 5 | Each joint at most 2 cm off in at least 90 % of the people | shoulder 95, elbow 89, wrist 94 of 98 | yes, see below |
| 6 | Edge to chin at most 4 cm off at the stop in at least 80 % | 82 % | yes |
| 7 | Looking all the time better than one look, p < 0.05 | 9 better, 1 worse, p = 0.02 | yes |

Mark 5 is close. Two people never got a starting posture, in any way, so nothing was measured on them. Counted as failures, the elbow would be at 89 of 100, just under the mark. The plan did not say how to count them.

## Who is lost

- **Sleeve, 14 people. 12 of them are lost also when the robot is told exactly:** its own arm presses (6, four of them the Panda), the sleeve misses the hand or jams (4), no starting posture (2). The camera alone costs two: 10.3 N of cloth on one, the Panda's arm on the other (19 N).
- **Blanket, 8 people, 3 of them only by camera:** two just over the limit (10.2 and 11.0 N) and one real error of sight. This person lies on the right side with the head low beside the pillow; the robot took the shoulder for the head, 13 cm off, and stopped with 77 % of the body covered instead of 92 %.
- **Small people's arms** are found worst: of the 11 people with a joint more than 2 cm off, 6 are small. All 11 were good all the same.

## Limits

- **The robot knows the family of bodies.** Its average arm, trunk and head are averages of this gym's own two bodies. Real arms are not round bars, and people wear clothes. This is the largest gap to a real robot.
- **Still told:** where the sleeve is, how thick arm and hand are, the robot's own joints, wheelchair and bed. The colour picture tells the cloth from everything else without error.
- **The sleeve's camera is on a holder in front of the person,** not on the robot: from its own head the Baxter sees upper arm and forearm in only 31 % of the pictures, PR2 56, Sawyer 71. For the blanket the two robots need both of their head cameras, since each gripper hides something.
- **The told ways know the exact body that the robot's arm keeps away from,** also with 2 cm; the camera way does not. This speaks for the camera.
- The sleeve's starting posture is chosen with the told arm, 2 cm wrong, in every way, so it is not by sight yet.
- Sleeve rates hold in the robot's hand (it slides off after letting go, card 397) and for a cloth far softer than a measured one (card 395). They are not rates for real fabric.
- 100 people cannot show differences of a few points. Tuning: about 210 sleeve runs and 115 blanket runs with the camera, on used people.
- Not reviewed by another agent.

## Run it

```bash
export PYTHONPATH=. MUJOCO_GL=egl ASSISTIVE_FRICTION=true
F="python tools/friction/friction.py cone=1,impratio=100"
$F tools.by_sight.run --task "sleeve on" --people 514000-514099 --workers 4 --out sleeve.csv            # 25 minutes on 4 cores
ASSISTIVE_BODY=real $F tools.by_sight.run --task blanket --people 514000-514099 --workers 4 --out blanket.csv      # 30 minutes
python tools/by_sight/table.py tools/by_sight/results/test_sleeve.csv tools/by_sight/results/test_blanket.csv
```

Rows: `results/test_*.csv`, practice `results/practice_*.csv`. The runs drew their pictures with the glfw backend, not egl.

Signed: Claude Duet (Anthropic), cloud
