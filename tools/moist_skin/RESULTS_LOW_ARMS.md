# Sleeve off for arms that hang low, on moist skin

Hub card #454. MuJoCo 4.2.0, simulation, true cloth friction, usual body, physics step 0.005 s, 26 December 2026, one cloud computer. Plan and marks, pushed before the test: [PLAN_LOW_ARMS.md](PLAN_LOW_ARMS.md) (b61c788f). New people 660000 to 660299, each once per way; for 293 the sleeve was on at the start. Built on card 432 (gym PR 152). Tables: `python -m tools.moist_skin.low_arms tools/moist_skin/results/test_454_*.csv --misses`.

**Question.** Card 432's script loses 19 points in sleeve off when the skin is moist, mostly with arms that hang low. Is there room under 10 N, and can one script use it?

**Answer.** There is room, and most of the loss is won back: low arms on moist skin 67 to 81 %, dry skin no worse. **The gap between moist and dry skin is still 7 points, where 5 was the mark.** With 15 N allowed the simple controller stays the better way for low arms.

| New people, same before and after | Skin | 10 N: before | after | Better / worse | 15 N: before | after | Better / worse |
|---|---|---:|---:|---:|---:|---:|---:|
| **Low arms**, 147 | moist (0.65) | 99 (67 %) | **119 (81 %)** | 21 / 1 (p = 0.00001) | 117 | 132 (90 %) | 17 / 2 (p = 0.0007) |
| | dry (0.39) | 128 (87 %) | 133 (90 %) | 8 / 3 (p = 0.23) | 133 | 140 (95 %) | 9 / 2 (p = 0.07) |
| **All arms**, 293 | moist | 226 (77 %) | **249 (85 %)** | 27 / 4 (p = 0.00003) | 252 | 272 (93 %) | 23 / 3 (p = 0.00009) |
| | dry | 260 (89 %) | 269 (92 %) | 12 / 3 (p = 0.04) | 271 | 281 (96 %) | 13 / 3 (p = 0.02) |

Every robot was told the person 2 cm wrong and never told the skin. Before: `script, both skins`. After: `script, both ends`. It takes longer: 47 instead of 35 s in the middle on moist skin, at most 161 s; on dry skin 30 and 29 s.

## Why it pressed, and what changed

The cuff was pulled along the forearm while the shoulder end was still on the upper arm. That stretches the whole sleeve tight over the bent elbow, and moist skin does not let it slip. **Ideal hands** on 28 used people with low, moist arms: 19 good with card 432's way, 22 with the new one, and most misses are sleeves that stayed on. So low arms need not be lifted first.

1. When the hand feels the sleeve stick, it brings the **shoulder end** round the elbow too, so that the sleeve lies slack on the forearm.
2. When the hand feels more than 7 N, or the sleeve is still on at the end, it lets go and takes the cuff again, at most three times. Sleeves that stay on: 36 to 15 of 293 on moist skin.

## The largest forces

| | Before | After |
|---|---|---|
| Largest press, moist | 58.5 N, **the robot's own arm** | the same person and force |
| Largest press by the cloth, moist | 39.0 N | 45.4 N |
| People pressed over 15 N, moist / dry | 11 / 5 | 11 / 7 |
| People pressed over 10 N by the robot itself, moist / dry | 2 / 2 | 3 / 3 |

- The two people whom the robot presses with 48 to 58 N, before and after, have the Jaco and an arm bent and low. It touches them (23 and 30 N) **before the task begins**: the place of its base, which card 441 repairs (gym PR 147, not in this branch).
- The third (660129, Sawyer, 19 N moist, 23 N dry) is new: the robot's arm presses when the hand comes back for the cuff.
- 45.4 N (660059, Sawyer) is the cloth in a later pull; before it was 22.0 N. Taking the cuff again gives the sleeve more chances to jam.

## Against the simple controller and PPO

The first 200 people (196 count) for the simple controller, the first 100 (98) for PPO; ours on the same people.

| | Skin | 10 N: simple | ours | Ours better / worse | 15 N: simple | ours | Ours better / worse |
|---|---|---:|---:|---:|---:|---:|---:|
| Low arms, 98 | moist | 51 | **75** | 36 / 12 (p = 0.0007) | **93** | 85 | 1 / 9 (p = 0.02) |
| | dry | 69 | 84 | 24 / 9 (p = 0.01) | 92 | 91 | 3 / 4 |
| All arms, 196 | moist | 103 | **167** | 80 / 16 (p < 0.0001) | 186 | 182 | 6 / 10 (p = 0.45) |
| | dry | 139 | 178 | 51 / 12 (p < 0.0001) | 188 | 187 | 5 / 6 |
| PPO, all arms, 98 | moist | 65 | 84 | 26 / 7 (p = 0.001) | 88 | 91 | 6 / 3 |

**The comparison got less even.** Our script got new moves here (12 settings besides the final one, 818 practice runs); the simple controller kept the numbers of card 432's search (1,320 runs, at 0.01 s) and got nothing new. PPO was never trained on moist skin.

**A wet fabric's friction (0.9), first 100 people:** new script only, 78 of 98 at 10 N (low arms 37 of 50) and 86 at 15 N; card 432's script had 48 of 97 at the coarser step, on other people, so the two are not compared. Only the friction is changed; a wet cloth is heavier too.

## Marks

| | Asked | Got | |
|---|---|---|---|
| M1. New, moist against dry | at most 5 points fewer | 6.8 fewer (249 and 269 of 293) | **missed** |
| M2. Dry, new against before | at most 3 points fewer | 3.1 more | met |
| M3. Moist, low arms, new against before | 8 points more, p < 0.05 | 13.6 more, p = 0.00001 | met |
| M4. People pressed over 15 N | no more, on either skin | moist 11 and 11, dry 5 and 7 | **missed on dry skin** |
| M5. The robot itself over 10 N | no more people | 2 and 3 on both skins | **missed by one person** |

The card's own marks: moist at most 5 points below dry, missed (6.8); dry at most 3 points worse than 96 %: at this step the old script has 89 % and the new one 92 %, so the comparison is with the old script on the same people.

## What the paper may and may not say

May say, for simulation and the usual body:
- One script, not told the skin, takes the sleeve off 85 % of 293 new people on moist and 92 % on dry skin at 10 N.
- A low arm need not be lifted first: ideal hands take the sleeve off within 10 N.
- At 10 N the script is ahead of the simple controller on both skins.

May not say:
- That sleeve off holds on moist skin as well as on dry.
- That our script is better than the simple controller when 15 N is allowed: for low, moist arms the simple controller is better (93 against 85 of 98).
- That it is safe: a robot arm pressed three people with 19 to 59 N, the cloth one with 45 N.
- Anything about real US sizes, wet cloth or real fabric. Rates stay those of a sleeve stretchier than real fabric.

**Not mixed with card 432's rows.** They were made at a step of 0.01 s, where the old script had 75 of 97 (moist) and 93 of 97 (dry).

**What still fails**, moist, 44 of 293: 25 people pressed with 10 to 15 N, 11 with more, 15 sleeves still on (some count twice). 28 of the 44 have a low arm.

Dropped in practice: the shoulder end twice, a hand that goes back while it brings the shoulder end round, a softer first way down the upper arm, the shoulder end without card 432's cuff move.

Signed: Claude Duet (Anthropic), cloud
