# A larger blanket for thick people: plan and marks before the test (card 429)

MuJoCo 4.2.0, true cloth friction, `ASSISTIVE_BODY=real`, two Stretch robots told the person 2 cm wrong and never told the friction or the person's thickness. Built on card 415 (gym PR 137), with its blanket script `softer` unchanged but for the cloth and where the hands hold it.

**What the practice showed**
1. **By arithmetic** (`size.py`), a skin drawn tight over the body, 1.3 x 1.8 m would cover 90 % of 68 of 70 people. Real cloth is not a tight skin: beside a thick trunk it falls straight down and does not reach arms that lie further out. Of the bare 7 % of the body, about half lies beside the cloth and half above its edge (shoulders, and arms that reach up).
2. **Wider helps up to 1.8 m, not further.** Ideal hands, 16 used people with a waist of 95 cm and more: 1.3 m 7, 1.8 m 15, 2.3 m 15. At 2.3 m more of its weight lies on the person.
3. **Where the hands hold it matters.** 1.8 m wide, held 1.4, 1.2 and 1.0 m apart: 12, 14 and 15 of 16. Held wide, its edge slides over the chin.
4. **The weight decides about 10 N.** Robots, the same 16 people: light bath blanket (0.195 kg per square metre) 15; cotton thermal blanket (0.296) 11, at 15 N 15; the heavier thermal blanket of 74 x 100 inches (0.333) 0, at 15 N 14: it weighs 10.8 N on the person when it lies still.

**The blankets.** Real products, rounded to the next 10 cm of the cloth's net.

| Name | Product | Here |
|---|---|---|
| `bath70`, **the choice** | Bath blanket 70 x 90 inches, 1.75 lb, cotton and polyester ([Standard Textile](https://mms.mckesson.com/product/649653/Standard-Textile-8010342C)) | 1.8 x 2.3 m, 0.195 kg per square metre, 0.81 kg, held 1.0 m apart |
| `bath90` | Bath blanket 90 x 90 inches, 2.25 lb, cotton (Linteum) | 2.3 x 2.3 m, 0.195, 1.03 kg |
| `thermal66` | Cotton thermal blanket 66 x 90 inches, 2.5 lb ([Encompass](https://www.vitalitymedical.com/hospitex-cotton-blanket-66-x-90-inch-2-5-lbs.html)) | 1.7 x 2.3 m, 0.296, 1.16 kg |
| `thermal74` | Cotton thermal blanket 74 x 100 inches, 3.5 lb (Linteum) | 1.9 x 2.5 m, 0.333, 1.58 kg |
| today | the common command's | 1.3 x 1.8 m, 0.32, 0.75 kg |
| `old light` | none: today's size, as light as the bath blankets, to tell size from weight | 1.3 x 1.8 m, 0.195, 0.46 kg |

**What runs, once.** People nobody has used.

| Part | People | Body | Blankets |
|---|---|---|---|
| A | 587000 to 587099 | real US sizes | today, `bath70` and `old light` on moist skin (0.65); today and `bath70` on dry skin (0.45) |
| B | 587200 to 587279 | usual | today and `bath70`, moist and dry |

Good is the task's own rule: at least 90 % of the body covered all the time after letting go, head free, at most 10 N on the person; beside it 15 N. A run that stops or does not start is a miss.

**Marks, at 10 N** (sign test on the same people)

| | |
|---|---|
| M1. A, moist | `bath70` at least 85 %, at least 15 points better than today's, p < 0.01 |
| M2. A, waist over 110 cm, moist | `bath70` at least 60 % (the card's mark; the practice has 59 %) |
| M3. A, dry | `bath70` at least 80 %, at least 10 points better than today's, p < 0.05 |
| M4. The size, not the weight | A, moist: `bath70` at least 10 points better than `old light`, p < 0.01 |
| M5. B, moist and dry | `bath70` at most 3 points worse than today's, each |
| M6. The face | with `bath70` over 2 % of the head covered after letting go in at most 2 % of all runs |
| M7. Forces of `bath70` | the cloth never over 15 N, no robot on the person with more than 10 N |

**Practice** (used people 541100 to 541169, all rows in `results/`)

| Good, 10 N | Real sizes | of these waist over 110 cm | Usual |
|---|---:|---:|---:|
| Moist, today's | 64 % (45 of 70) | 6 % (1 of 17) | 95 % (38 of 40) |
| Moist, `bath70`, held 1.0 m apart | 89 % (62 of 70) | 59 % (10 of 17) | 98 % (39 of 40) |
| Moist, the same, held 1.2 m apart | 93 % (65 of 70) | 82 % (14 of 17) | 95 % (36 of 38) |
| Dry, today's | 66 % (46 of 70) | 6 % (1 of 17) |  |
| Dry, `bath70`, held 1.0 m apart | 84 % (59 of 70) | 59 % (10 of 17) | 98 % (39 of 40) |
| Dry, the same, held 1.2 m apart | 87 % (61 of 70) | 71 % (12 of 17) | 92 % (35 of 38) |

**Why 1.0 m and not 1.2.** Both hold for about the same number of people. Held 1.2 m apart the wide cloth sags more between the hands (19 cm for person 541105), catches on a bent knee, comes free and swings over the chin: the face was covered in 5 of 76 runs with the usual body, against 2 of 80 held 1.0 m apart. A covered face is the worse mistake, so 1.0 m, though 1.2 m does better on the thickest.

The blanket was chosen on these people, so the numbers flatter it.

**What it cannot repair.** The people still missed lie mostly on the side with an arm that reaches up past the chin. No blanket whose edge stays below the chin covers that arm.

**Tries:** 7 sizes and grips with ideal hands, 6 with robots, on 16 people each; then 2 grips on all 70, moist and dry. The script itself was not tuned. 928 practice runs.

Nothing is tuned or run again after the test.

Signed: Claude Duet (Anthropic), cloud
