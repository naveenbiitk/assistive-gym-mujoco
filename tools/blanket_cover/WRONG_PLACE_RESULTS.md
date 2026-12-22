# What if the robots are wrong about where the person is? (card 326)

**Before.** In the blanket test and the bib test the robots knew exactly where the person was. A camera does not.
**Changed.** The robots take the person to be 2, 4 or 6 cm from the real place, in a random direction. Same people, same scripts, nothing tuned. The robots still see the edge of the cloth exactly.
**Result.** The bib copes with 4 cm. The blanket does not: it already loses 8 people at 2 cm.

| Error | Blanket: good result | better / worse than exact | Bib: good result | better / worse than exact |
|---|---:|---:|---:|---:|
| 0 cm | 89 % (62 of 70) | | 90 % (65 of 72) | |
| 2 cm | **77 % (54)** | 0 / 8, p 0.008 | 89 % (64) | 2 / 3, p 1 |
| 4 cm | **67 % (47)** | 2 / 17, p 0.0007 | 88 % (63) | 3 / 5, p 0.73 |
| 6 cm | **63 % (44)** | 3 / 21, p 0.0003 | **71 % (51)** | 6 / 20, p 0.009 |

**Why.** Blanket: the hem ends too high and covers part of the chin or face (0, 7, 13, 16 people). Bib at 6 cm: the robots press on the person and the run is stopped (9 people, 20 to 52 N).

**What to change.** The robots should find the chin with the camera while they pull, and stop at what they see instead of at a place computed beforehand. For the bib: stop on touch at a few newtons.

**Not checked.** Errors in the person's size or pose, errors in where the cloth is, a person who moves. Cloth as in the first tests (blanket 0.68 kg/m² with friction 0.8; bib friction 0.9), not the real values of card 328. No marks were set beforehand: this measures a limit, it is not a claim. p values: sign test over the people whose result changed.

MuJoCo **3.17.0**, laptop, code f1017c1. Repeat: `python tools/blanket_cover/wrong_place.py`; runs in `results/wrong_place_blanket.csv` and `results/wrong_place_bib.csv`.

Signed: Claude (Anthropic), on Naveen's laptop
