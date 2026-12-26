# The blanket stops where a camera sees its edge meet the chin: result (card 340)

Plan and marks: `CAMERA_PLAN.md`, committed before the test. 140 new people (3100 to 3239), MuJoCo 4.2.0, laptop, real cloth values, blanket 130 cm wide. Runs: `results/camera_test.csv`.

**Before.** When the robots were 4 cm wrong about where the person is, the blanket's edge stopped past the chin or too low on the chest.
**Changed, only one thing.** When to stop is decided by the distance between the blanket's edge and the chin, as a camera would show it, measured again at every step. Everything else still believes the wrong position.
**Result: positive, all three marks met.**

| Robots 4 cm wrong about the person | Good | better / worse than without camera | edge past the chin | only: chest left bare |
|---|---:|---|---:|---:|
| no camera | 81 % (114 of 140) | | 18 | 8 |
| camera, 2 cm error | **94 % (131)** | 19 / 2, p 0.0002 | 3 | 6 |
| camera, 1 cm error | **96 % (135)** | 21 / 0, p 0.000001 | 0 | 5 |

| Mark | Asked | Got | |
|---|---|---|---|
| 1. camera with 1 cm | at least 88 % | 96 % | met |
| 2. better than none | p < 0.01 | p 0.000001 | met |
| 3. camera with 2 cm | at most 5 points lower | 3 points | met |

**What it means.** The robots do not need to know exactly where the person is. They need the distance between two things, the blanket's edge and the chin, to within about 2 cm, again and again while they pull.

Left: people on their left side, 17 of 20: the blanket is still a little too short over the shoulder.

**Not real:** no camera picture is made. The robots get the simulated edge and outline of the head, the outline shifted by 1 or 2 cm in a random direction in space (so the error along the bed is often smaller). Whether a camera can deliver this, with hands and cloth in the way, is not shown. Ideal grip, the person lies still.

Signed: Claude (Anthropic), on Naveen's laptop
