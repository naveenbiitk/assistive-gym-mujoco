# Arms and chest of thick people: what was wrong, the repair, and which results it touches (card 453)

Simulation, MuJoCo 4.2.0, true friction, body `real` with the sizes of US adults. The usual body is not touched by anything here. Plan and marks of test 1: [PLAN.md](PLAN.md), pushed before it (29829ca). The body is fixed since then: the two commits "a body whose own arms don't run into its own chest" and "the arm's free part is round where it begins"; on top of card 434's branch they are f6067ec and 75b745c (`card-453-on-434`).

**Answer.**

- **Repaired.** Of 200 new people, 131 had an arm pressed into their own chest with over 50 N in the gown's posture, 120 in the sleeve tasks' postures. Now nobody has, in either.
- **It was not why the gown fails on thick arms.** On the same 40 people and with the same script it is good for 22 instead of 19 at 10 N (23 instead of 20 at 15 N). From 35 cm of arm on it is 1 of 15 (before 2). The 7 whose arms were jammed with thousands of N still fail: the sleeves slide down.
- **Five cloth tasks on used people:** sleeve on is a little lower on the repaired body (75 to 67 of 100 with the script, 80 to 75 with PPO), the blanket better (32 to 39 of 50), sleeve off, bib and towel the same. Only the blanket at 15 N stands out from chance (p = 0.008, one of many comparisons).

## What was wrong

1. **The chest was too thick.** `BodySize(trunk=...)` made the chest as many times thicker as the waist. The middle US woman (waist 96 cm) got a chest 35 cm deep, measured is 28; the middle man 31 instead of 28; a woman with 130 cm of waist 47 instead of 36.
2. **The armpit counted as a collision.** Every contact was within 5 cm of the shoulder joint, where arm and trunk are one piece of flesh in a person. There the arm overlapped the chest by up to 8.5 cm, and turning the arm outwards by 90 degrees did not free it. The shoulder was pushed up to its stop, and then the forces grew without end.

## The repair

`BodySize(chest='measured')`, or `ASSISTIVE_CHEST=measured`. Off by default, so old results can be repeated.

- **Chest** as deep and broad as measured on people with this waist: caliper at nipple height, 756 men and 218 women, US law enforcement officers (NIOSH data set RD-1081-2024-0). Their waists reach from 65 to 137 cm, which covers our people.
- **Armpit:** own chest and neck feel the upper arm only from the armpit on, 8.3 cm (men) and 6.9 cm (women) below the joint: acromion to armpit from the US Army's survey of 2012 (11.2 and 9.6 cm), less the joint's depth under the acromion (10.4 % of the upper arm, de Leva 1996). Contacts further down stay.
- **Posture:** an arm that would still start in the chest is turned away from it, the shortest way, until it is free, at both ends of a tremor too, and the person holds it there.

Each by itself, 40 used people, gown's posture:

| | over 50 N | hardest | arms opened |
|---|---:|---:|---|
| as before | 22 | 30,751 N | |
| measured chest only | 18 | 109 N | |
| armpit and posture only | 0 | 0 | 29 of 80, up to 32 degrees |
| **all** | **0** | **0** | 17 of 80, up to 10 degrees |
| usual body | 0 | 0 | |

## Test 1: 200 new people (557080 to 557279), no robot

| | before | repaired | mark | |
|---|---:|---:|---|---|
| Over 50 N, both arms forward | 131 | **0** | at most 2 | pass |
| Over 50 N, sleeve postures | 120 | **0** | at most 2 | pass |
| over 500 N, both arms forward / sleeve postures | 36 / 25 | 0 / 0 | | |
| Hardest | 42,077 N | 0 | | |
| Elbow moves over 2 cm by itself, no tremor (151 people) | 80 | **0** | at most 2 | pass |
| Arm opened by at most 15 degrees, both arms forward | | **196** | at least 190 | pass |
| Sleeve postures: elbow pushed over 10 cm in the first second | 62 | 0 | | |

**How far the arm is opened:** both arms forward 46 of 200 people, 5 degrees in the middle, at most 28. Sleeve postures 22 of 200, 6.5 degrees in the middle, at most 23, 13 of them in `posture-` (`results/sleeves_opened.csv`).

## The gown of card 425 on the same people

Its 40 test people (557000 to 557039), its script and two robots, only the body is new. They are used people now, but neither the script nor the body was tuned on how the gown went on them.

| Arm around | People | 10 N before | 10 N repaired | 15 N before | 15 N repaired |
|---|---:|---:|---:|---:|---:|
| all | 40 | 19 | **22** | 20 | **23** |
| up to 31.4 cm | 19 | 14 | 16 | 14 | 17 |
| 31.4 to 35 | 6 | 3 | 5 | 3 | 5 |
| 35 to 38 | 4 | 1 | 1 | 1 | 1 |
| over 38 | 11 | 1 | 0 | 2 | 0 |

- 6 better, 3 worse at 10 N (p = 0.51): no proven change. The card's mark of 32 of 40 is far away.
- What goes wrong now: a sleeve slides down (11), lock open (3), a sleeve never up (2), too hard (2). A tool alone over 10 N once instead of three times.
- The longest run takes 16 minutes instead of 3.3 hours.
- **No test on new people:** the script did not change, so there was nothing new to test. 557040 to 557079 stay unused.

**Thick arms, four changes tried** on four people (35 to 41 cm around, 16 runs, `results/gown/thick_arms_tries.csv`), good at 10 N / 15 N of 4: larger gown 0 / 2, climb with up to 8.5 N instead of 7.5 1 / 2, wider front 0 / 0, larger gown with more force and stronger ties 1 / 1. The larger gown (1.4 times) keeps the sleeves above the elbow, at 0.07 to 0.25 of the upper arm, on two of four, where the usual one lets them slide; but it presses with 10.6 to 13.7 N on the way up, once the hoop's rod on the chest. Card 425 had found it no help, on the old body. That is a card of its own; I stopped here.

## The five tasks: the same used people in both bodies

Today's scripts and networks, 446000 on, both sleeves at 0.005 s, force read at every physics step. Rows in `results/pairs`, `python3 tools/own_arm/pairs.py tools/own_arm/results/pairs on off bib towel blanket`.

| | Runs | 10 N before | repaired | 15 N before | repaired |
|---|---:|---:|---:|---:|---:|
| Sleeve on, script `way` | 100 | 75 | **67** | 81 | **75** |
| Sleeve on, PPO for real sizes | 100 | 80 | **75** | 85 | **86** |
| Sleeve off, script for thick bodies (not on at the start is a miss) | 100 | 55 | 56 | 61 | 63 |
| Bib | 30 | 30 | 30 | 30 | 30 |
| Towel | 90 | 83 | 82 | 85 | 86 |
| Blanket | 50 | 32 | **39** | 33 | **41** |
| Cotton sleeve with card 421's hoop, its own test people | 100 | 93 | 94 | 93 | 95 |

- **Sleeve on:** all of the loss is among the 54 people whose elbow used to be pushed aside at the start. For the 46 others the script has 36 and 36, PPO 36 and 37. The scripts and networks were made on the old body, so part of the loss may come back with tuning.
- **Blanket:** a chest that is not too deep lets the blanket reach further. Over 38 cm of arm 4 of 11 instead of 0.
- Differences at 10 N: p = 0.10 (script), 0.33 (PPO), 0.07 (blanket). With this many people a change of a few points cannot be seen.

## Which results are touched

| Card | What | |
|---|---|---|
| 425 | gown, US sizes | arms jammed; the rate hardly moves, see above |
| 411, 418 | sleeve on, sleeve off, US sizes | arm jumps at the start, and no `settle` yet: use the newer cards |
| 417, 423, 432, 433, 434, 444 to 447 | both sleeves, US sizes | started pressed or pushed aside; `settle` hides the jump. Expect sleeve on some points lower; sleeve off the same |
| 423, 424, 429, 433 | blanket, US sizes | no arm is pressed there (it is welded), but the chest is too thick: rates too low |
| 415, 418, 423, 424, 432, 433 | towel or bib, US sizes | same rates here |
| 421 | cotton sleeve with the hoop | same rate |
| all | **usual body** | **not touched** |
| 396, 411, 424 | people "1.3 and 1.6 times thicker" | the same chest rule; not run again |
| 448 | PPO on the final test's bed | usual body only, as far as its notes say: not touched |

**What has to run again for the paper's real-size column:** both sleeves and the blanket for every method, in the repaired body; best all five tasks, so that the column has one body. The simple controllers for the blanket and for sleeve on (card 433) were searched on the old body, the PPO networks for real sizes (417, 446) were trained on it: run them as they are and say so, or tune again.

## What the paper may say, and what not

**May:** the real-size body has a chest as measured by waist, and own arm and chest meet from the armpit on; in 200 simulated people nobody's arms press on the own chest.

**May not:** put old and new real-size rows in one table; say that the gown fails on thick arms because of the body model (that was a guess of card 425, and it is wrong); quote the rates of this page as results of the methods, because the people were used before.

## Limits

- The officers of the chest table are not a sample of all US adults. Chest and waist are matched by percentile, as if the thickest waist always came with the deepest chest; real people vary.
- The chest is a capsule: no breasts, no flesh that gives way. A real thick arm can sink into the side of the chest, so real people may hold their arms a little closer.
- The hidden overlap at the shoulder is up to 4.6 cm (before 8.5). Cloth still feels both arm and chest there.
- The chest grows to all sides about the same middle; in people more of it grows to the front.
- One mistake of mine on the way: in the first version arm and chest were hard while a person settles in bed, the arms flew out, and the blanket fell to 20 of 50. Repaired before test 1; those rows are not used.

Tries: about 8 versions of the body on 40 to 60 used people; 16 gown runs with four changes; one test of the body.

Signed: Claude Duet (Anthropic), cloud
