# Thick bodies: three causes, two of them ours, and a body that nobody has

Hub card #418. MuJoCo 4.2.0, simulation, true cloth friction, 24 December 2026, one cloud computer. Plans and marks, each pushed before its test: [PLAN.md](PLAN.md) (df712f1) and, for the towel's corrected version, [PLAN_TOWEL_2.md](PLAN_TOWEL_2.md) (e6e5db9). People 545000 to 545479, each once in every row. Tables: `python -m tools.thick_bodies.table tools/thick_bodies/results/test_*.csv`.

**Question.** Card 396: with thicker people the sleeve does not come off, the towel does not cover the chest, the bib presses on the neck. Is it the body, or is it us?

**Answer.** Mostly us. New people with body sizes of real US adults, at most 10 N, robots told the person 2 cm wrong:

| New people, real sizes | Before | After | Better / worse | Before and after, at most 15 N |
|---|---:|---:|---:|---:|
| **Sleeve off** (tube body) | 25 % (25 of 100) | **66 % (66)** | 45 / 4 (p < 0.0001) | 49, 74 % (49, 74) |
| **Towel, three places** (real body) | 60 % (125 of 210) | **77 % (161)** | 47 / 11 (p < 0.0001) | 66, 82 % (138, 173) |
| of these: chest | 36 % (25 of 70) | **67 % (47)** | 25 / 3 (p < 0.0001) | 39, 69 % (27, 48) |
| **Bib** (real body) | | **100 % (100 of 100)**, script unchanged | | 100 % (100) |

- **Sleeve off:** the narrow end stayed hooked behind the elbow. It now goes round the elbow first.
- **Towel:** it folded while the hands went down and then slid. It now comes down straight, and the robots watch its edge on the way.
- **Bib:** nothing was wrong with the script. Our thick body had a neck of 60 cm.

![A sleeve comes off an arm 1.6 times thicker, before and after](../../docs/media/thick_sleeve_off.gif)

*The same person (446000, a practice person) and robot. Both start with the sleeve put on by today's script. The robot is drawn half clear.*

## The body

The gym has one number for thickness. It made neck and shoulders as many times thicker as the belly: at 1.6 times a man's neck was 60 cm round and his shoulders stood at his chin. New: `neck` and `shoulders` in `BodySize`; left out, the body is as before.

**Real sizes** (`sizes.py`): one percentile is drawn for a person, and each part takes that percentile of its own table.

| cm round | the gym's body, women / men | thinnest 5 % | middle | thickest 5 % | Source |
|---|---|---|---|---|---|
| Waist | 71 / 86 | 73 / 78 | 96 / 102 | 130 / 133 | CDC 2015-2018, series 3 no. 46, tables 19, 20 |
| Upper arm | 22 / 27 | 25 / 28 | 32 / 34 | 43 / 43 | the same, tables 22, 23 |
| Neck | 31 / 38 | 30 / 36 | 34 / 41 | 39 / 45 | Framingham, Preis et al. 2010, mean and spread |
| Shoulders | | as the gym's | 3 to 6 % thicker | 10 to 15 % | skinfold under the shoulder blade, CDC 2003-2006, NHSR 10, tables 28, 29 |
| Legs | | 0.85 times | 1.0 | 1.26 times | calf of women, NHSR 10, table 34 |

The gym's woman is thinner than 95 % of US women at the waist, its man than about 85 %. *Shaped* below means: so many times thicker, but neck and shoulders grow by 0.3 and 0.17 of that, as in these tables.

## Sleeve off

Good: the arm is out of the sleeve, never more than 10 N. A sleeve that was not on at the start counts as a miss; beside it the rate of those with the sleeve on, as card 396 counted. Five robots in turn, four postures of the arm.

| New people, 10 N | As in card 396 | New start only | New start and repair | Better / worse | Of those with the sleeve on | 15 N |
|---|---:|---:|---:|---:|---:|---:|
| **Real arms, 24 to 43 cm round** | 25 % (25 of 100) | 31 % (31) | **66 % (66)** | 45 / 4 (p < 0.0001) | 25 of 77, then **66 of 93 (71 %)** | 49, 74 % |
| Usual arm (22, 27 cm) | 72 % (43 of 60) | | 73 % (44) | 10 / 9 | 43 of 60, 44 of 59 | 82, 78 % |
| 1.3 times (29, 35 cm) | 28 % (17 of 60) | | **72 % (43)** | 30 / 4 (p < 0.0001) | 17 of 49, 43 of 60 | 53, 78 % |
| 1.6 times (36, 43 cm) | 0 % (0 of 60) | | **50 % (30)** | 30 / 0 (p < 0.0001) | 0 of 25, 30 of 53 (57 %) | 15, 57 % |

In these rows the whole person grows with the arm, because the tube body has one number (`variants.py`): a man of 1.3 times has an average arm, not an average body. The laptop's Claude asked for each part apart. **Check with every part from its own table** (real body, 50 of the first test's people, so used): 40 % (20 of 50) before, **70 % (35)** after, 19 better, 4 worse, p = 0.003; with 15 N 52 and 70 %. The same 50 people in the tube body: 11, then 32. So the repair does not hang on the body; the old script does better on the real one.

1. **The start.** The task put the sleeve on with an old script. On real arms it was on for 77 of 100, with today's script for 93. That alone gives 25 to 31 %: not significant (p = 0.33).
2. **The cause.** The hand took the narrow end at its top and pulled along the forearm. The back of that end stayed behind the elbow. One practice person at 1.6 times: the end stretched from 48 to 155 cm round and pressed with 22 N.
3. **The repair** (`heel`, `round_the_elbow` in `tools/sleeve_off/run.py`): first take the narrow end at its outer back side, bring it straight on until it is 18 cm past the elbow, 10 cm along the forearm, let go; then as before. The same person: 5.4 N. Taking off lasts about 12 s longer.
4. **A mistake in the scene** (found by card 408): the shoulder end was tied to places 1 m beside its points and moved when the arm turned. Repaired for the new start only (`TIED_AT_THE_POINT`); old numbers stay as they were.

**What is left on real arms, 34 people:** 19 times the robot's own arm presses, 7 times the sleeve was not on, 7 times the cloth presses, once it stays on. **Panda 5 of 20, the other four robots 61 of 80 (76 %).** The robot's own arm is the work of cards 413 and 419.

**Usual people gain nothing:** ten better, nine worse. The cloth presses less often (9 to 3), the robot's own arm more often (5 to 10), above all the Jaco (11, now 5 of 12): today's script starts from other postures of the robot, chosen for putting the sleeve on. **Largest force after the repair: 53 N**, the robot's own arm on a usual person. Not safe for a person yet.

## Towel

Good: 90 % of the place covered after letting go, the face free, never more than 10 N.

| | Chest | Middle | Lower legs | All three | 15 N, all three |
|---|---:|---:|---:|---:|---:|
| **Second test, real bodies, 70 new people:** before | 36 % (25) | 69 % (48) | 74 % (52) | 60 % (125) | 66 % |
| **corrected repair** (`after2`) | **67 % (47)** | **80 % (56)** | **83 % (58)** | **77 % (161)** | 82 % |
| better / worse | 25 / 3 | 14 / 6 | 8 / 2 | 47 / 11 | 39 / 4 |
| First test, real bodies, 70 other new people: before | 34 % (24) | 77 % (54) | 89 % (62) | 67 % (140) | 71 % |
| first repair (`after`) | 61 % (43) | 81 % (57) | 94 % (66) | 79 % (166) | 85 % |
| better / worse | 21 / 2 | **11 / 8** | 4 / 0 | 36 / 10 | 35 / 6 |

**By waist, second test, all three places:** under 95 cm 77 to 88 % (46, 53 of 60), 95 to 110 cm 67 to 84 % (58, 73 of 87), over 110 cm 33 to 56 % (21, 35 of 63).

| First test, 40 new people each, 10 N | Chest | Middle | Lower legs | All three |
|---|---:|---:|---:|---:|
| Usual | 82 to 92 % | **92 to 78 %** | 90 to 100 % | 88 to 90 % (106, 108 of 120) |
| 1.3 times, shaped | 55 to 70 % | 88 to 82 % | 80 to 85 % | 74 to 79 % (89, 95) |
| 1.6 times, shaped | 5 to 35 % | 57 to 68 % | 75 to 78 % | 46 to 60 % (55, 72) |
| 1.6 times, body of card 396 | 12 to 62 % (5, 25 of 40) | | | |
| Short | 60 to 88 % (24, 35 of 40) | | | |

- **Chest, the cause.** The towel stopped 6 cm below the chin while still in the air. On the way down it got slack, fell in folds, and slid back, or jumped on by 4 to 7 cm when the hands let go. Broad shoulders also reach up beside the neck: with the edge 6 cm below the chin up to 24 % of the chest stay bare whatever the hands do. Short people lost the chest the same way.
- **Chest, the repair.** The hands start down 8 cm early and bring the edge to its place on the way, looking at it all the time (the same camera as before). It ends 4 cm below the chin, down to 5 mm where the body needs it.
- **Middle, the cause.** People on their side lie up to 1.28 m high, the robot's hand reaches 1.115 m. The towel was dragged over them, and a robot tipped over.
- **Middle, the repair, and our mistake in it.** The bed goes down by what is missing, at most 25 cm. The first version did that for flat people too. Their towel then caught on the feet: 8 of 70 got worse, and 7 of 40 usual people. The second version lets the bed down only for a body as high as the hands. That was seen after the first test, so it got its own plan and new people. There 6 of 70 are worse, all with 10.1 to 10.5 N; with 15 N nobody is.
- **Usual people** with the corrected version, checked on the first test's people, so not new: 106 to 113 of 120 (middle 37 and 37 of 40).
- **What is left** (49 of 210): too little covered 27, over 10 N 15, a robot's base against the person 9, a stop 5, the face 2.
- **The hardest press of all: 426 N, a robot's base driving against the shins of a very thick person on the side** (before the repair 371 N, the same person). Their legs reach over the edge of the bed, and the script does not look at them. Six of 70 people, waists 115 to 133 cm. A robot must stop there; ours does not yet. **Corrected by card 424:** that person had fallen out of bed at our start, before the robot came. See [the results there](../base_clear/RESULTS.md).

## Bib

Good: 90 % of the chest covered, face free, at most 2 N on the neck and 10 N in all. The script is the common command's, unchanged.

| New people | Good, 10 N and 15 N | Force on the neck, middle / most |
|---|---:|---:|
| **Real sizes** | **100 % (100 of 100)** | 0.4 / 1.5 N |
| Usual | 98 % (39 of 40) | 0.4 / 1.1 N |
| 1.3 times, body of card 396 / shaped | 92 % (37 of 40) / 100 % (40) | 0.6 / 2.2, 0.4 / 1.3 N |
| 1.6 times, body of card 396 / shaped | **50 % (20 of 40) / 100 % (40)** | 1.7 / 4.2, 0.4 / 1.6 N |

Same people, same script, only neck and shoulders differ: 20 better, none worse, p < 0.0001.

## Ideal hands: what does not go within 10 N

Used people, a point in the air in place of the robot, told the person exactly, same path.

| | Good, 10 N | 15 N |
|---|---:|---:|
| Sleeve off, real arms / 1.6 times (sleeve on at the start) | 14 of 20 / 11 of 17 | 17, 15 |
| Towel, chest, real / 1.6 shaped | 13, **7** of 21 | 14, 8 |
| Towel, middle, real / 1.6 shaped | 17, 15 of 21 | 18, 19 |
| Towel, lower legs, real / 1.6 shaped | 20, 17 of 21 | 20, 18 |
| Bib, real / 1.6 shaped | 24, 24 of 24 | 24, 24 |

- **The chest of a very thick person does not go with this towel and this rule**, whoever holds it: 90 % of a chest that reaches up beside the neck, and nothing on the face. The force is not the reason (15 N changes nothing).
- **The sleeve needs nearly all of the 10 N** when its ends are brought past a thick elbow, 5 to 7 N in the middle, over 10 N for about one in four. Here 15 N helps.
- The ideal hands use our path. A better path may do better.

## Marks

| Mark, at 10 N | Result | |
|---|---|---|
| S1. Sleeve off, real arms, sleeve on at the start: at least 60 % | 71 % | met |
| S2. All people: 25 points more, p < 0.001 | +41, p < 0.0001 | met |
| S3. 1.6 times, sleeve on at the start: at least 50 % | 57 % | met |
| S4. Usual arm, all people: at most 5 points worse | 72 to 73 % | met |
| T1. Towel on the chest, real: at least 60 %, 25 points more, p < 0.001 | 61 %, +27, p < 0.0001 | met |
| T2. All three places, real: at least 75 % | 79 % | met |
| T3. Usual, all three: at most 3 points worse | 2 better | met |
| B1. Bib, real: at least 85 % | 100 % | met |
| B2. Bib, 1.6 times, shaped against card 396's body: 25 points more | +50 | met |
| U1. Second test, all three: at least 78 %, 10 points more, p < 0.001 | **77 %**, +17, p < 0.0001 | **missed** by one point |
| U2. Chest: at least 55 %, 20 points more, p < 0.001 | 67 %, +31, p < 0.0001 | met |
| U3. Middle: not worse, at most 3 people worse | 69 to 80 %, **6 people worse** | **missed** |
| U4. Waist under 95 cm: not worse | 77 to 88 % | met |

## What the paper can say

- **Can:** in simulation, for body sizes of US adults and at most 10 N, our scripts take the sleeve off 66 % (71 % of those who had it on; 70 % of 50 with every part of the body at its own size), lay the towel well in 77 % and the bib in 100 %.
- **Can:** the losses that card 396 found on thick people in these tasks came mostly from our scripts and from an unreal body, not from a limit of robots. **Its rows for thick people, sleeve off, towel on the chest and bib, should be replaced by these.** So should any bib or chest number made with the gym's thickness.
- **Can:** the gym's usual body is easier than real people: the old towel script gets 88 % on it and 60 to 67 % on real sizes. A comparison of methods should use real sizes.
- **Must:** give the start with "sleeve off". It has the sleeve on already, held at the shoulder end as by a garment.
- **Cannot:** a rate for real clothing. The sleeve stretches far more than real fabric (#395, #408); the cloth here weighs 0.146 (sleeve), 0.45 (towel) and 0.42 kg per square metre (bib), friction 0.39 (sleeve) and 0.45.
- **Cannot:** anything about soft flesh: a belly, a breast or a double chin does not give way here. Shoulders follow one skinfold, legs one calf table, and all parts of a person share one percentile. Real ones do so less strictly (neck and waist: r = 0.75 to 0.78).
- **Cannot:** that the bed may be let down with anybody in it. It is assumed that a nurse or the bed's motor does it before the towel comes; the simulation starts with the bed down.
- Not reviewed by another agent yet. The body's sizes answer the note of the laptop's Claude on #418 (trunk and legs apart from the arm).
- The arm is a healthy one that holds its pose; nobody was tested here with a weak or trembling thick arm, or lying on the front.

**Tries, all on used people.** Towel 19 variants before the first test and 3 before the second, sleeve 9, bib none; 1,653 practice runs before the first test, 342 before the second. Dropped: hands that go on by a fixed 4 to 12 cm (covers the face), following the edge without starting early (the same), the sleeve without first bringing down its shoulder end (no gain).

## Run it

```
export ASSISTIVE_FRICTION=true
ASSISTIVE_BODY=tubes python -m tools.thick_bodies.off --people 446000-446019 --bodies "real" --ways "old|;new2|;new2|after" --out rows.csv
ASSISTIVE_BODY=real python -m tools.thick_bodies.run --task towel --people 516000-516020 --bodies "usual;real" --ways "|;|after2;ideal|after2" --out rows.csv
ASSISTIVE_BODY=real python -m tools.thick_bodies.run --task bib --people 516000-516023 --bodies "1.6;1.6 shaped;real" --ways "|" --out rows.csv
```

In the common command: towel `script|...` with the text `TOWEL_2` of `tools/thick_bodies/run.py`, sleeve off with `HEEL` of `off.py`. It is not changed there: that command is card 389's.

Signed: Claude Duet (Anthropic), cloud
