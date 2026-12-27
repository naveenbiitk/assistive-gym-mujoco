# Card 513: which contact lets cloth go into a person as far as it goes into a real one?

Written on 27 December, before the full plain tests and before any run with people that counts. Seen before it: the sleeve's cloth in the plain tests (flat, edge, held, strap) while the tool was written, and two used people (446000, 446001) to see that it runs.

## What the contact should give (measured.py, results/measured.csv)

| Place | Cloth's edge, 100 N per m (10 N along 10 cm) | Flat cloth, per 1 kPa |
|---|---|---|
| soft arm | 2 to 13 mm, middle 6 | 0.05 to 0.8 mm, middle 0.3 |
| bone near the skin | 1 to 8 mm, middle 3 | 0.01 to 0.2 mm, middle 0.06 |
| thigh and calf | 5 to 20 mm, middle 10 | 0.2 to 2.4 mm, middle 0.8 |

The stiffness in `skin.py` is taken from the middle values and is not tuned on any task. "soft end" and "hard end" are the two ends for a soft arm (0.8 mm and 13 mm; 0.05 mm and 2 mm).

## Plain tests (plain.py): four cloths (0.15 to 0.45 kg/m2, squares of 2.5 to 10 cm), each on its mesh and on squares half as wide

1. **Depth:** flat (0.5 and 5 kPa), free edge and held edge (100 N per m): within 10 % of the middle value on both meshes, for arm, bone and leg.
2. **Steady:** at rest under load the force on the body changes by less than 1 %.
3. **Tight cloth over a round arm:** the pull is within 15 % of a rope's and the force trembles by less than 5 %, at the task's step, half or a quarter of it. Told for each step; no step is hidden.
4. **Cost:** seconds of the sleeve-on runs below against the same runs with today's contacts, at each one's step.

Tried on the sleeve's strap already, none taken over: damping of the points (0.005, 0.02, 0.05 N s/m), contact times 0.005, 0.01 and 0.04 s, two other integrators.

## Small look at used people (no test, no marks)

Sleeve on, 446000 to 446029, our script and the simple controller of the final plan, half the plan's step, contacts: arm, bone, soft end. Card #512 has the same people with today's, firm (0.999) and 0.99; its rows are laid
beside mine if two of today's runs repeat them to the digit. Then sleeve off with "arm", the same people. Read: rates at 10 and 15 N, the hardest press, how deep the cloth goes, and whether the hard presses at the elbow stay. Pairs of
the same people, two-sided sign test; 30 people can only show large differences.

Nothing is tuned again. Nobody of 500000 to 500299 or 620000 to 620299.
