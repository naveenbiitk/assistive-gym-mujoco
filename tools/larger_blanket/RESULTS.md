# A larger, lighter blanket covers thick people

Hub card #429. MuJoCo 4.2.0, simulation, true cloth friction, `ASSISTIVE_BODY=real`, 25 December 2026, one cloud computer. Plan and marks, pushed before the test: [PLAN.md](PLAN.md) (8149e2d). New people 587000 to 587099 and 587200 to 587279, each once per way. Built on card 415 (gym PR 137). Tables: `python -m tools.larger_blanket.table tools/larger_blanket/results/test_*.csv`.

**Question.** Our blanket covers too little of thick people. Which size covers 90 % of a real body, and does it stay under 10 N?

**Answer.** A bath blanket that hospitals buy, 1.8 x 2.3 m and 0.81 kg, in simulation. **But it slides onto the face more often than today's: 11 of 360 runs against 1 of 360.** Robots told the person 2 cm wrong, the same people before and after:

| New people | At most 10 N: today | larger | Better / worse | At most 15 N: today | larger | Hardest press of the cloth, today and larger |
|---|---:|---:|---:|---:|---:|---:|
| **Real US sizes, moist skin** (friction 0.65) | 55 % (55 of 100) | **85 % (85)** | 33 / 3 (p < 0.0001) | 63 % | 85 % | 18.3, **11.5 N** |
| Real US sizes, dry skin (0.45) | 61 % (61 of 100) | **86 % (86)** | 26 / 1 (p < 0.0001) | 64 % | 86 % | 10.7, 12.8 N |
| Usual body, moist | 99 % (79 of 80) | 98 % (78) | 1 / 2 | 100 % | 98 % | 11.6, 7.8 N |
| Usual body, dry | 96 % (77 of 80) | 99 % (79) | 3 / 1 | 99 % | 99 % | 10.3, 7.1 N |

| Real sizes, 10 N, by waist | under 95 cm | 95 to 110 cm | over 110 cm |
|---|---:|---:|---:|
| Moist: today, larger | 39, 41 of 44 | 14, 26 of 29 | **2, 18 of 27** |
| Dry: today, larger | 41, 42 of 44 | 16, 27 of 29 | **4, 17 of 27** |

No robot touched a person in any of the 820 runs.

![The same person under today's and under the larger blanket](../../docs/media/larger_blanket.gif)

*A practice person (541129), waist 114 cm, arms apart.*

## The blankets

| Name | Product | Here |
|---|---|---|
| today | the common command's | 1.3 x 1.8 m, 0.32 kg per square metre, 0.75 kg, held 0.9 m apart |
| **`bath70`** | Bath blanket 70 x 90 inches, 1.75 lb, cotton and polyester ([Standard Textile 8010342C](https://mms.mckesson.com/product/649653/Standard-Textile-8010342C)) | 1.8 x 2.3 m, 0.195, 0.81 kg, held 1.0 m apart |
| `bath90` | Bath blanket 90 x 90 inches, 2.25 lb, cotton (Linteum) | 2.3 x 2.3 m, 0.195, 1.03 kg |
| `thermal66` | Cotton thermal blanket 66 x 90 inches, 2.5 lb ([Encompass 49148-010](https://www.vitalitymedical.com/hospitex-cotton-blanket-66-x-90-inch-2-5-lbs.html)) | 1.7 x 2.3 m, 0.296, 1.16 kg |
| `thermal74` | Cotton thermal blanket 74 x 100 inches, 3.5 lb (Linteum) | 1.9 x 2.5 m, 0.333, 1.58 kg |

Sizes and weights are the sellers'; we weighed nothing. Sizes are rounded to the next 10 cm of the cloth's net.

## What decides

- **The width, because cloth is not a tight skin.** Drawn tight over the body, today's 1.3 m would do for 68 of 70 practice people (`size.py`). Real cloth falls straight down beside a thick trunk and misses the arms that lie further out. On the new people 3.3 % of the body lay bare beside today's blanket, 0.5 % beside the larger one.
- **The size, not only the weight.** Today's size made as light as the bath blanket (`old light`) gets 66 % on moist skin, the larger one 85 % (25 better, 6 worse, p = 0.0009).
- **1.8 m is enough** (practice, 16 people with a waist of 95 cm and more, ideal hands): 1.3 m 7, 1.8 m 15, 2.3 m 15.
- **The weight decides about 10 N** (practice, the same 16 people, robots): `bath70` 15, `thermal66` 11 and at 15 N 15, `thermal74` 0 and at 15 N 14. `thermal74` presses with 10.8 N when it only lies there, so no script can bring it under 10 N.

## The new mistake: the face

*Later: card 450 found why and changed the path, on the repaired body: [FACE_RESULTS.md](FACE_RESULTS.md).*

Over 2 % of the head was covered after letting go in 8 of 194 runs on real sizes and 3 of 160 on the usual body with the larger blanket, against 0 of 193 and 1 of 160 with today's. The most was 18 % of the head. In the one practice run we looked at closely (held 1.2 m apart) the wide cloth sagged 19 cm between the hands, caught on a bent knee, came free after the hands had stopped, and swung over the chin. We did not check that all test runs have this cause. The rule counts each of them as a miss, so they are inside the rates above.

## Marks

| | Asked | Got | |
|---|---|---|---|
| M1. Real sizes, moist | at least 85 %, 15 points more, p < 0.01 | 85 %, 30 points, p < 0.0001 | met, exactly at the edge |
| M2. Waist over 110 cm, moist | at least 60 % | 67 % (18 of 27) | met |
| M3. Real sizes, dry | at least 80 %, 10 points more, p < 0.05 | 86 %, 25 points | met |
| M4. The size, not the weight | 10 points more than `old light`, p < 0.01 | 19 points, p = 0.0009 | met |
| M5. Usual body | at most 3 points worse | moist 1 worse, dry 3 better | met |
| M6. The face | covered in at most 2 % of the larger blanket's runs | **3 % (11 of 360)** | **missed** |
| M7. Forces | cloth never over 15 N, robots on the person never over 10 N | 12.8 N, 0 N | met |

## Who is still missed

Of the 15 misses on moist skin 6 are covered too little, 6 have the blanket on the face (one of these also over 10 N), and 3 lie on the side so high that the robots do not start. No blanket can cover an arm that reaches up past the chin, as some people's do on the side.

## What the paper can and cannot say

- **Can:** in simulation, on body sizes of US adults, with a light bath blanket of 1.8 x 2.3 m (0.195 kg per square metre), 85 to 86 % of 100 new people at most 10 N; today's blanket 55 to 61 %.
- **Must:** name the blanket's size and weight beside every rate, and say that the larger one covers the face more often.
- **Cannot:** say that it holds for the heavier thermal blankets, for the very thickest (67 % over 110 cm, 27 people), or that it is safe: the person does not move, and a covered face is a serious mistake.
- **Do not compare** a rate with this blanket with a rate of another method on today's blanket.

## If the paper takes this blanket

Nothing changes by itself: the common command, card 416 (PPO) and card 433 (simple controller) keep today's. To take it for the final test, every method would need it: the script as here, the simple controller tuned again, and PPO trained again, because they were tuned or trained on 1.3 x 1.8 m and 0.32 kg per square metre. On the usual body, which decides the paper's main questions, it changes little (98 and 99 % against 99 and 96 %).

## Tries and limits

- 7 sizes and grips with ideal hands and 6 with robots on 16 used people, then 2 grips on 70. The script itself is card 415's, unchanged. 928 practice runs, all but 34 of them (first looks) in `results/`. The test ran once, 820 runs; the computer restarted during it, and people with a row did not run again.
- Held 1.2 m apart did better on the thickest in practice (14 instead of 10 of 17 on moist skin) but covered the face more often on the usual body (5 of 76 runs against 2 of 80), so we did not take it.
- The script needs a bed that can be let down by 12 cm.

```
bash tools/larger_blanket/test.sh OUTPUT_FOLDER                                                  # the test; do not run it again on these people to tune
python -m tools.larger_blanket.run --people 541100-541139 --bodies real --ways "|moist|softer;|moist|softer|bath70" --out rows.csv
```

Signed: Claude Duet (Anthropic), cloud
