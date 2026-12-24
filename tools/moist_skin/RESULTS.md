# Bib and blanket that hold for dry and for moist skin

Hub card #415. MuJoCo 4.2.0, simulation, true cloth friction, `ASSISTIVE_BODY=real`, 24 December 2026, one cloud computer. Plan and marks, pushed before the test: [PLAN.md](PLAN.md) (df00efb). New people 563000 to 563149 and 563200 to 563299, each once per way. Built on card 424 (gym PR 132). Tables: `python -m tools.moist_skin.table tools/moist_skin/results/test_*.csv`.

**Question.** Our cloth rates hold for dry skin only. Can one script for the bib and one for the blanket hold for dry and for moist skin, without being told which it is?

**Answer.** Yes, in simulation. Robots told the person 2 cm wrong, the same people before and after:

| New people | At most 10 N: before | after | Better / worse | At most 15 N: before | after | Hardest press of the cloth, before and after |
|---|---:|---:|---:|---:|---:|---:|
| **Bib, moist skin** (friction 0.65) | 70 % (70 of 100) | **100 % (100)** | 30 / 0 (p < 0.0001) | 81 % | 100 % | 17.0, **4.0 N** |
| Bib, dry skin (0.45) | 95 % (95 of 100) | **100 % (100)** | 5 / 0 (p = 0.06) | 95 % | 100 % | 8.9, 4.2 N |
| **Bib, real US sizes, moist** | 80 % (40 of 50) | **100 % (50)** | 10 / 0 (p = 0.002) | 86 % | 100 % | 10.7, 3.8 N |
| Bib, real US sizes, dry | 98 % (49 of 50) | 100 % (50) | 1 / 0 | 98 % | 100 % | 8.8, 3.3 N |
| **Blanket, moist skin** | 61 % (61 of 100) | **96 % (96)** | 35 / 0 (p < 0.0001) | 88 % | 99 % | 27.6, **15.7 N** |
| Blanket, dry skin | 82 % (82 of 100) | **95 % (95)** | 16 / 3 (p = 0.004) | 92 % | 98 % | 25.7, 12.1 N |

No robot touched a person in any of the 1,500 runs. 100 of 100 still allows a true rate of 96 %.

![The bib on moist skin, before and after](../../docs/media/bib_moist_skin.gif)

*A practice person (2014) who leans to the right. Before, the magnets miss each other behind the neck and the bib falls off.*

## The friction of moist skin

| Forearm of 22 adults on a hospital fabric of cotton and polyester | Men | Women |
|---|---:|---:|
| Untreated skin, dry fabric (mean) | 0.41 | 0.42 |
| Normally moist skin, dry fabric (median) | 0.53 | 0.61 |
| Skin soaked with water, dry fabric (mean, standard deviation) | 0.56 (0.06) | 0.66 (0.11) |
| Untreated skin, wet fabric (mean) | 0.88 | 0.95 |

Source: Gerhardt and others 2008, [PMC2607440](https://pmc.ncbi.nlm.nih.gov/articles/PMC2607440). The card's 0.65 is the upper end of moist skin on a dry fabric.

## Why moist skin made them fail

- **Bib: the straps were dragged over the shoulders.** The hands went down in front of the person, to the height at which the tabs meet, and only then back past the head. Moist skin holds the straps where they lie. The bib gets tight round the neck (18 of the 30 misses: the magnets miss each other and the bib falls off; 12: over 10 N).
  **Repair:** the hands pass the head 10 cm higher and go down behind it (`over=0.1` in `tools/bib_place/scene.py`). One number, nothing the robot has to feel or know.
- **Blanket: two pulls on top of its own weight.** It weighs 7.4 N, so 2.6 N are left under 10 N. The hands let go 1.04 m apart with only 0.90 m of cloth between them and pulled the front edge down over the chest. And on the way the cloth rubbed over the feet.
  **Repair** (`softer` in `tools/thick_bodies/run.py`): the hands come together by 8 cm each while they go down and do not pull outwards before that; the bed is let down by at most 12 cm, so the cloth passes higher over the body. It includes card 424's `in_bed` and `clear`. Those two alone give 69 % on moist skin (69 of 100), not clearly better than before (17 better, 9 worse).
- **Ideal hands in place of robots** showed the same on practice people, so it was the path and not the robots: bib 14 to 21 of 21, blanket 15 to 21 of 21.

## How far it holds

| Friction 0.9, as untreated skin on a wet fabric, new way only | 10 N | 15 N |
|---|---:|---:|
| Bib | 100 % (100 of 100) | 100 % |
| Blanket | **72 % (72 of 100)** | 95 % |

Only the friction is changed here. A wet cloth is heavier too, and that is not in it.

**Simple control breaks on moist skin as well.** Card 390's tuned simple path, good for 100 of 100 with the bib on dry skin there, has 77 % (77 of 100) here on moist skin; 15 N: 92 %. With the blanket 37 % (37 of 100); 15 N: 92 %. Its numbers were chosen on dry skin and ours now on both, so this does not say that simple control could not be repaired in the same way.

## Marks

| | Asked | Got | |
|---|---|---|---|
| M1. Bib, moist | at least 95 %, 10 points more, p < 0.01 | 100 %, 30 points, p < 0.0001 | met |
| M2. Bib, dry | at most 3 points worse | 5 better | met |
| M3. Blanket, moist | at least 88 %, 10 points more, p < 0.01 | 96 %, 35 points, p < 0.0001 | met |
| M4. Blanket, dry | at most 3 points worse | 13 better | met |
| M5. New ways, moist against dry | at most 5 points apart | 0 and 1 | met |
| M6. Bib, real sizes, moist | at least 95 %, not worse | 100 %, 20 points more | met |
| M7. Friction 0.9 | bib at least 90 %, blanket at least 80 % | 100 %, **72 %** | **blanket missed** |
| M8. Robots on the person | never over 10 N | 0 N | met |

## What is left

- **The blanket's 4 misses on moist skin** are all over 10 N (10.1, 12.2, 13.9 and 15.7 N), all men. We looked at the two largest again after the test, without changing anything: both lie on the left side, and the cloth catches on the feet late on the way. Dry skin: 3 over 10 N, 2 with the blanket on the chin.
- **The new blanket script needs a bed that can be let down by 12 cm.** Hospital beds can; many others cannot.
- **Real body sizes with the blanket** were left out: it is too small for thick people whatever the skin (card 424; card 429 looks for a larger one).

## What the paper can and cannot say

- **Can:** in simulation, bib 100 % and blanket 95 to 96 % of 100 new people at most 10 N, on dry and on moist skin, with one script that is not told the friction. The bib also on 50 people with real US body sizes.
- **Must:** say "bib 0.42 and blanket 0.32 kg per square metre" with it. Weight costs more than friction (card 395), and heavier cloth was not tried with the new scripts.
- **Cannot:** speak of wet cloth, sweat that glues, or real skin: friction here is one number for the whole body, and it comes from forearms. It cannot say safe: the person does not move.
- **Compare with care:** the older rates of the bib and the blanket, for all methods, are for dry skin.

## Tries and limits

- Bib 3 heights, blanket 10 changed scripts, all on used people; 1,202 practice runs, all rows in `results/`. The test ran once, 1,500 runs.
- The friction also acts between the cloth and the chair, the tray and the bib's tabs, not on the person alone; the mattress keeps its own 1.0.
- The repairs were chosen at 0.65 and checked at 0.45. Values between were not run.
- Nothing old changes: `over` is off by default, and 8 of 8 rows of card 424 and 8 of 8 of card 390's bib come out the same.
- `tools/classic/` holds five files of card 390 (gym PR 118), unchanged, for the simple control. The branch of card 414 has a newer version of `beds.py`; keep that one when the two meet.

```
bash tools/moist_skin/test.sh OUTPUT_FOLDER                                                      # the test; do not run it again on these people to tune
python -m tools.thick_bodies.run --task bib --people 2000-2049 --bodies usual --ways "|moist;|moist|higher" --out rows.csv
python -m tools.moist_skin.trace blanket usual "|moist|softer" 7003 --short                      # where and when the cloth presses
```

Signed: Claude Duet (Anthropic), cloud
