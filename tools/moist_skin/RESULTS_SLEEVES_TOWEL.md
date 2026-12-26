# Sleeves and towel that hold for dry and for moist skin

Hub card #432. MuJoCo 4.2.0, simulation, true cloth friction, 25 December 2026, one cloud computer. Plan and marks, pushed before the test: [PLAN_SLEEVES_TOWEL.md](PLAN_SLEEVES_TOWEL.md) (e221b23). New people 598300 to 598699, each once per way. Built on card 433 (gym PR 142, 148). Tables: `python -m tools.moist_skin.both tools/moist_skin/results/test_432_{on,off,towel,real}*.csv --by`.

**Question.** Card 415 made one bib and one blanket script that hold on moist skin. Do the towel and the sleeves hold as they are, and if not, can one script a task hold on both skins without being told which it is?

**Answer.** The towel nearly holds as it is, the sleeves do not. One repaired script a task gives most of it back and costs nothing on dry skin, but **taking a sleeve off stays clearly worse on moist skin**. Robots told the person 2 cm wrong, the same people before and after, usual body:

| New people | Skin | 10 N: before | after | Better / worse | 15 N: before | after | Hardest press, before and after |
|---|---|---:|---:|---:|---:|---:|---:|
| **Sleeve on** | moist (0.65) | 59 of 100 | **86** | 29 / 2 (p < 0.0001) | 64 | 90 | 13.0, 12.9 N |
| | dry (0.39) | 94 of 100 | 92 | 1 / 3 (p = 0.62) | 95 | 94 | 10.4, 13.1 N |
| **Sleeve off** | moist | 62 of 97 | **75** | 15 / 2 (p = 0.002) | 83 | 89 | 45.8, 42.7 N |
| | dry | 93 of 97 | 93 | 1 / 1 | 95 | 94 | 11.5, 11.5 N |
| **Towel**, all three places | moist (0.65) | 270 of 300 | **280** | 17 / 7 (p = 0.06) | 287 | 288 | 22.4, 20.3 N |
| | dry (0.45) | 288 of 300 | 295 | 8 / 1 (p = 0.04) | 295 | 297 | 21.3, 10.5 N |
| of it over the hips, the only place that was changed | moist | 76 of 100 | 86 | 17 / 7 (p = 0.06) | 90 | 91 | 22.4, 20.3 N |
| | dry | 92 of 100 | 99 | 8 / 1 (p = 0.04) | 98 | 100 | |

Every hard press in this table is the cloth's. Moist against dry, new ways, 10 N: sleeve on 86 against 92 (p = 0.07), sleeve off 75 against 93 (p = 0.0001), towel 280 against 295 (p = 0.0007).

![Sleeve on, moist skin, before and after](../../docs/media/sleeve_on_moist_skin.gif)

*A practice person (562284) whose arm hangs low. Before, the sleeve sticks round the elbow; now it comes up the upper arm.*

## Real US sizes

| 50 new people | Skin | 10 N: before | after | Better / worse | 15 N: before | after | Hardest press, before and after |
|---|---|---:|---:|---:|---:|---:|---:|
| **Sleeve on** | moist | 5 of 50 | **30** | 25 / 0 (p < 0.0001) | 6 | 34 | 21.1, **69 N** |
| | dry | 35 of 50 | 42 | 9 / 2 (p = 0.07) | 41 | 44 | 13.3, **65 N** |
| Sleeve off (card 418's script, unchanged) | moist | 32 of 41 | | | 35 | | 18.0 N |
| | dry | 36 of 41 | | | 40 | | 14.9 N |
| Towel, three places | moist | 134 of 150 | 139 | 6 / 1 (p = 0.12) | 142 | 143 | 15.4, 12.2 N |
| | dry | 137 of 150 | 139 | 3 / 1 | 141 | 141 | 12.8, 11.6 N |

The 65 and 69 N are the PR2's own arm on one person (598602, thick arm) on both skins, with the new sleeve-on way only.

**These rates may change.** Card 425 found that the real-size body presses some thick arms into the chest, a fault of the model that card 453 repairs. Before any robot moved (`own_arm.py`):

| Upper arm on the person's own chest | People | Sleeve on, new, dry | moist |
|---|---:|---:|---:|
| no more than 118 N (27 of them 0) | 43 | 39 | 29 |
| 316 to 2,540 N | 7 | 3 | 1 |

At the start of sleeve off it is 5 of the 50, and the sleeve was on none of them, so none counts there. Nobody was taken out of the tables above. The person with 69 N is one of the seven. The towel's people lie in bed and were not measured.

## The simple controller, tuned on both skins too

| Usual body, 10 N (15 N) | Skin | Simple, today's numbers | Simple, tuned on both skins | Our script, new | Script against tuned simple, 10 N | 15 N | PPO |
|---|---|---:|---:|---:|---:|---:|---:|
| Sleeve on, of 100 | moist | 52 (56) | 66 (73) | **86 (90)** | 25 / 5, p = 0.0003 | 20 / 3, p = 0.0005 | 82 (88) |
| | dry | 87 (91) | 85 (91) | 92 (94) | 9 / 2, p = 0.07 | 5 / 2, p = 0.45 | |
| Sleeve off, of 97 | moist | 36 (82) | 50 (93) | **75** (89) | 35 / 10, p = 0.0003 | 2 / 6, p = 0.29 | 57 (88) |
| | dry | 56 (94) | 52 (93) | **93** (94) | 42 / 1, p < 0.0001 | 2 / 1, p = 1 | |
| Towel, of 300 | moist | 251 (255) | 254 (256) | **280 (288)** | 30 / 10, p = 0.002 | 32 / 5, p < 0.0001 | |
| | dry | 275 (276) | 276 (277) | **295 (297)** | 21 / 2, p < 0.0001 | 21 / 1, p < 0.0001 | |

- **Sleeve off with 15 N allowed: the tuned simple controller is as good as our script on moist skin** (93 and 89 of 97), and it loses nothing between dry and moist. The script's lead is gentleness, not success.
- **PPO, never trained on moist skin, holds the sleeve on nearly as well as our repaired script** (82 and 86 of 100).
- The towel's lead comes from the chest. While this test ran, card 433 finished the simple controller's own numbers for the chest. **Run after the plan, on the same 100 people:** chest 90 instead of 70 of 100 on moist and 89 instead of 75 on dry skin (script 94 and 97). With them the simple controller has 271 of 300 on moist skin, the script 280, so the towel's lead is small.

## How far it holds

| Friction 0.9, as untreated skin on a wet fabric, new ways only | 10 N | 15 N | Hardest press |
|---|---:|---:|---:|
| Sleeve on | 66 of 100 (arm that hangs low: 0 of 15) | 70 | 15.5 N |
| Sleeve off | **48 of 97** (arm low, or bent and low: 9 of 47) | 58 | 69 N, the robot's own arm |
| Towel | 278 of 300 | 289 | 14.8 N |

Only the friction is changed. A wet cloth is heavier too, and that is not in it. The sleeve scripts are not for wet cloth.

## The cotton sleeve on its half hoop (card 421), unchanged

| 50 new people, on at 10 N | Dry | Moist | Hardest press, dry and moist |
|---|---:|---:|---:|
| Usual body | 50 | 50 | 5.4, 7.5 N |
| Real US sizes | 49 | 47 (0 better, 2 worse) | 24.9, 24.4 N |

15 N gives the same counts. The hoop keeps the cloth open round the elbow, so nothing sticks there. This is the only sleeve here made of measured cotton.

## Marks

| | Asked | Got | |
|---|---|---|---|
| M1. Moist against dry, new ways | at most 5 points fewer | sleeve on 6, **sleeve off 19**, towel 5 | **missed for both sleeves**, met for the towel |
| M2. Dry, new against today's | at most 3 points fewer | sleeve on 2 fewer, sleeve off 0, towel 2 more | met |
| M3. Moist, new against today's | sleeves 15 points and p < 0.01, towel at the hips 8 points and p < 0.05 | sleeve on 27 (p < 0.0001), sleeve off 13 (p = 0.002), hips 10 (p = 0.06) | met for sleeve on, **missed for sleeve off and for the towel** |
| M4. Robot itself over 10 N, usual body | no more often than today | 0 of all runs with either | met |
| M5. Real sizes, sleeve on | moist 30 points more, p < 0.01; dry at most 3 fewer | moist 50 more (p < 0.0001), dry 14 more | met |
| M6. Real sizes, moist against dry | at most 5 points fewer | towel 0, sleeve off 10 (32 and 36 of 41, p = 0.29) | met for the towel, **missed for sleeve off** |
| M7. Cotton sleeve, usual body | at most 5 points fewer | 0 | met |

## What the paper may and may not say

May say, for simulation:
- One script a task, not told the skin, puts a sleeve on 86 % (moist) and 92 % (dry) of 100 new people at 10 N, and lays the towel right in 93 and 98 % of 300 cases.
- Scripts made on dry skin lose 35 of 100 people with the sleeve on moist skin. Friction has to be varied in any test of dressing robots.
- The simple controller got the same search on both skins and stays behind on moist skin at 10 N.

May not say:
- That sleeve off holds on moist skin: 77 against 96 %.
- That our script beats the simple controller at taking a sleeve off when 15 N is allowed.
- That the towel's new path over the hips is proven better on moist skin (p = 0.06).
- Any sleeve rate as a rate for real fabric: this sleeve is stretchier, and "on" means in the robot's hand (cards 395, 397). Nothing about wet cloth. No sleeve rate on real sizes before card 453.

## What was tried

| | Settings by hand | Runs with them | Searched |
|---|---:|---:|---|
| Sleeve on | 61, of them 33 only with ideal hands | 1,265 | 5 rounds of 8 settings, 696 runs; one more search stopped after its first round, 112 runs |
| Sleeve off | 31 | 1,340 | |
| Towel | 16 | 631 | |
| Simple controller | | | sleeve on and off 10 rounds of 8 each, 1,320 runs each; towel 5 rounds, 732 runs |

Practice took 9,900 runs with today's ways, the test 5,200. These counts replace the plan's, which were made in haste. The plan also gave two practice numbers of an earlier setting for sleeve on; the tested one had 49 of 60 on moist and 51 of 60 on dry skin.

Dropped: going round the elbow for everybody (dry skin 3 to 4 of 39 worse), a lower bed for the towel over the hips (dry 14 to 16 of 25), a hand that stays closer to the arm, or rocks to and fro as PPO does.

**What still fails.** Sleeve off, moist: 14 of the 22 misses are pushes a little over 10 N while the sleeve comes off (10.0 to 14.6 N), one is 43 N, seven sleeves stay on; arms that hang low, bent or not, have 16 of the 22 misses. Sleeve on, moist: raised and low arms (9 of 14 misses).

Sleeve-off rows have the robots' old stand; card 441 moves it for 1 person in 70.

Signed: Claude Duet (Anthropic), cloud
