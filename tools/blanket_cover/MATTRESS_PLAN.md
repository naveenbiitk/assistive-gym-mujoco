# Test: blanket and towel with true friction, on a mattress that grips cloth like cloth (card 384), fixed before the test

Written on 23 December 2026, after the practice runs and before any run on the test people. Simulation, MuJoCo **4.2.0**, laptop. True friction (elliptic cone, `impratio` 100: cloth has the friction it is given).

**Problem.** With true friction the unchanged scripts lay the blanket on 70 % (49 of 70) and the towel on 72 % (76 of 105) instead of 97 and 96 %. The robots tip over.

**Cause, found on used people.** In all 21 lost blanket runs the robot that drives backwards tips forward at a pull of 9 to 10 N. At that moment the mattress alone holds the blanket with 7 to 13 N, the legs with 4 to 7 N, the trunk with 1 to 2 N, the tray with next to nothing. In 14 lost towel runs the towel's rear edge hooks on the mattress behind the feet (3 to 20 N) and the towel is pulled tight over the legs (3 to 14 N); 9 of them tip a robot. The mattress has a friction of **2.5** for everything. This is the original simulator's number that keeps the person from sliding. Woven cloth on woven cloth has 0.55 to 0.97 (Rathina Moorthy and Kandhavadivu, *Surface Friction Characteristics of Woven Fabrics with Nonconventional Fibers and their Blends*, JTATM 9(3), 2015; no pure cotton among them). MuJoCo's usual friction gave way and hid this.

**Change, only one, in the simulation and not in the robots.** The blanket and the towel feel the mattress with a friction of **1.0** (option `mattress=1.0`), a little more than every value of that source. The person lies on the bed with 2.5 as before. Both scripts stay as they are.

**A second version, a thing a real robot can do** (option `give=7`): the mattress stays at 2.5, but a robot that feels more than 7 N on its hand waits until the pull is smaller.

**Practice** (used people; blanket 3100 to 3169, towel 4000 to 4034 with three body parts)

| | Blanket | Towel | Largest pull |
|---|---:|---:|---:|
| as it was (2.5) | 70 % (49 of 70) | 72 % (76 of 105) | 17 and 26 N |
| `mattress=0.6` | 100 % (70) | 92 % (97) | 6 and 8 N |
| **`mattress=1.0`** | 100 % (70) | 92 % (97) | 8 and 11 N |
| `mattress=1.5` | 94 % (66), 4 stuck | 92 % (97) | 14 and 11 N |
| `give=8` | 79 % (55) | not run | 16 N |
| `give=7` | 79 % (55) | 92 % (97) | 17 and 11 N |
| `give=6` | 76 % (53), nobody tips, 17 left partly bare | not run | 11 N |

**Is the tipping real?** Yes, but our robot tips a little too early. It tips forward at 11.5 N at 1.1 m height, with old and true friction alike (10.7 to 11.6 N). Its balance point lies 3.6 cm behind the drive axle, on the published Stretch 8 cm (Kemp et al., arXiv 2109.10892: 23 kg, 18.04 Nm, so 16.4 N at this height). With the published weight and balance 9 of the 70 old blanket runs still end with a robot stuck on the bed (80 % good, 56).

**Test.** People never used, 7000 to 7069. Blanket: 70 runs per version (`wide|wrong=0.04|sees=0.01`). Towel: 210 runs per version (`ours`, three body parts). Versions: as it was, `mattress=1.0`, `give=7`.

**Marks for `mattress=1.0`** (the first two of each are those of cards 340 and 338)

Blanket
1. Good for at least 88 % (62 of 70).
2. Better than as it was on the same people, sign test p < 0.01.
3. At most one run stops because a robot has fallen on the bed ("stuck"), and the largest pull on a hand stays under 11.5 N, the pull that tips our robot, in at least 95 % of the runs (67 of 70).

Towel
4. Good in at least 90 % of the runs (189 of 210), and no body part under 80 % (56 of 70). The chest had 77 % (27 of 35) in practice, so this can fail.
5. Better than as it was, counted per person, sign test p < 0.01.
6. At most 5 % of the runs over 10 N, and at most two runs stopped as "stuck".

`give=7` has no marks; it is reported.

One run. Nothing is changed after it.

Signed: subagent of Claude (Anthropic), on Naveen's laptop
