# Sleeve off, one way for 10 and for 15 N

Hub card #463. MuJoCo 4.2.0, simulation, true cloth friction, usual body, physics step 0.005 s, 26 December 2026, one cloud computer. Plan and marks, pushed before the test: [PLAN_LIFTS.md](PLAN_LIFTS.md) (53eaa856). New people 690000 to 690199, each once per way and skin; for 190 the sleeve was on at the start. Tables: `python -m tools.moist_skin.lifts tools/moist_skin/results/test_463_*.csv --misses`.

**Question.** With 10 N allowed our script was the better way to take a sleeve off a low arm with moist skin, with 15 N the simple controller. Is there one way that is good at both limits?

**Answer. Over all arms yes, for low arms on moist skin not quite.** The combined way (`script, lifts`) is at 10 N as good as the script on moist and better on dry skin, and at 15 N level with the simple controller. For low arms on moist skin it stays 3 people behind the script at 10 N and 4 behind the simple controller at 15 N, of 95: two marks missed, so by the plan's own rule "good at both limits" is not reached.

| New people | Skin | Limit | New | Card 454's script | New better / worse | Simple controller, searched again | New better / worse |
|---|---|---|---:|---:|---:|---:|---:|
| **All arms**, 190 | moist (0.65) | 10 N | **164 (86 %)** | 164 (86 %) | 14 / 14 | 144 (76 %) | 39 / 19 (p = 0.01) |
| | | 15 N | 185 (97 %) | 178 (94 %) | 9 / 2 (p = 0.07) | **189 (99 %)** | 1 / 5 (p = 0.22) |
| | dry (0.39) | 10 N | **185 (97 %)** | 178 (94 %) | 7 / 0 (p = 0.02) | 138 (73 %) | 49 / 2 (p < 0.0001) |
| | | 15 N | **188 (99 %)** | 182 (96 %) | 6 / 0 (p = 0.03) | 184 (97 %) | 5 / 1 (p = 0.22) |
| **Low arms**, 95 | moist | 10 N | 77 (81 %) | **80 (84 %)** | 7 / 10 (p = 0.63) | 68 (72 %) | 23 / 14 (p = 0.19) |
| | | 15 N | 90 (95 %) | 87 (92 %) | 5 / 2 (p = 0.45) | **94 (99 %)** | 1 / 5 (p = 0.22) |
| | dry | 10 N | **91 (96 %)** | 88 (93 %) | 3 / 0 | 56 (59 %) | 36 / 1 (p < 0.0001) |
| | | 15 N | **93 (98 %)** | 91 (96 %) | 2 / 0 | 90 (95 %) | 4 / 1 |

p: sign test on the same people, not corrected for the number of comparisons. Every robot was told the person 2 cm wrong and never told the skin.

## What it does

1. Card 454's script begins, unchanged. Where nothing sticks (84 of 190 people on moist, 138 on dry skin) that is all, and it presses with 0 to 5 N: 83 and 137 of them are good at 10 N.
2. At the **first sign that the sleeve sticks** the slow pull takes over: more than 2 N with the cuff not past the elbow, more than 3 N with the shoulder end not past it, or a grip that ended with the sleeve still on.
3. The slow pull is the simple controller's path, higher: the hand takes the cuff at its top and lifts it 42 cm above the finger tips instead of dragging it along the forearm. It slows from 2.5 N on and holds 5 N while the cloth creeps along; after 30 s it may use more, up to 9 N. After such a change 81 of 106 people are good at 10 N on moist skin, 102 at 15 N.

It takes 46 s in the middle on moist and 30 s on dry skin, at most 196 s. The script takes 37 and 30 s, the simple controller 55 s.

## The largest forces, and who made them

| | New | Card 454's script | Simple controller, searched again |
|---|---|---|---|
| Middle person, moist / dry | 7.3 / 2.7 N | 4.9 / 2.6 N | 8.7 / 8.0 N |
| Largest by a robot | **84.1 N** (690155, moist) | 73.2 N, the same person | 0 N |
| Largest by the cloth | 20.6 N | 49.0 N | **15.9 N** |
| People over 15 N, moist / dry | 5 / 1 | 6 / 5 | 0 / 4 |
| People over 10 N by the robot itself | 1 / 0 | 1 / 0 | 0 / 0 |
| Sleeve still on, moist / dry | 1 / 1 | 7 / 4 | 1 / 2 |

- **690155**, the Baxter, an arm bent and low: its gripper's finger drives into the upper arm when the hand comes back for the cuff. Card 454's script does the same; the simple controller comes only once and does not touch the person.
- 690078 (Panda, 20.6 N moist, 15.1 N dry) and 690096 (Jaco, 15.9 N) are pressed by the cloth in the script's **first move**, when the shoulder end is brought down the upper arm. That move is the same in both scripts.
- 690188 (Panda, 18.6 N) and 690147 (PR2, 15.3 N) are pressed by the cloth while the cuff is pulled.
- **The simple controller is the way without surprises:** nobody of 380 runs above 15.9 N, and the robot itself never touches anyone. It pays with a steady 8 to 9 N.

## Marks

| | Asked | Got | |
|---|---|---|---|
| M1. Low arms, moist, 10 N, against card 454's script | no fewer people | 77 and 80 of 95 | **missed by 3 people** |
| M2. Low arms, moist, 15 N, against the simple controller | at most 3 points fewer | 90 and 94 of 95, 4.2 points fewer | **missed** |
| M3. All arms, 10 N, against card 454's script | at most 3 points fewer | moist level, dry 3.7 points more | met |
| M4. All arms, 15 N, against the simple controller | at most 3 points fewer | moist 2.1 fewer, dry 2.1 more | met |
| M5. New, moist against dry, 10 N | at most 5 points fewer | 11.1 fewer (164 and 185 of 190) | **missed** |
| M6. People over 15 N, and over 10 N by the robot itself | no more than with card 454's script | 5 against 6 and 1 against 5; 1 against 1 and 0 against 0 | met |

None of the differences behind M1 and M2 is proven either way: 95 people are few for 3 points.

## Is the comparison fair?

- **The simple controller was searched again at this step:** 18 settings, 540 runs, until the last six settings were within one person of each other. Slower is better for it too, and the classic hand that gives way (`gives way, both skins`). On the first 100 test people (93 count) the search is worth 12 people on moist skin at 10 N and nothing on dry skin: card 432's numbers had 59 (93 with 15 N) and 64 (92), the searched ones 71 (93) and 65 (90).
- Our way had more: 27 settings and about 1,390 runs, on top of card 454's 818. The report says so because the card asked for equal tries.
- **The lead of our script at 10 N was partly missing tuning.** Card 454 had 167 against 103 of 196 on moist skin; against the searched controller it is 164 against 144 of 190.
- Card 441's place of the robot's base is in, for every way: it moved for two of the 200 people (690026, 690046).

## Does the order hold at a finer step?

The first 40 people (38 count), moist skin, at 0.0025 s beside 0.005 s. No mark, and few people:

| | 0.005 s: 10 N (15 N) | 0.0025 s: 10 N (15 N) | Middle force | Largest |
|---|---:|---:|---:|---:|
| New | 33 (38) | 33 (37) | 7.3, 7.5 N | 14.1, 11.1 N |
| Card 454's script | 31 (37) | 31 (37) | 4.4, 5.3 N | 14.7, 13.6 N |
| Simple controller, searched again | 28 (38) | 30 (37) | 9.2, 9.1 N | 12.9, 16.4 N |

The order at 10 N holds. At 0.01 s an earlier version of the slow pull pressed three used people with 9.8, 13.8 and 15.2 N, so this way should not be run at that step without a check.

## What the paper may and may not say

May say, for simulation and the usual body:
- One way, not told the skin, takes the sleeve off 86 % of new people on moist and 97 % on dry skin at 10 N, and 97 and 99 % at 15 N.
- At 10 N it is ahead of a simple controller that was searched as well (moist 86 against 76 %, dry 97 against 73 %). At 15 N the two are level.
- Lifting the cuff slowly, with a hand that holds a small force, gets off the sleeves that stick.

May not say:
- That it is the best way for low arms on moist skin: there the script is 3 people ahead at 10 N and the simple controller 4 at 15 N, neither proven.
- That moist skin is as good as dry: 11 points behind at 10 N.
- That our way is better than simple control when 15 N is allowed.
- That it is safe: a robot pressed one person with 84 N, the cloth another with 21 N.
- Anything about real US sizes, wet cloth or real fabric. Rates stay those of a sleeve stretchier than real fabric.

**Not mixed with older rows.** Card 454's rows have the same step, but the old place of the robot's base; card 432's have a step of 0.01 s.

**What still fails**, moist, 26 of 190 at 10 N: all of them pressed with more than 10 N, 21 with 10 to 15 N; for one the sleeve also stayed on. 18 of the 26 have a low arm. In the three practice runs that were traced, the largest force was a short knock when the stretched sleeve sprang off the elbow, shorter than 0.1 s.

Dropped in practice: the slow pull alone or at once for bent or trembling arms (dry skin 50 against 59 of 60), the shoulder end brought round the elbow before it (the robot pressed 78 N once), the change only after a failed grip (5 instead of 24 of 42 saved), other forces, speeds and heights.

Signed: Claude Duet (Anthropic), cloud
