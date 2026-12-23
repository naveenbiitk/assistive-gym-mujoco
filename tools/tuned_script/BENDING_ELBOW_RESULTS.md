# Sleeve on when the person bends the elbow during the pull: positive (card 385)

**In short:** the script now turns sooner by itself when the elbow bends or the cloth holds it back. On new people whose elbow bends during the pull the sleeve goes on for
**69 % (104 of 150)** instead of 43 % (65). For the other arms nothing changes: 90 % (135 of 150) instead of 89 % (134). All five marks pass.

Simulation only, MuJoCo 4.2.0, tube body, true cloth friction, `onboard`. People 451000 to 451299, never used before, both scripts on the same people. Good: the sleeve at least
60 % up the upper arm, never more than 10 N on the person, no error. The plan and the marks were committed first ([plan](BENDING_ELBOW_PLAN.md), commit c86623b).

- **Problem before:** the script turned 15 cm beyond the elbow. When the elbow bent, the sleeve caught in the crease, the robot waited for the cloth to press less, and waited for ever.
- **What changed:** it turns up to 5 cm sooner when it sees the elbow's angle change by 4 to 10 degrees (`see=0.05`), and 5 mm sooner with each further step once the cloth has made it stand
  still for ten steps in total, a second, above 8 N (`ease=0.05`; a step above 9 N counts twice, and the steps need not follow one another).

| Mark | Needed | Measured | |
|---|---|---|---|
| 1. Elbow bends, good | at least 65 % (98 of 150) | 69 % (104) | pass |
| 2. Elbow bends, better than before | at least 15 points, p < 0.01 | 26 points; 48 people better, 9 worse, p = 0.00000015 | pass |
| 3. Elbow bends, over 10 N | at most 25 runs (22 before, plus 3) | 14 | pass |
| 4. Elbow bends, each robot | at least 50 % (15 of 30) | 57 to 90 % (17 to 27) | pass |
| 5. Other arms | at most 4 points worse | 1 point better; 1 person better, 0 worse | pass |

| Elbow bends during the pull | Before | New |
|---|---:|---:|
| Panda | 47 % (14 of 30) | 57 % (17) |
| Jaco | 47 % (14) | 73 % (22) |
| Baxter | 33 % (10) | 63 % (19) |
| Sawyer | 37 % (11) | 63 % (19) |
| PR2 | 53 % (16) | 90 % (27) |

**What still fails** (46 of 150 with the bending elbow): in 32 the sleeve does not get far enough up, in 11 it does but presses with more than 10 N, in 3 both.

**Limits**
- The test came out lower than practice (69 instead of 78 %), and 9 people were worse, where practice had none.
- The elbow bends once, by about 15 degrees. Larger or repeated movements were not tried.
- **The script knows the elbow's angle exactly.** It is told where shoulder, elbow and wrist are, all wrong by the same 2 cm, and an equal error cancels out in an angle. The rule that
  stops the pull also reads the simulator. A camera would shake, and that has not been tested.
- The body has tubes for limbs. No real robot, no real person.

**Review** (Codex, gpt-6.3-astra, read only): the numbers follow from the rows, the comparison is fair, "holds with caveats". Its caveats are the exact angle, how `ease` counts, and that
one run stands at exactly 10.00 N after rounding.

Rows: `results/385_test_elbow.csv`, `results/385_test_other_arms.csv` (300 each). Again: `python -m tools.tuned_script.run --help`; the two ways are in the column `way`.
