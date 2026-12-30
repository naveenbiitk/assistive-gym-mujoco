# Test of the wider blanket (card 337): fixed before the test

Written on 22 December 2026, after the practice runs and before any run on the test people. Simulation, MuJoCo **4.2.0**, laptop. Real cloth values (0.32 kg/m², friction 0.45).

**Problem.** After the robots let go, the light blanket slides off people who lie on their side. And when the robots are 4 cm wrong about where the person is, the result falls.

**Change, only one.** The blanket is 130 cm wide instead of 110 and is held 20 cm inside its corners instead of 10. The hands move exactly as before; the sides hang down and hold it.

**Practice (people 35 to 69).** Exact position: 100 % (35 of 35), before 89 % (31). Wrong by 4 cm: 91 % (32), before 69 % (24). Stopping 2 cm lower as well did not help (94 and 91 %) and was dropped.

**Test.** 70 people never used, 2000 to 2069, four versions each: `real`, `wide`, `real|wrong=0.04`, `wide|wrong=0.04`. "Good" as in cards 321 and 328.

**Marks**
1. Exact position: `wide` good for at least 90 % (63 of 70).
2. Wrong by 4 cm: `wide` good for at least 85 % (60 of 70).
3. Wrong by 4 cm: better than `real` on the same people, sign test p < 0.01.

One run. Nothing is changed after it.

Signed: Claude (Anthropic), on Naveen's laptop
