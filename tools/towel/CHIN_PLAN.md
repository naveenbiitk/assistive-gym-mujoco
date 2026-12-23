# Towel over the chest: stop 6 instead of 7 cm below the chin. The plan before the test (card 388)

Simulation, MuJoCo 4.2.0, body with real legs, true cloth friction (elliptic cone, `impratio` 100), cloth on the mattress 1.0, laptop. Written and committed before the test.

**Problem before.** In the test of card 378 the chest was the weak spot: 73 % (51 of 70). In 17 of the 19 misses the chest was only 84 to just under 90 % covered; 90 % is needed. The robots stop the towel 7 cm below the chin.

**What changed.** One number: `chin=0.06`.

**Practice** (used people 4000 to 4069 and 8000 to 8069, `results/chin_practice_*.csv`), chest only:

| Stops below the chin | Good | Under 90 % covered | On the face at the end |
|---|---:|---:|---:|
| 7 cm (as now) | 77 % (108 of 140) | 29 | 1 |
| **6 cm** | **91 % (128)** | 7 | 3 |
| 5 cm | 91 % (128) | 0 | 10 |
| 3 cm (8000 to 8069 only) | 60 % (42 of 70) | 0 | 26 |

6 cm was taken and not 5 cm, because a towel on the face is worse than a chest covered a little too little.

**Test.** 70 new people (9000 to 9069), chest, middle and lower legs, both distances on the same people.

| Mark | Needed |
|---|---|
| 1. Chest, good at 6 cm | at least 84 % (59 of 70) |
| 2. Chest, better than at 7 cm, same people | sign test p < 0.05 |
| 3. Chest, towel on the face (on the way or at the end) at 6 cm | at most 3 of 70 |
| 4. All three parts at 6 cm | at least 88 % (185 of 210) |

There is one test. If a mark fails, that is the result.
