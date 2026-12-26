# Sleeve off, arms that hang low, moist skin: plan and marks before the test (card 454)

MuJoCo 4.2.0, true cloth friction, usual body, a physics step of 0.005 s (hub decision of 24 December for both sleeves), every robot told the person 2 cm wrong and never told the skin. Moist skin is friction 0.65, dry 0.39, as in card 432; the sleeve went on over dry skin. Practice was on used people only.

**Cause.** The robot pulls the cuff along the forearm while the shoulder end is still on the upper arm. The whole sleeve is then stretched tight over the bent elbow: it presses on the back of the upper arm and on the underside of the forearm, about 5 N each, and on moist skin it does not slip. At the peak all nine rings are still on the arm.

**Is there room under 10 N?** Yes. Ideal hands (a point in the air that knows the arm exactly, used people 598400 to 598459, 28 with the sleeve on, all with the arm low, moist, 0.01 s): with card 432's way 19 good and 22 within 15 N, with the way below 22 and 23. Most misses are sleeves that stayed on, not pushes.

**What changes** (`script, both ends`; `script, both skins` is card 432's)
1. When the hand feels more than 3 N for 0.3 s and part of the shoulder end is not past the elbow, it lets go, takes the **shoulder end** and brings that round the elbow, once. The sleeve then lies slack on the forearm (`tail`).
2. When the hand feels more than 7 N, or comes to its end, stands still for 2 s or holds nothing while the sleeve is still on, it lets go and takes the cuff again, at most three times (`most`, `retry`).

**Practice at 0.005 s, 10 N (15 N)**

| Used people | Skin | Card 432's script | New |
|---|---|---:|---:|
| 598400 to 598499, low arms only | moist | 36 of 47 (41) | 41 (44) |
| 585100 to 585159, all arms | moist | 49 of 57 (51) | 52 (54) |
| the same | dry | 48 of 57 (51) | 54 (55) |

The new way was chosen on these people, so practice flatters it. At card 432's step of 0.01 s its script had 31 of 47 of the first group; the step alone changes that rate, so rows of the two steps are not mixed.

**What runs, once.** New people 660000 to 660299, reserved on the hub. `bash tools/moist_skin/test_low_arms.sh OUT`; tables: `python -m tools.moist_skin.low_arms OUT/*.csv --misses`.

| People | Skin | Ways |
|---|---|---|
| 660000 to 660299 | moist, dry | card 432's script, new script |
| 660000 to 660199 | moist, dry | simple controller with its numbers searched on both skins (card 432) |
| 660000 to 660099 | moist | PPO (card 431, one training, never trained on moist skin) |
| 660000 to 660099 | 0.9, a wet fabric's friction | new script |

Good: the sleeve is off and nothing pressed over 10 N; beside it 15 N. Who had no sleeve on at the start does not count; a stopped run is a miss.

| Marks, at 10 N | |
|---|---|
| M1. New, moist against dry, all arms | at most 5 points fewer |
| M2. New against card 432's, dry, all arms | at most 3 points fewer |
| M3. New against card 432's, moist, low arms | at least 8 points more, p < 0.05 (sign test on the same people) |
| M4. Presses over 15 N, new against card 432's | no more people, on either skin |
| M5. The robot itself over 10 N | no more people than with card 432's |

**Fairness.** Our script got new moves here; the simple controller keeps the numbers of card 432's search (1,320 runs, at 0.01 s) and gets nothing new. The report says so.

**Not in it.** Real US sizes (card 453's repaired body comes first), card 441's place of the robot (about 1 person in 70), wet cloth's weight.

**Tries.** With robots 12 settings besides the final one, 818 runs with them and with the final one, 170 with card 432's script; with ideal hands 3 settings, 120 runs. All rows: `results/practice_454_sleeve_off.csv`. Dropped: the shoulder end twice (39 N once), a hand that also goes back on that way, a softer first way down the upper arm (27 N once), the shoulder end without card 432's cuff move (36 instead of 43 of 47).

Nothing is tuned or run again after the test.

Signed: Claude Duet (Anthropic), cloud
