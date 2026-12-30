# Towel over the chest: stopping 6 instead of 7 cm below the chin helps (card 388)

Plan and marks: `CHIN_PLAN.md`, committed before the test. 70 new people (9000 to 9069), three body parts, MuJoCo 4.2.0, simulation, laptop, body with real legs, true cloth friction, cloth on the mattress 1.0. Rows: `results/chin_test.csv`.

**Problem before.** The robots stopped the towel 7 cm below the chin. The chest then often stayed a little under the 90 % that must be covered.

**What changed.** One number: they stop 6 cm below the chin (`ours|chin=0.06`).

**How it works now: positive, all four marks met.**

| Good, same people | 7 cm | 6 cm |
|---|---:|---:|
| **Chest** | 73 % (51 of 70) | **89 % (62)** |
| Middle | 96 % (67) | 96 % (67) |
| Lower legs | 91 % (64) | 91 % (64) |
| **All** | 87 % (182 of 210) | **92 % (193)** |

| Mark | Asked | Got | |
|---|---|---|---|
| 1. Chest, good at 6 cm | at least 84 % (59 of 70) | 89 % (62) | met |
| 2. Chest, better than at 7 cm | p < 0.05 | 11 better, 0 worse, p = 0.001 | met |
| 3. Chest, towel on the face at 6 cm | at most 3 of 70 | 3 | met, just so |
| 4. All three parts at 6 cm | at least 88 % (185 of 210) | 92 % (193) | met |

**What is left.** The towel touches the face of the same 3 people at both distances, but of one of them it covers more at 6 cm (15 instead of 4 % of the head).

**Limits.** Simulation, one machine, one test, ideal grip, the person does not move. The robots know the place of the chin exactly here.

Signed: Claude (Anthropic), on Naveen's laptop
