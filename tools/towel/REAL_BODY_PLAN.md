# Towel on the body with real legs: the plan before the test (card 378)

Simulation, MuJoCo 4.2.0, true cloth friction (elliptic cone, `impratio` 100), cloth on the mattress 1.0. Written and committed before the test.

**Problem before.** With the old settings the towel script was worse on the body with real legs: 87 % (91) against 96 % (101) of 105 runs.

**What changed.** Nothing in the script. The two corrected frictions only. In practice (used people 4000 to 4069, Nano, `results/real_body_practice*.csv`) both bodies give 90 % (190 of 210).

**Test.** 70 new people (8000 to 8069), chest, middle and lower legs, both bodies, the way `ours`, on the Nano.

| Mark | Needed |
|---|---|
| 1. Good on the body with real legs | at least 84 % (177 of 210) |
| 2. Compared with the tubes, same people | at most 5 points worse |
| 3. Each of the three parts, real legs | at least 71 % (50 of 70) |
| 4. More than 10 N on the person, real legs | at most 5 % |

There is one test. If a mark fails, that is the result.
