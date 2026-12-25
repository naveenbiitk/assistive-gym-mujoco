# Bib and blanket that hold for dry and for moist skin: plan and marks before the test (card 415)

MuJoCo 4.2.0, true cloth friction, `ASSISTIVE_BODY=real`, robots told the person 2 cm wrong and never told the friction. Built on card 424 (gym PR 132). The cloth is the common command's: bib 0.42 and blanket 0.32 kg per square metre.

**The friction.** Dry skin 0.45, moist skin 0.65, as the card asks. Measured on the forearms of 22 adults against a dry hospital fabric of cotton and polyester (Gerhardt and others 2008, [PMC2607440](https://pmc.ncbi.nlm.nih.gov/articles/PMC2607440)): untreated skin 0.41 to 0.42, normally moist skin 0.53 (men) and 0.61 (women), skin soaked with water 0.56 (men) and 0.66 (women, standard deviation 0.11). So 0.65 is the upper end of moist skin, not its middle. A wet fabric has 0.88 to 0.95. The new ways also run once at 0.9, to see how far they hold; a wet cloth would also be heavier, and that is not in it.

**What the practice showed**
1. **Bib.** The hands went down in front of the person and dragged the straps over the shoulders. Moist skin holds the straps there: the bib gets tight, and the magnets behind the neck miss each other, mostly when the person leans to one side. Now the hands pass the head 10 cm higher and go down behind it (`over=0.1`).
2. **Blanket.** It weighs 7.4 N by itself, so little is left under 10 N. The hands let go 1.04 m apart, with 0.90 m of cloth between them, and pulled its front edge down over the chest; on the way the cloth rubbed over the feet. Now the hands come together by 8 cm each while they go down and do not pull outwards before (`spread=-0.08`, `taut=0`), and the bed is let down by at most 12 cm so that the cloth passes higher over the body (`bed_down=0.12`, `above_body=0.25`). The person lies in the bed and the robots keep clear, as in card 424.

**The ways** (`words()` in `tools/thick_bodies/run.py`)

| Name | What |
|---|---|
| `dry`, `moist` | the common command's script, friction 0.45 or 0.65 |
| `higher` | the bib's repair |
| `lies` | the blanket's script with card 424's bed and distance only |
| `softer` | the blanket's repair, `lies` included |
| `simple` | card 390's tuned simple control. Its numbers were chosen on dry skin and are not tuned again |

**What runs, once.** People nobody has used. (543000 to 543099, named in the card, were used by card 413.)

| Part | People | Bodies | Ways |
|---|---|---|---|
| A. Bib | 563000 to 563099 | usual | old and `higher`, dry and moist; `higher` at friction 0.9; `simple`, moist |
| B. Blanket | 563200 to 563299 | usual | old and `softer`, dry and moist; `softer` at friction 0.9; `lies` and `simple`, moist |
| C. Bib | 563100 to 563149 | real US sizes | old and `higher`, dry and moist |

Good is each task's own rule with at most 10 N on the person; beside it 15 N. A stopped run is a miss.

**Marks, at 10 N** (sign test on the same people)

| | |
|---|---|
| M1. A, moist | `higher` at least 95 %, at least 10 points better than the old script, p < 0.01 |
| M2. A, dry | `higher` at most 3 points worse |
| M3. B, moist | `softer` at least 88 %, at least 10 points better than the old script, p < 0.01 |
| M4. B, dry | `softer` at most 3 points worse |
| M5. New ways, moist against dry | at most 5 points apart in each task |
| M6. C, moist | `higher` at least 95 % and not worse than the old script |
| M7. Friction 0.9 | `higher` at least 90 %, `softer` at least 80 % |
| M8. Robots | the new ways never press the person with more than 10 N |

**Practice** (used people, all rows in `results/`)

| Good, 10 N | Bib, usual | Bib, real sizes | Blanket, usual |
|---|---:|---:|---:|
| Moist, old script | 70 % (35 of 50) | 90 % (45 of 50) | 63 % (27 of 43) |
| Moist, `lies` | | | 76 % (34 of 45) |
| Moist, new | 100 % (50 of 50) | 100 % (50 of 50) | 96 % (48 of 50) |
| Moist, `simple` | 68 % (34 of 50) | | 36 % (9 of 25) |
| Dry, old script | 92 % (46 of 50) | 100 % (50 of 50) | 84 % (42 of 50) |
| Dry, new | 100 % (50 of 50) | 100 % (50 of 50) | 100 % (50 of 50) |
| Friction 0.9, new | 100 % (25 of 25) | | 92 % (23 of 25) |
| Moist, ideal hands: old path (blanket: `lies`), then new path | 14 and 21 of 21 | | 15 and 21 of 21 |

The new ways were chosen on these people, so the numbers flatter them.

**Tries:** bib 3 heights (5, 10 and 15 cm; all better than the old one). Blanket 9 changed scripts on 18 to 25 people each (hands lower, not pulling outwards, together by 8 or 12 cm, bed lower by 12 or 20 cm, edge 1 cm lower, and combinations) and one more, a bed 25 cm lower, on 4 people. 1202 practice runs and about 25 single runs to look at the forces.

The blanket on real body sizes is left out: there it is too small, whatever the skin (card 424: 44 of 70; card 429 looks for a larger one).

Nothing is tuned or run again after the test.

Signed: Claude Duet (Anthropic), cloud
