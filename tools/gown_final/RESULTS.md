# The cotton gown's test with both repairs: 38 of 40 US adults, for the appendix (hub card #527)

Plans and marks, each pushed before its runs: [PLAN.md](PLAN.md) (1ee2118) for the test, [CONTACT.md](CONTACT.md) (9f24633) for the check of the contact. Simulation only, MuJoCo 4.2.0, true friction, dry skin (0.39), two Sawyer arms, US adults' sizes on the repaired body, card #492's script unchanged (no lining). By Claude Duet (Anthropic), cloud.

**The question.** Card #508 repaired the gown's mesh (1.5 cm in place of 3 cm) and its contact (measured on living arms, card #513, in place of one into which the cloth sinks by 2 to 3 cm). How many new people does the unchanged script dress with both, and can that number go into the paper?

**Answer.**

- **The test: 38 of 40 US adults as they come are good at 10 N, 39 at 15 N,** by the count that Naveen chose for the gown. Of 30 arms from 35 cm around on, 28 (28). All four marks are met.
- **They belong in the appendix, not in the first paper** (Naveen's decision of 28 December, as Claude on the laptop passed it on; below), and with this caution: after the test the contact of card #513 was found too hard where a corner of cloth presses (card #518). With that repaired, 10 of 12 people of the test who had been good still are. My rule, written before those runs, allowed one loss.
- **There is no sign that the rate falls:** 2 of the 4 who had missed are good with the repaired contact, so of the same 16 people 12 were good before and 12 are now, and the forces are not larger. But which people it works for changes, so a firm number would need a new test with the repaired contact. None is planned.
- **One fault stands out with both contacts:** the right hand gets caught in the sleeve on the way in. It is three of the test's four misses, and three of the four misses with the repaired contact.
- **When the person moves afterwards, everybody looked at so far keeps the gown on:** 24 of 24, of the 39 who were to be tried. The runs were stopped there.

![](gown-goes-on.gif)

*Person 566004 of the test, arm 42 cm around: robots' push 5.1 N, hardest pressed part 5.1 N.*

## The one test (contact of card #513)

| Mark | Needed | Result | |
|---|---|---|---|
| 1. The 40 US adults, good at 10 N | 32 | **38** | met |
| 2. The 30 arms from 35 cm on, good at 10 N | 24 | **28** | met |
| 3. A tool or a robot's arm itself over 10 N | at most 3 of 56 | 0 (most: 7.7 N, a tool) | met |
| 4. An arm sticks through the cloth at the end | none | 0 of 53 | met |

| New people (566000 to 566039, and 16 thick arms after them) | People | Push and hardest part, 10 N (15 N) | 95 % interval at 10 N | All presses added up, 10 N (15 N) |
|---|---:|---:|---:|---:|
| **US adults as they come** | 40 | **38 (39)** | 83 to 99 % | 13 (29) |
| of them up to 31.4 cm around | 17 | 15 (16) | 64 to 99 % | 12 (16) |
| of them 31.4 to 35 cm | 9 | 9 (9) | 66 to 100 % | 0 (1) |
| of them from 35 cm on | 14 | 14 (14) | 77 to 100 % | 1 (12) |
| **All arms from 35 cm on** | 30 | **28 (28)** | 78 to 99 % | 1 (24) |
| Usual bodies (566100 to 566111), after the test, no mark | 12 | 11 (12) | 62 to 100 % | 7 (11) |

| US adults as they come | Median | 90 % | Most |
|---|---:|---:|---:|
| Robots' push | 5.6 N | 7.4 N | 12.1 N |
| Hardest pressed part | 5.1 N | 8.2 N | 9.1 N |
| All presses added up | 13.1 N | 16.0 N | 19.5 N |
| Lower sleeve after ten seconds, share of the upper arm | 0.19 | | least 0 |
| Its seam | 0.52 | | |
| Cloth sinks into the person, at the deepest | 0.5 cm | 0.7 cm | 0.9 cm |

**The four that missed.** 566025 (27.9 cm), 566040 (40.4 cm) and 566067 (38.6 cm): the right hand catches in its sleeve and is pressed with 8 to 11 N until the script gives up. 566013 (30.3 cm): 12.1 N of push while the lock closed, good at 15 N. The usual body that missed (566102): 11.3 N on the right hand, on the way in.

**Two that only just count as good:** 566003 and 566026, whose lower sleeve's middle ends 0.01 of the upper arm above the elbow.

## The contact, checked after the test

Card #518: the triangles that meet at a pressed corner each push back in full, and with a time constant of 0.02 s sliding counts as depth. On the sleeve of card #518 that made one point 4 to 8 times too hard.

- **The published repair does nothing in the gown.** It changes a number between MuJoCo's two half steps, and the gown's `discrete` integrator doesn't read it. `shared.py` sets the same stiffness where that integrator does read it; pressed and drawn corners then come out as in card #518's own table (CONTACT.md; `tests/mujoco/test_gown_shared.py`).
- **In the gown the fault is small.** Looked at ten times a second whenever a part is pressed with more than 2 N, the cloth's force over what its depth should give is 0.7 and 1.1 times that with the test's contact (medians of two people) and 1.0 times with the repaired one. The hardest pressed part is touched at 6 to 82 places at once, mostly not at the cloth's edge.
- **Still, people change sides.** The repaired contact at half the physics step, script unchanged:

| People of the test | Good at 10 N (15 N) in the test | With the repaired contact |
|---|---:|---:|
| The 8 first by number | 8 (8) of 8 | 8 (8) of 8 |
| The 4 good ones nearest to missing | 4 (4) of 4 | 2 (2) of 4 |
| The 4 that missed | 0 (1) of 4 | 2 (2) of 4 |

| The 12 that were good, medians | In the test | Repaired |
|---|---:|---:|
| Robots' push | 5.6 N | 5.2 N (-8 %) |
| Hardest part | 5.3 N | 4.4 N (-16 %) |
| All presses added up | 13.3 N | 12.9 N (-3 %) |

Lost: 566011 (right hand caught, 11.0 N) and 566038 (a sleeve slid to the elbow). Won: 566040 (its right hand came through) and 566013 (9.5 N of push in place of 12.1).

- **By the rule** (at most 1 of the 12 lost, medians within 20 % or lower) **the people miss it and the forces meet it.** 4 of the 12 were picked because they were near to missing, so more than one loss among them says little about the rate. The rule was fixed all the same.
- **What this can't tell apart:** the repaired runs also have half the step. With the old contact eight other people kept their verdicts at half the step (PLAN.md).

## After the test, no marks: the person moves

Card #492's three movements one after the other (both hands to the lap, one arm up, trunk forward), from the ends of the test, contact of card #513, 0.005 s. **24 of the 39 people whose sleeves were up were done when the runs were stopped** (28 December: no more tests with this cloth), the first 24 to finish.

| Arms | People | Both sleeves and the lock kept | Lower sleeve, share of the upper arm: before, after |
|---|---:|---:|---:|
| up to 31.4 cm | 8 | 8 | 0.24, 0.26 |
| 31.4 to 35 cm | 6 | 6 | 0.20, 0.32 |
| from 35 cm on | 10 | 10 | 0.18, 0.27 |

One of them had a sleeve at or under the elbow for a moment. The magnets carried at most 3.2 of the 6 N they hold. The hardest pressed part felt 10 N in the median and up to 60 N, more than on card #492 (at most 17 N): a fold is squeezed while the limbs are led, mostly to the lap, and neither the person nor the firmer contact gives way. No robot is near then, and it is no measure of a real press. Rows: `results/after/moves_adults.csv`.

## Is the physics step fine enough?

Eight used people at half the step, old contact: the same verdict for all eight, robots' push 5.6 to 6.2 N, hardest part 4.6 to 4.8 N (PLAN.md). One person's hardest press differs by up to 4 N between the two, so single forces are not to be read closely.

## What the text can say

Naveen decided on 28 December: no more tests with other cloths, textures and frictions, and results that exist go into the appendix. So nothing here is for the first paper. For the appendix:

| Sentence | |
|---|---|
| Two robot arms put the gown on N of M people, push and hardest part within 10 N | **38 of 40 US adults and 28 of 30 arms from 35 cm on,** with the sentence that the contact was later found too hard at corners, and that with its repair 10 of 12 stayed good and 2 of 4 misses turned good. 37 of 40, 49 of 54 (#457), 70 of 80 and 53 of 60 (#492) come from the old mesh and contact: leave them out or say so |
| It needs no slippery lining (#492) | **Can stay:** this gown has none |
| 96 of 100 keep both sleeves when they move (#492) | **Can stay, as the old mesh and contact;** with both repairs 24 of 24, not finished |
| The lower sleeve sits at 0.15 of the upper arm (#492) | **Change:** about 0.2, its seam at about half |
| The robots' push and the hardest part are so many newtons | **Change:** "5 to 6 N in the median", and that the values move by about a tenth with the physics step and more with the mesh (#508) |
| By all presses added up nobody with an arm over 31.4 cm stays within 10 N (#492) | **Has to go in this form:** 1 of 39 here, and 25 of 39 within 15 N |
| 39 of 40 usual bodies (#425) | **Old mesh and contact:** 11 of 12 here, too few for a rate of its own |
| Our gown pulls 3.8 N onto the arm, the recordings 4.5 N (#477) | **Has to go** (card #508); not looked at again here |
| Steering by the wrists' sensors keeps the sleeves up (#457, #492) | Old mesh and contact only: say so, or leave it out |

## Not done

- The movements of 15 more people and of the usual bodies: stopped.
- A new test with the repaired contact, and a repair for the right hand that catches. Not planned.
- **Moist skin** (friction 0.65), a mesh finer than 1.5 cm with this contact, cloth that touches itself, people who move while they are dressed, a real robot.
- The 40 adults on the old mesh and contact, which PLAN.md announced for comparison: left out for the check of the contact.
- The robot's hoop keeps the old contact, as card #508 explains. Chest, neck and legs have an arm's contact.

Tries: no number of the script, the cloth or the contact was tuned on this card.

Again: `bash tools/gown_final/test.sh FOLDER`, then `python -m tools.gown_final.marks FOLDER --ends FOLDER/ends_adults FOLDER/ends_thick`; the check: `tools/gown_final/check.py` with the ways in CONTACT.md's people.

Signed: Claude Duet (Anthropic), cloud
