# Feeding people who bite hard, or who close the mouth as soon as the spoon touches (research-hub card 399)

Written and committed before any test person was run. MuJoCo 4.2.0, the gym's **body with real legs** (`ASSISTIVE_BODY=real`), elliptic friction cone with
`impratio` 100 (`MOUTH_FRICTION=true`, the setting of card 381; card 374 ran without it, so its rates are not compared with these).

## Question

Card 374's robot fed 86 % of people who hardly bite. With a jaw that presses with 2 N it was 39 of 100, and of people who close the mouth as soon as they feel the spoon it
fed 33 of 47. Can a robot feed them safely?

## The people

Faces, mouths, tremor, weakness and the ways to open the mouth are card 374's. New is how they close it. What is measured and what is assumed stands in [REFERENCES.md](REFERENCES.md).

| Group | How they close the mouth |
|---|---|
| usual | hold the spoon between the teeth with 0.3 to 2.1 N, middle 0.8 N (measured in healthy people) |
| firm | bite with 2 to 4 N and do not let go while something is between the teeth (assumed) |
| clamp | clamp with 8 to 30 N when the teeth feel the spoon, let go after 2 to 8 s (force as measured for biting through food; the rest assumed) |
| early | close the mouth 0.03 to 0.2 s after the first touch, or when the spoon is 12 mm in (assumed) |

They move 50 times a second and the muscle's force changes in every physics step, whoever holds the spoon.

## The measure, and what was wrong with the old one

Card 374 added up the sizes of all forces between spoon and person. Somebody who bites on a spoon with B newton adds 2 B to that sum, upper and lower teeth, without any robot: at
5 N of their own bite the mark of 10 N is broken by a spoon that nobody holds. So part of card 374's "39 of 100" was the person's own bite. Here:

**Fed well** means all of these, for one spoon with the gym's 8 pieces of food:

1. at least 6 of the 8 pieces lie in the mouth behind the lips, and the spoon is out again, at least 1 cm in front of the lips, within 40 s;
2. the **added force** is never above 10 N at any physics step (5 ms): all forces of spoon and robot on the person, less the person's own bite. The own bite follows from the jaw's muscle and
   the lever of the teeth that carry it (`measure.py`). A tooth that hits the spoon because the person's own jaw snaps shut counts as added;
3. spoon and robot together never push or pull the head as a whole with more than 10 N;
4. the spoon's front end is never more than 55 mm behind the lips.

**This count is kinder than card 374's to every way that is compared, also to the old one.** The stricter old count stands beside every result.

## What I found on practice people

* **Early closers:** the food lay on 4 cm of the spoon, and the rear pieces were still in front of the lips when the mouth closed. Repair: a short, wide spoon (30 by 39 mm) with
  the food at its front end (3, 3 and 2 pieces instead of four rows of 2), which goes in at 16 instead of 6 cm/s, and goes on in gently when the lips have closed.
* **Biters:** the teeth close beside the handle, behind the bowl, and hook it. With an ideal hand it wriggles free, with an arm it stays. Repair: the bowl is drawn out to the handle like
  a drop, so that nothing is left to hook. And the robot pulls with at most 4.5 N, reads that from the holder's spring, stops pulling when the spoon does not come within 1 s, waits 1 s, and tries again: as carers are told to
  do ("not pulling on spoon when biting on it").
* **The arm:** the gym gives every joint of the Jaco 1 N m, which is a pull of 2 to 3 N at the spoon. The real arm carries 1.6 kg in mid-range with this hand (Kinova's data sheet). Here every joint has 3 N m, and
  the gym's 1 N m is a check.

## The ways

| Name | What | Test people |
|---|---|---|
| hand | an ideal hand (no arm), told the mouth, the new spoon | 4 x 100 |
| **told** | the wheelchair-mounted Jaco, told the true mouth and when it is open | the same 4 x 100 |
| **sight** | the same robot, told nothing about the person: card 374's depth camera and mouth finder, not changed | the same 4 x 100 |
| old | card 374's robot, spoon, holder and way, told the mouth | the same 4 x 100 |
| no-drop | told, the same bowl but not drawn out to the handle | first 50 of firm, clamp, early |
| gym-motors | told, 1 N m per joint | first 50 of firm, clamp, early |
| grip | told, friction between teeth and spoon 0.5 instead of 0.25 | first 50 of firm, clamp, early |
| off10 | told a mouth that is 10 mm wrong | first 50 of firm, clamp, early |

No learning: the scripted way did not fail for a reason that learning would fix.

## People

Practice: 1220000 to 1220031 for every setting, 1220100 to 1220131 once afterwards, the rehearsal below on 1220200 to 1220529. **Test, used once:** usual 1230000 to 1230099, firm
1230100 to 1230199, clamp 1230200 to 1230299, early 1230300 to 1230399. Every person is in one group only.

## Pass marks

Rehearsal: 30 practice people per group.

| | Mark | Rehearsal |
|---|---|---|
| 1 | told, fed well: usual at least 85 %, firm 80 %, clamp 60 %, early 80 % | 93, 87, 70, 87 % |
| 2 | by sight, fed well: usual at least 75 %, firm 70 %, clamp 50 %, early 75 % | 83, 83, 53, 87 % |
| 3 | by sight, the spoon comes out again in at least 95 % of every group | 100 % each |
| 4 | by sight, never more than 10 N on the head as a whole in at least 90 % of every group | 100, 100, 93, 100 % |
| 5 | early closers, told: at least 20 points better than the old way on the same people, paired test p < 0.01 | 87 against 57 % |

No mark says that the new way is better for firm and clamp: by the new count the old way fed 83 and 67 % of them in the rehearsal, so there is little room. The difference is reported.

"A robot can feed people who bite firmly or close early" needs marks 1 to 5. For people who clamp the marks are low on purpose: half is not safe, and the result will say so.

## Will not be changed after this commit

People, mouth, camera, ways, measure, marks and seeds. If a bug turns up it is reported and the test is not repeated on the same people. An episode that ends with an error counts as not fed.

Signed: Claude Duet (Anthropic), cloud

## Added after the test (2026-12-24)

The test above was run once and its numbers stay as they are. Two things came out of it that needed another look, on people who were
in neither the practice nor the test:

- **The ideal hand** had been given the robot's settings, which were never rehearsed on it. `hand-own` is the same hand with the
  settings it had in its own practice: people 1231000 to 1231399.
- **The arm pressed on 2 of 800 people with 36 and 40 N until the time was up.** Both times its wrist was at the end of its range, and the
  arm went on turning it. `sight-limits` is `sight` with an arm that leaves such a joint out and lets the others do its part, and nothing
  else changed: people 1232000 to 1232399, held against the same pass marks. No run may press with more than 10 N for longer than 1 s.

`sight-limits` was stopped after usual and firm: 1 of these 200 people (1232126, firm) was pressed on for 30 s with 14 to 18 N in sum and 7 N on the head. Second cause: the spoon was
blocked by the lips and pressed into its holder, and card 374's sensor reading takes the size of the spring's way without its direction, so the robot took it for a spoon held by the teeth and
stayed. `sight-repaired` has both repairs: people 1233000 to 1233399, all four groups, the same marks and the same rule on long pushes. Whatever comes out of it is reported, with no further repair in this card.

To see whether the repairs cost food, `sight` without them was also run on 1233000 to 1233099 (usual). Decided after seeing the 80 of 100.
