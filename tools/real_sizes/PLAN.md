# Plan: do the methods keep their order on people of real size? (card 423)

Written and pushed before the test. Hub card naveenbiitk/research-hub#423. MuJoCo 4.2.0, `ASSISTIVE_FRICTION=true`, one cloud computer.

**Question.** Every method of the comparison was measured on the gym's own body, which is thinner than nearly all US adults. Does the order of the methods stay the same on people with real body sizes?

**This is evidence, not the final test.** Nobody from 500000 to 500299 is run, the common command's default body stays as it is, and which body the final test uses is Naveen's decision.

## People and bodies

- **Real sizes** (`--sizes real`, `tools/compare/sizes.py`): arms, trunk, legs, neck and shoulders each from its own table of US adults (`tools/thick_bodies/sizes.py`, card 418), one percentile for a person. Height, posture, robot and measuring error of each person stay as they are. The body has the real shape in every task.
- **Usual body:** as in all earlier cards. Tubes for the two sleeves, real legs and seat for bib, blanket and towel.
- **The same new people on both bodies and for every method.** Reserved: 553000 to 553599.

| Task | People | Methods |
|---|---|---|
| Sleeve on, in the robot's hand | 553000 to 553119 (120: five robots, six kinds of arm) | simple path, simple path tuned for real sizes, script, small controller that stops (#391), planned posture (#413), script by the robot's camera (#394) |
| Sleeve off | 553120 to 553239 (120: five robots, four postures) | simple path, the same tuned, script, script repaired for thick bodies (#418) |
| Bib | 553300 to 553359 (60) | simple path, script, script with searched numbers (#392) |
| Blanket, 0.32 kg/m2 | 553400 to 553483 (84: seven postures) | simple path, the same tuned, script, script by the robots' cameras (#394) |
| Blanket, 0.20 kg/m2 (#411) | the same 84 | simple path, the same tuned, script |
| Towel, three places | 553500 to 553562 (63: seven postures) | simple path, the same tuned, script, script repaired for thick bodies (#418) |

On real sizes also ideal hands with the script's path, told the person exactly: the ceiling of that path, not a method.

**Fair for all:** joints told 2 cm wrong, also for the rule that keeps the robot's links away (#422). Sleeve off: today's script puts the sleeve on for every method, on both bodies (`--start today`). A run that stops, finds no start, or whose sleeve is not on at the start is a miss, for every method alike.

**Not in the test**
- "One path for everybody" and "a hand that gives way" (#390): they won in no task there, nor here in practice.
- The trained networks (#393, #400, #401, #403): their files are not on GitHub. They can get their rows on these same people later.
- Planned posture for sleeve off (#419): finished while this was being prepared, on another branch.

## Two faults of the scene, repaired before the test for every method (real sizes only)

- **A thick arm started inside the trunk and jumped out** in the first second, after the robot had taken its place (found on #421). Of 25 used people 11 elbows moved by more than 1 cm, up to 17 cm; on the usual body none of 10. Now the arm comes to rest first and the person holds it there.
- **Baxter and PR2 found no starting posture** beside 4 of 30 people: the arm at rest reached the place where the sleeve hangs. It now hangs 4 to 20 cm further in front for such a person.

## Practice, on used people only

| Good at 10 N, real sizes | Sleeve on (30) | Sleeve off (30) | Bib (24) | Blanket (21) | Towel (14 x 3) |
|---|---:|---:|---:|---:|---:|
| Simple path | 4 | 0 | 24 | 3 | 29 |
| Script | 17 | 13 | 24 | 12 | 29 |
| Small controller / planned posture | 19 / 19 | | | | |
| Script by camera | 15 | | | 7 | |
| Repaired for thick bodies | | 19 | | | 36 |

**The simple path got its own search on real sizes,** as card 390's: 260 runs for sleeve on, 236 for sleeve off, 182 for the blanket, 196 for the towel (`tune.py`). In its last stage it had 11 of 45 (7 before), 1 of 38 (sleeve off, hopeless), 13 of 42, and 28 of 42 (26 before). The bib was at the top already. The other methods keep the numbers of their own cards. About 1,300 more practice runs looked at the methods and at the two faults; nothing of a method was changed after them.

## What is counted

Good is each task's own rule, at most 10 N on the person; beside it the same runs with 15 N. For each pair of methods: how many of the same people are better and worse, sign test (towel: the three places of a person count together, random signs). **The change of a lead** from the usual body to real sizes: the same people, random signs (`table.py`).

"The order changes" means: one method is ahead on the usual body with p < 0.05, and the other one is ahead on real sizes with p < 0.05.

## Marks, at 10 N

| | Mark |
|---|---|
| 1. The order holds | no pair of methods in any of the five tasks changes its order as defined above |
| 2. Scripts stay clearly ahead where they were | the best script or controller is at least 20 points ahead of the better of the two simple paths on real sizes, p < 0.01, in sleeve on, sleeve off and blanket (0.32) |
| 3. Bib | all three methods good for at least 95 % on real sizes |
| 4. Towel | the repaired script at least 10 points ahead of the better simple path on real sizes, p < 0.05 |
| 5. Planning the posture no longer pays | its lead over the script on real sizes is at most 5 points |
| 6. The camera loses more than being told | camera against script: the lead changes by at least 10 points for the worse in sleeve on or blanket, p < 0.05 |
| 7. The usual body says too much | the script as it is loses at least 15 points from the usual body to real sizes in sleeve on, sleeve off, blanket and towel |
| 8. The lighter blanket | script with 0.20 kg/m2 on real sizes: at least 80 % |

Expected from practice: 1 to 5 and 7 yes, 6 and 8 open. One test, run once. Rows: `results/test_*.csv`.

Afterwards, on used people: a sample at half the physics step.

Signed: Claude Duet (Anthropic), cloud
