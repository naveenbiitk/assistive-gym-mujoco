# Feeding people who bite hard or close the mouth early: results (research-hub card 399)

MuJoCo 4.2.0, simulated people on the gym's **new body with real legs** (`ASSISTIVE_BODY=real`), elliptic friction cone with `impratio` 100. [Plan and pass marks](PLAN.md) were
pushed before the first test person was run (commit 6544bec). Every row is in `results/`, all tables are in `results/test/tables.md`. What is known about real bites: [REFERENCES.md](REFERENCES.md).

![The same three people fed the old way and the new way](bite.gif)

*Top: card 374's spoon and way, told where the mouth is. Bottom: the new spoon and way, by the robot's own camera. The first test person of each group, not picked; of the people who clamp the first one whose teeth felt the spoon.
The two on the outside are fed well both ways. The one who clamps is not, either way: the old way got 4 of 8 pieces in, the new way 7, and both went above 10 N (12 and 14 N) for a moment.*

## In short

- **Mostly yes for a firm bite and for early closing, not yet for people who clamp.** By its own camera the robot fed 82 % (82 of 100) of people who bite firmly and do not let go,
  86 % (86 of 100) of people who close the mouth at the first touch, 77 % (77 of 100) of people who clamp down hard, and 87 % (87 of 100) of people with a usual bite. All five pass marks are met.
- **It is not safe enough for a person yet.** In 2 of 800 runs the arm got stuck and pressed on the head with 36 and 40 N until the time was up. The causes are found and repaired, and on 400 other people it did not
  happen again, but 4 of 100 people who clamp still felt more than 10 N for 1.6 to 4.1 s. See "The two people it pressed on".
- **What made it work:** a short spoon with the food at its front, drawn out to the handle like a drop so that teeth cannot hook it; a robot that never pulls with more than 4.5 N at the handle and stops pulling when
  the teeth hold the spoon.
- **The two hard bites are my best guess, not a measurement.** How strong a normal light bite is and how hard lips press has been measured. How hard and how long somebody with a bite reflex
  bites on a spoon has not, as far as I could find.

## The test

100 new people per group, used once. "Fed well": at least 6 of 8 pieces in the mouth, the spoon out again, never more than 10 N added to the person's own bite, never more than 10 N push or
pull on the head, and the spoon never more than 55 mm deep. In brackets the 95 % range.

| Way | Usual bite | Firm bite, does not let go | Clamps, then lets go | Closes early |
|---|---|---|---|---|
| **Jaco by its own camera, told nothing about the person** | **87 % (87; 79 to 93)** | **82 % (82; 73 to 89)** | **77 % (77; 68 to 85)** | **86 % (86; 78 to 92)** |
| Jaco, told the mouth and when it is open | 95 % (95; 89 to 98) | 92 % (92; 85 to 96) | 77 % (77; 68 to 85) | 92 % (92; 85 to 96) |
| Card 374's spoon and way, Jaco, told the mouth | 97 % (97; 91 to 99) | 61 % (61; 51 to 71) | 84 % (84; 75 to 91) | 68 % (68; 58 to 77) |
| Ideal hand, no arm, told the mouth, with the robot's settings | 74 % (74; 64 to 82) | 72 % (72; 62 to 81) | 66 % (66; 56 to 75) | 78 % (78; 69 to 86) |
| Ideal hand with its own settings, 100 other people per group, after the test | 97 % (97; 91 to 99) | 94 % (94; 87 to 98) | 95 % (95; 89 to 98) | 94 % (94; 87 to 98) |

The same people, paired (exact McNemar test), new against card 374's way, both told the mouth:

- **Firm bite: 31 points better** (35 better, 4 worse, p = 3e-7). The old spoon stayed between the teeth of 34 of 100 people; the new one came out every time.
- **Early closing: 24 points better** (27 better, 3 worse, p = 8e-6).
- **Clamping: no better**, 77 against 84 (11 better, 18 worse, p = 0.26). More people get the food (97 against 86), but more feel more than 10 N (20 against 1).
- **Usual bite: no difference told** (95 against 97). By its own camera the new way does worse than the old way told: 87 against 97, p = 0.006.

## The pass marks

| | Mark | Result | Met |
|---|---|---|---|
| 1 | told: usual at least 85 %, firm 80, clamp 60, early 80 | 95, 92, 77, 92 % | yes |
| 2 | by sight: usual at least 75 %, firm 70, clamp 50, early 75 | 87, 82, 77, 86 % | yes |
| 3 | by sight, the spoon comes out again: at least 95 % of every group | 99, 99, 100, 100 % | yes |
| 4 | by sight, push or pull on the head never above 10 N: at least 90 % of every group | 100, 99, 97, 100 % | yes |
| 5 | early closers, told: at least 20 points better than the old way, p < 0.01 | 24 points, p = 8e-6 | yes |

No mark asked for "never a long, hard push". There should have been one: the marks are met although two people were pressed on for half a minute.

## The two people it pressed on

| | Push on the head | For how long | |
|---|---|---|---|
| Clamps, told (person 1230272) | 40 N | 34 s, until the time was up | the spoon went 62 mm deep and never came out, the robot's finger touched the lip with 16 N |
| Firm bite, by sight (person 1230184) | 36 N | 30 s, until the time was up | the spoon never came out, the finger touched the face with 5 N |

**Cause:** both times the arm's sixth joint, in the wrist, was at the end of its range. The arm did not reckon with that, went on turning it, and moved the hand the wrong way with motors three times
as strong as the gym's. The limit of 4.5 N holds only along the handle, so nothing stopped it.

**Repaired after the test, in two steps, each tried on people who were in neither the practice nor the test, by the robot's own camera:**

1. A joint at the end of its range is left out and the others do its part (`Way.limits`). Both people above are then fed well, with at most 8.3 and 4.3 N on the head. On 200 other people one (1232126)
   was still pressed on for 30 s, with 7 N on the head and 14 to 18 N in sum. **Second cause:** the lips blocked the spoon and pressed it into its holder, and card 374's reading of the holder's
   spring has no direction, so the robot took it for a spoon that the teeth hold, and stayed.
2. Only a spoon that is pulled out of the holder counts as held (`Way.signed`). With both repairs, 400 more people:

| Both repairs, by sight, 100 new people per group | Fed well | Spoon out again | Push on the head never above 10 N | Most push on the head | Longest time above 10 N added |
|---|---|---|---|---|---|
| Usual bite | 80 % (80) | 100 % | 100 % (100) | 5.5 N | 0.1 s |
| Firm bite | 88 % (88) | 100 % | 100 % (100) | 7.3 N | 0.04 s |
| Clamps | 74 % (74) | 100 % | 94 % (94) | 14.2 N | **4.1 s** |
| Closes early | 86 % (86) | 100 % | 100 % (100) | 6.1 N | 0.02 s |

- **Nobody was pressed on until the time was up any more, and every spoon came out.** All marks for "by sight" would be met by these rows too.
- **My rule for this check, never more than 10 N for longer than 1 s, was missed for 4 of the 100 who clamp:** 4.1, 4.0, 2.2 and 1.6 s. In three of them the person's own clamp squeezes the spoon
  against lip and corner of the mouth, which my count gives to the robot because it is not teeth on spoon alone; in the fourth the robot pressed on the lower lip with up to 14 N.
- **The repairs cost no food:** the same 100 people with a usual bite are fed in 80 of 100 with and without them, and it is the same 80. So the test's 87 of 100 and this 80 of 100 are two draws of people, and
  about 80 to 87 % is what to expect.

This is a check, not a second test: its people were used once, but the repairs were made after seeing the test. The arm hitting a hand, see "What I got wrong", is not repaired by this. A robot for a person needs a stop of its own in the holder or in the hand that
does not depend on the program; that is not built here.

## Why some are not fed

| Not fed, of 100 (some for two reasons) | All | Too little food | Added force above 10 N | Push on the head | Spoon not out | Too deep | Not sure of the face, did not move |
|---|---|---|---|---|---|---|---|
| By sight, usual | 13 | 9 | 6 | 0 | 1 | 0 | 3 |
| By sight, firm | 18 | 7 | 11 | 1 | 1 | 1 | 1 |
| By sight, clamp | 23 | 5 | 18 | 3 | 0 | 1 | 0 |
| By sight, early | 14 | 8 | 6 | 0 | 0 | 0 | 2 |

- **11 of the 100 people in the group "clamp" did not clamp,** because their teeth never felt the spoon. Of the 89 who did, the robot fed 75 % (67) by sight and 74 % (66) told.
- **Clamping is the weak spot:** nearly 1 in 5 feels more than 10 N on top of the own bite, half of them for 12 ms or less, when the teeth snap on the spoon; the longest 0.45 s by sight.
- The robot depends on where it thinks the mouth is. Told a mouth that is 10 mm wrong it fed 36 % (18 of 50) of firm biters, 44 % (22 of 50) of clampers and 52 % (26 of 50) of early closers. Its own
  camera is off by about 2 mm.

## What each part is worth

First 50 people of a group, all told the mouth:

| | Firm | Clamp | Early |
|---|---|---|---|
| Everything | 92 % (46) | 74 % (37) | 92 % (46) |
| The bowl not drawn out to the handle | 64 % (32) | 78 % (39) | 86 % (43) |
| The gym's motors, 1 instead of 3 N m per joint | 86 % (43) | 72 % (36) | 88 % (44) |
| Teeth that hold the spoon twice as well (friction 0.5) | 90 % (45) | 78 % (39) | 92 % (46) |

The drop shape is what helps with a firm bite (28 points, p = 0.0005). The other differences are within chance. The stronger motors made no clear difference, and they are what made the stuck arm press so hard.

## How I count, and the stricter old count

Card 374 added up the sizes of all forces between spoon and person. Someone who bites with B newton adds 2 B to that sum without any robot. So I take the person's own bite off. **This is kinder to every
way.** By card 374's own count, fed well of 100:

| | Usual | Firm | Clamp | Early |
|---|---|---|---|---|
| New, by sight | 79 | 11 | 10 | 79 |
| New, told | 88 | 15 | 11 | 79 |
| Old way, told | 95 | 31 | 6 | 63 |

By that count hardly anybody with a hard bite can be fed at all, and for firm biters the new way is worse than the old one (15 against 31, p = 0.0015): it pulls against the teeth, while the old spoon often
simply stays in the mouth.

These rates are not compared with card 374's own, which was run with the old friction setting. The old way was run again here on the same people.

## What rests on measurements

- **Measured, in healthy people:** the force with which front teeth hold food (middle 0.4 to 1.0 N), the force and speed of biting through (up to 29 N, 300 N/s). Lip pressure on a spoon also in elderly people in care.
- **Assumed:** that a firm biter holds 2 to 4 N and never lets go; that a clamp is as strong as biting through a biscuit or a peanut (8 to 30 N) and lasts 2 to 8 s; how fast a mouth closes after a touch.
- **Not found:** any number for the bite reflex on a spoon, in newton or seconds.

So the two rows "firm" and "clamp" say how this robot copes with bites of that strength. They do not say what share of real people it can feed.

## What I got wrong

- **The ideal hand got the robot's settings and I never rehearsed them on it.** It moves without the arm's delay, so it went more than 55 mm deep in 17 to 31 of 100 people. That is why it stands below
  the robot in the test. With the settings from its own practice it feeds 94 to 97 of 100 other people per group
  (last row of the first table; of the people who clamp only 64 really did, and 60 of those were fed; one firm biter kept the spoon until the time was up).
- **The rehearsal had already shown one long, hard push and I missed it.** After feeding one practice person who clamps (1220406) the arm's second link pressed on the hand on the armrest with 87 N for 0.8 s. That is another
  cause: the arm looks for a free way before the bite, but not while it moves. It is **not repaired**. In the 800 test runs of the new way it did not come again; the robot itself touched only the two people above.
- In the first version teeth hooked the spoon behind the bowl, and a person who bites counted as pushed by the robot. Both were changed before the pass marks.

## Not tested

One spoonful of eight 5 mm balls; no soft or sticky food, no chewing, swallowing, coughing or turning away. No broken teeth or gums, no pain. No real spoon, camera or arm. The spoon starts loaded.
A person who clamps is fed by going on pulling gently; whether that is right for a real person is for a therapist to say.

## Next

1. Measure real bites with a spoon that holds a force sensor. It is worth more than any further simulation of this.
2. An arm that keeps clear of hands and body during the whole bite, not only when it plans the way, and a stop in the holder that lets go of the spoon by itself above a set force, tested on people who clamp.

## Run it again

```bash
export MUJOCO_GL=egl
python -m tools.hard_bite.run --ways told,sight,old,hand --first 1230000 --n 100 --out out
python -m tools.hard_bite.run --ways sight-repaired --first 1233000 --n 100 --out after        # with both repairs
python -m tools.hard_bite.analyse tools/hard_bite/results/test
python -m pytest tests/mujoco/test_hard_bite.py
```

Card 374's code (`tools/feed_faces`) has a few new switches, all off: its old rows come out the same to the last digit.

Signed: Claude Duet (Anthropic), cloud
