# Sleeve off without single hard presses: plan and marks before the test (card 472)

MuJoCo 4.2.0, true cloth friction, usual body, a physics step of 0.005 s, every robot told the person 2 cm wrong and never told the skin. Moist skin is friction 0.65, dry 0.39; the sleeve went on over dry skin. Practice was on used people only.

**Question.** Card 463's way (`script, lifts`) has the better rate at 10 N and the worse worst case: in 380 runs a robot pressed one person with 84 N and the cloth pressed five over 15 N, where the simple controller stayed under 16 N. Can the single hard presses go without losing the rate?

**What pressed, seen on used people** (card 463's rows come out identical on this machine, six of six)
1. **A joint at its limit** (690155, Baxter, 84 N by the finger). The slow-down rule of card 428 looks for the movement that takes the finger away from the arm, but it does not know how far a joint can still go. It counted on the first joint, which stood at its limit; that joint stood still, and what the others did beside it brought the finger into the arm.
2. **A first move that feels nothing** (690078 21 N, 690096 16 N, 598476 19 N, 660136 18 N, by the cloth). The hand brings the shoulder end down the upper arm at one speed, whatever it feels.
3. **A tremor that was not seen** (690029 14 N, 660045 and 660240 17 N, by the cloth). The hand waits for the right moment when the arm swings more than 1 cm along one axis. These arms swing 1.4 cm, less than 1 cm along each; the hand closed, and the next swing pulled at it.
4. **A pull that starts at full speed** (690091 14 N, 690147 11 N within 0.2 s).

**What changed** (`script, softly` = `script, lifts` and four numbers)
| | |
|---|---|
| `limits=True` | the slow-down rule knows the joints' limits; where the joints that are left cannot take every link away as fast as asked, no link comes closer |
| `ends=(4.0,0.5,1)` | the first move goes slower from 2 N on and lets go when it has felt 4 N |
| `sees=0.005`, `moment='both'` | an arm trembles when elbow or wrist swings more than 5 mm in space; the hand waits for the right moment before the first move too |
| `soft=10` | a pull comes to its speed in 1 s |

**Practice at 0.005 s, used people, old and new on the same people**

| | Skin | Card 463's way | New |
|---|---|---:|---:|
| Good at 10 N, 690000 to 690199 | moist | 164 of 190 | 169 |
| Good at 10 N, 690000 on, those who had run when it was stopped | dry | 102 of 104 | 104 |
| Runs over 15 N, the same people | moist, dry | 5, 0 | 1, 0 |
| Largest by the robot itself, by the cloth | both | 84.1, 20.6 N | 0, 21.9 N |

The repairs were chosen on some of these people, so practice flatters them. What is left over 10 N on moist skin comes from the slow pull of card 463, mostly 10 to 13 N. One of them is a hard press: 690188 (Panda), where the hand swings to and fro and the cloth presses up to 22 N; card 463's way presses the same person with 19 N.

**What runs, once.** New people 691000 to 691399, reserved on the hub. `bash tools/moist_skin/test_softly.sh OUT`; tables: `python -m tools.moist_skin.softly OUT/*.csv --misses`. Each person on moist and on dry skin with the new way and card 463's way; the first 200 also with the simple controller searched again in card 463 (`gives way, both skins`).

**Why 400 people.** Card 463 had 6 of 380 runs over 15 N. In 760 runs that makes about 12; if the new way has a quarter of them, the sign test shows it. If the robot itself presses nobody in 760 runs, it does so in less than 0.4 % of runs (95 %).

Good: the sleeve is off and nothing pressed over 10 N, all presses added up; beside it 15 N. Who had no sleeve on at the start does not count; a stopped run is a miss.

| Marks | |
|---|---|
| M1. People pressed over 10 N by the robot itself, both skins | nobody |
| M2. Runs over 15 N, both skins together: new against card 463's way | at most half as many |
| M3. Good at 10 N, each skin: new against card 463's way | at most 2 points fewer |
| M4. Runs over 15 N, first 200 people, both skins: new against the simple controller | no more |

The hard presses are gone if M1 and M2 are met; without a price if M3 is met too.

**Not in it.** Real US sizes, wet cloth, learned methods, a finer physics step.

**Tries.** 392 runs with robots, 13 settings, on top of the 27 of card 463. Each repair ran alone on the people it was made for, then all together. Dropped: two first versions of `limits` (without a way out when not every link can go away at once the robot pressed 78 N; with the wrong reach of a servo near its limit 41 N); the arm's joints turned back to their start before the slow pull (the hand comes no nearer); the first move ending at 5 N twice instead of 4 N once (598476 16 N); the slow pull's grown force taken back when the sleeve comes (nothing changes); the slow pull half as fast after each overshoot (690188 19 instead of 22 N, four others unchanged). Rows: `results/practice_472_sleeve_off.csv`. The simple controller gets no new tries: it presses with the cloth only and has no first move, so only the soft start could matter to it, and its hand gives way already.

Nothing is tuned or run again after the test.

Signed: Claude Duet (Anthropic), cloud
