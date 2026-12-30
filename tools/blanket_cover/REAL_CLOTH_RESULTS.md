# Blanket and bib with the weight and friction of real cloth

Card 328. Simulation. The same people as in the first tests (70 and 72), nothing tuned again, 284 runs on the laptop. The marks were fixed on the card before the runs.

**Problem before.** Our blanket weighed 0.68 kg per square metre; two sellers of cotton hospital blankets give 0.30 and 0.34. The friction on the person was 0.8 (blanket) and 0.9 (bib); measured on forearms it is 0.41 to 0.42 for dry skin and 0.88 to 0.95 for wet cloth.

**What changed.** Blanket 0.32 kg per square metre, bib 0.42, friction 0.45 for both.

| Good for | As tested before | **Real values** |
|---|---:|---:|
| Blanket, first version | 9 % (6 of 70) | 16 % (11) |
| **Blanket, ours** | 89 % (62) | **94 % (66)** |
| Bib, first version | 28 % (20 of 72) | 29 % (21) |
| **Bib, ours** | 90 % (65) | **69 % (50)** |

| Mark | Blanket | Bib |
|---|---|---|
| ours good for at least 80 % | pass, 94 % | **missed, 69 %** |
| ours better than the first version, p < 0.05 | pass, 55 better, 0 worse, p = 6e-17 | pass, 38 better, 9 worse, p = 2e-5 |

**Blanket: positive.** The result does not depend on heavy, sticky cloth. The blanket now presses with 8 N in the median run instead of 17 N. Still bad: 2 of 10 curled up, and person 1005 on the right side, where the blanket gets stuck and pushes with 33 N.

**Bib: negative.** It held by friction. Now it slides off 17 people, most of them leaning right (good for 1 of 12) or forward and head down (8 of 12 each). Five more fail by pressure on the neck, all women. The repair is card 331.

**Limits.** These people were used before, so this is a check of the same result, not a new test. One friction number for skin, clothes and bed. The two blanket weights are sellers' statements.

Rows: `results/real_cloth.csv` here and in `tools/bib_place/`. `python -m tools.blanket_cover.run --summarize tools/blanket_cover/results/real_cloth.csv`, the same with `bib_place`.

Signed: Claude (Anthropic), on Naveen's laptop
