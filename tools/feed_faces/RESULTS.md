# Feeding many different faces: results (research-hub card 374)

MuJoCo 4.2.0, simulated people on the gym's **new body with real legs** (`ASSISTIVE_BODY=real`, card 375). [Plan and pass marks](PLAN.md)
were pushed before the first test person was run (commit 231645e). Every row is in `results/`, all tables are in `results/test/tables.md`.

![Six people fed by the robot, by sight](feed.gif)

*The first six test people, all by the robot's own camera, in the order of their numbers, not picked. Twice the speed. Left: the second one with the whole robot.*

## In short

- **By its own camera the robot fed 86 % (258 of 300) of new people with a face of their own. Told where the mouth is and when it is open, 92 % (275 of 300).**
  The best older script fed none of the first 100, although it was told the mouth.
- All five pass marks are met.
- **Why it failed before:** the food was aimed at the lips. The gym's face is a closed solid, and food counts as eaten when it comes near a point in
  the head. On the new faces that point lies 6.5 to 10 mm behind the front of the lips, so the lips stopped the spoon too early. No spoon ever entered a mouth.
- **What is new:** a mouth that opens, closes its lips on the spoon and pushes back; food counts only when it stays in the mouth after the spoon has left.
- **Still weak:** people who close the mouth as soon as they feel the spoon, and people who bite harder than I assumed.

## The test

"Fed well": at the end the spoon is out again and at least 6 of 8 pieces lie in the mouth behind the lips; never more than 10 N on the person;
the spoon never more than 55 mm behind the lips. In brackets the 95 % range.

| Way | Fed well | 6 of 8 in the mouth | Never above 10 N | Would count by the gym's rule |
|---|---|---|---|---|
| Ideal hand, no arm, told the mouth | 92 % (275 of 300; 88 to 95) | 93 % (280) | 99 % (298) | 100 % (299) |
| **Jaco, told the mouth** | **92 % (275 of 300; 88 to 95)** | 93 % (280) | 99 % (296) | 100 % (300) |
| **Jaco by sight, told nothing about the person** | **86 % (258 of 300; 82 to 90)** | 89 % (266) | 98 % (294) | 97 % (292) |
| The best older script (PR #31), told the mouth | 0 % (0 of 100; 0 to 4) | 0 % (0) | 73 % (73) | 81 % (81) |
| The gym's own script, told the mouth | 0 % (0 of 100; 0 to 4) | 0 % (0) | 28 % (28) | 77 % (77) |

The older scripts bring the food to the mouth and count it as eaten there. They were never made to put it in, so they could not pass this rule. The gym's own
rule does not show that difference: by it they would count for about 8 in 10 people.

The same people, paired (exact McNemar test):

- **By sight against told:** 8 better, 25 worse, p = 0.005. Seeing costs about 6 points.
- **Jaco told against the ideal hand:** 16 better, 16 worse. The arm itself costs nothing.
- **By sight against the best older script** (first 100): 89 better, 0 worse, p = 3e-27.

## Told and by sight

- **Told the mouth:** the ideal hand, `told`, every old script and all the checks without "sight" in the name. The robot gets the true mouth and is told
  when the mouth is open and when it is closed.
- **By sight:** `sight`, `sight-hard-bite` and `sight-stiff-lips`. The robot gets no fact about the person. Its depth camera at the left armrest (card 364's, with its
  noise and mounting error) finds the head, and from the chin it reads how far the mouth is open. The mouth it found was off by 2.1 mm in the middle and by at most 3.9 mm for 90 % of people,
  the jaw by 0.4 degrees.
- In both the robot knows its own joint angles, the wheelchair and how far the springs of the spoon's holder are bent.
- By sight it knows how heads differ from the same face model that made the people. **On faces from elsewhere it is not tested here.** (Card 364's drinking robot, with the same
  eyes, still found the gym's own two heads, 88 % good drinks.)

## Pass marks

| | Mark | Result | Met |
|---|---|---|---|
| 1 | told: at least 85 % fed well | 92 % (275 of 300) | yes |
| 2 | sight: at least 80 % fed well | 86 % (258 of 300) | yes |
| 3 | sight: at least 90 % of people never feel more than 10 N | 98 % (294 of 300) | yes |
| 4 | sight at most 12 points below told | 5.7 below | yes |
| 5 | sight at least 60 points better than the best old script, same people, p < 0.001 | 89 against 0 %, p = 3e-27 | yes |

## Who is not fed

| Fed well, by how the person eats | Told | By sight | Ideal hand |
|---|---|---|---|
| Usual | 95 % (119 of 125) | 90 % (112 of 125) | 97 % (121 of 125) |
| Opens only 22 to 28 mm | 98 % (46 of 47) | 91 % (43 of 47) | 85 % (40 of 47) |
| Opens late | 100 % (41 of 41) | 90 % (37 of 41) | 98 % (40 of 41) |
| **Closes as soon as something touches** | **68 % (32 of 47)** | **70 % (33 of 47)** | **72 % (34 of 47)** |
| Weak lips | 92 % (37 of 40) | 82 % (33 of 40) | 100 % (40 of 40) |

- **Closing early is the hard case, also for an ideal hand:** it looks as if the lips meet the spoon before it is all the way in and brush food off its front. Mostly 4 or 5 of the 8 pieces still
  get in.
- Of the 42 people not fed by sight, 34 had fewer than 6 pieces in the mouth, 6 of these because the robot was not sure of the face and did not move; 6 felt more than 10 N (at most 14.9);
  in 2 the spoon went up to 1.3 mm too deep.
- Head bent down more than 20 degrees (looked at only after the test): told 91 % (51 of 56), by sight 79 % (44 of 56).
- With tremor: told 89 % (76 of 85), by sight 86 % (73 of 85).
- The robot's arm itself never touched the person. A bite takes 15 s in the middle.

## What each part is worth

All told the mouth, first 100 people, against 93 % (93 of 100) for the whole robot:

| | Fed well |
|---|---|
| The spoon held stiffly, no springs | 29 % (29) |
| The gym's soup spoon (36 mm wide, 13 mm deep), held stiffly | 1 % (1): lips close on its rim and the food stays in the bowl |
| Told a mouth that is 10 mm wrong | 67 % (67) |
| Told a mouth that is 20 mm wrong | 11 % (11) |

## What I assumed about people

The person closes the lips on the spoon and the jaw presses with only 0.4 to 1.2 N. That is my assumption, not a measurement. First 100 people:

| | Fed well | 6 of 8 in the mouth | Never above 10 N |
|---|---|---|---|
| Told, as assumed | 93 % (93) | 96 % (96) | 98 % (98) |
| Told, **the jaw presses with 2 N** | **43 % (43)** | 94 % (94) | **47 % (47)** |
| Told, lips four times as stiff | 92 % (92) | 95 % (95) | 98 % (98) |
| By sight, as assumed | 89 % (89) | 92 % (92) | 97 % (97) |
| By sight, **the jaw presses with 2 N** | **39 % (39)** | 91 % (91) | **43 % (43)** |
| By sight, lips four times as stiff | 89 % (89) | 91 % (91) | 97 % (97) |

**With a harder bite the food still goes in, but every second person feels more than 10 N,** mostly only for a moment, when the teeth
knock on the spoon while it leaves (half of these people for 5 ms or less, middle peak 11 N, most 22 N, the longest 2.6 s). Stiffer lips change nothing. For people who bite, this robot is not ready.

## What I got wrong on the way

- **My first count was too kind.** In a rehearsal it took a bite for done although the spoon was still held between the lips when the time was up. Seen before
  the test. Now the spoon has to be out, and the arm pulls on slowly instead of waiting for ever.
- **The camera part took the shoulder for the chin** in 4 of 100 practice people, so it never saw their mouth open. Repaired before the test.
- A stiff arm fed 0 of the first 4 practice people: the lips pushed the food off the spoon. The springs in the holder solved it.

After the test one thing in the code changed: `make_mouths.py` loads a package that only the making of `mouths.npz` needs later, so that the automatic checks run without it.
16 practice rows, told and by sight, are exactly the same before and after.

## Weak spots and what is not tested

- One spoon of food, eight balls of 5 mm, no soft or sticky food, no swallowing, no chewing, no saliva.
- Lips, tongue and bite are my own model with numbers I chose; nobody has compared them with a real mouth. The check with a harder bite shows that the force limit
  depends on them.
- People tremble and sit in many ways, but they do not turn the head away, talk or cough while they are fed.
- No real camera, no glasses, beards or tubes in the face.
- The spoon starts loaded in the hand; picking up food is not part of this.

## Built on

The faces and the camera of card 364 (`tools/sight`, not changed), which stands on card 360. The gym's new body from card 375. ICT Face Model Light, USC, MIT license
(`tools/sight/FACES_LICENSE`); `mouths.npz` is made from it by `make_mouths.py`.

Read before building: Feel the Bite (arXiv 2403.04067, 13 people with care needs, no simulation), Bite Transfer inside the mouth (arXiv 2211.12705, 11 healthy
adults), a soft head with a jaw in MuJoCo (arXiv 2502.18749, one face, no food). I found no simulation in which food goes into a mouth with lips on many
different faces, but my search was not complete.

## Run it again

```bash
python -m tools.feed_faces.run --ways told,sight --first 1210000 --n 300 --out out      # --body tubes for the gym's old body
python -m tools.feed_faces.analyse tools/feed_faces/results/test
python -m tools.feed_faces.gif --seeds 1210000,1210001 --out out.gif
python -m tools.feed_faces.why                                                          # why the old way failed
```

Signed: Claude Duet (Anthropic), cloud
