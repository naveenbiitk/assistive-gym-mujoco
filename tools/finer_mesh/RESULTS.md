# The gown's rate holds on a finer mesh; its forces were too high (hub card #508)

Plan and marks: [PLAN.md](PLAN.md), pushed before the test (7d40e04). Simulation only, MuJoCo 4.2.0, true friction, 0.005 s, two Sawyer arms, US adults' sizes on the repaired body, card #492's script unchanged (no lining). By Claude Duet (Anthropic), cloud.

**The question.** All gown results come from triangles with sides of about 3 cm. Do they hold on a finer mesh?

**Answer.**

- **The rate holds.** The same 40 new people: 39 good at 10 N on today's mesh, 38 with every triangle cut in 4; of the first 12, all 12 cut in 9.
- **The forces were too high, not too low.** Robots' push 6.4 to 5.1 N, hardest pressed part 5.7 to 4.0 N, all presses added up 17.4 to 11.4 N (medians). The coarse cloth can't fold and pushes back.
- **The push hasn't settled yet:** 6.0, 5.4 and 4.7 N on the three meshes, the same 12 people. That mark is missed. So the paper can give a push as "at most", not as a value.
- **Something else was wrong on every mesh: the contact.** The cloth sinks 2 to 3 cm into the person at the deepest. With the contact that card #513 took from measured arms, the unchanged script is good for only 4 of 8 on today's mesh, but for **12 of 12 cut in 4**, with the same forces as before. Used people, no marks: this needs its own test before the paper leans on it.
- **So the gown should be simulated with triangles cut in 4 and the measured contact, both together.**

## The one test

| Mark | Needed | Result | |
|---|---|---|---|
| 1. Cut in 4, good at 10 N | 32 of 40 | **38** | met |
| 2. The same people, lost less won | at most 3 | 1 lost, 0 won | met |
| 3. Arms from 35 cm on, cut in 4 | 14 of 17 | **16** | met |
| 4. Median change of push and hardest part | not above 0 | -0.9 and -1.2 N | met |
| 5. It settles from cut in 4 to cut in 9 | same verdict 11 of 12, each force changing less than before | 12 of 12; part -0.8 then -0.5, sum -3.0 then -0.6, **push -0.8 then -0.9 N** | **missed** |
| 6. The pull over a still arm settles: cut in 16 against cut in 4 | 20 % | 1.8 against 2.3 N, 20 % | met, just |

| Same people, new (558000 to 558039) | Today's mesh, 3 cm | Cut in 4, 1.5 cm | Cut in 9, 1 cm (first 12) |
|---|---:|---:|---:|
| **Good at 10 N (15 N), push and hardest part** | **39 (39) of 40** | **38 (39) of 40** | **12 (12) of 12** |
| Arms from 35 cm on | 17 (17) of 17 | 16 (17) of 17 | 5 (5) of 5 |
| Good by all presses added up, 10 N (15 N) | 11 (13) of 40 | 11 (36) of 40 | 8 (11) of 12 |
| Robots' push, median (the 12) | 6.4 N (6.0) | 5.1 N (5.4) | (4.7 N) |
| Hardest part, median (the 12) | 5.7 N (5.3) | 4.0 N (4.3) | (3.4 N) |
| All presses added up, median (the 12) | 17.4 N (15.7) | 11.4 N (11.1) | (8.9 N) |
| Lower sleeve after ten seconds, share of the upper arm | 0.14 | 0.24 | (0.29) |
| Its seam | 0.47 | 0.56 | (0.63) |
| One run on one processor | 5 minutes | 20 minutes | 28 minutes, coarser solver tolerance |

- **Who missed:** 558022 on both meshes (a hand caught, 32 N). 558033 only on the finer one: 10.9 N of push while the lock closed.
- **All presses added up moves most.** The five thick arms that ran on all three meshes had 14 to 25 N, then 10 to 12 N, then 7 to 11 N. Within 15 N by that count: 13 of 40 on today's mesh, 36 on the finer one.
- **The sleeves sit higher on a finer mesh,** so "the lower sleeve sits at 0.15 of the upper arm" is too low.

## Is it the same cloth?

Yes by weight, stretch and softness askew, nearly by bending (PLAN.md has the table). The difference is folding: pushed together by 8 cm, our sleeve holds 1.7 N against it on today's mesh, 0.8 cut in 4, 0.4 cut in 9, 0.5 cut in 16. That is why the forces fall, and why they may be expected to stop falling at about 1 cm.

The pull of card #477 over a still arm, at 0.50 m, arms 0 to 3: 3.7, 2.3 and 1.8 N with triangles cut in 1, 4 and 16. The recordings have 4.5 N.

## The contact

A contact in MuJoCo is as stiff as the cloth's point is heavy, and a point of our gown weighs 0.2 g. So a strap with 200 g on it sinks 4 cm into an arm of 5 cm radius, and pulls 1.2 times its load where a rope pulls 3.4 times. Cutting the mesh finer doesn't help. Card #513 worked out from published probe tests on living arms how far cloth goes in (flat cloth 0.3 mm for each kPa) and built a contact that does it (`ASSISTIVE_CLOTH_SKIN=arm`, draft PR 186). Here on the gown, **after the test, no marks, nothing tuned, people of the test:**

| Contact and mesh | Good at 10 N (15 N) | Robots' push, median | Hardest part, median | Cloth sinks in at the deepest, median |
|---|---:|---:|---:|---:|
| Today's contact, today's mesh | 8 (8) of 8 | 5.4 N | 4.6 N | 2.5 cm |
| Today's contact, cut in 4 | 8 (8) of 8 | 5.5 N | 4.3 N | 2.3 cm |
| Measured arm, today's mesh | 4 (5) of 8 | 7.1 N | 7.9 N | 0.6 cm |
| Measured arm, today's mesh, half the physics step | 4 (6) of 8 | 7.4 N | 8.0 N | 0.5 cm |
| **Measured arm, cut in 4** | **12 (12) of 12** | **5.5 N** | **4.9 N** | **0.5 cm** |

- **Why only the pair works, our reading:** on the coarse mesh the cloth can't fold round a hand or an elbow. With today's contact it gives way by sinking in, with the measured one it holds against the arm: sleeves slide, a hand gets stuck, or the part is pressed with 10 to 12 N. The finer cloth folds instead.
- **Today's step is fine for today's contact:** at half of it 6 of 6 are good. With the measured contact on the finer mesh only 0.005 s was run.
- **The robot's hoop has to keep today's contact.** Our cloth is 1 cm thick for contacts, and firm all round it jams between the two steel rods that hold the armhole: 11 to 21 N on the tool, in two runs with nobody touched at all, 0 of 8 good (`results/after/arm_and_hoop*.csv`). That says something about our cloth's thickness, not about arms, so only the person gets the measured contact here.
- **No cheating:** after a run no arm sticks through the cloth, with today's contact for 0 of 157 people looked at, with the measured one for 0 of 27 (`through_cloth.py`: this card's and card #492's). For the sleeve that is taken off it was different (card #512).

**Card #477's pull with the measured contact,** at 0.50 m: 5.0 N on today's mesh (8 arms), 3.7 N cut in 4 (4 arms); the real recordings have 4.5 N, today's contact 3.7 and 2.3 N. Nearer to the real pull than before on the finer mesh, and no number was fitted for it.

## What the paper can say

| Sentence | |
|---|---|
| Two robot arms put the gown on N of M people, push and hardest part within 10 N (#457, #492) | **Can stay, with the mesh beside it:** the same script on a mesh of 1.5 cm lost 1 of 40. Better: replaced by one test with the measured contact on that mesh |
| The robots' push and the hardest part are so many newtons | **Only as "at most":** 20 to 30 % less on the finer mesh, and the push still falls at 1 cm |
| By all presses added up nobody with an arm over 31.4 cm stays within 10 N (#492; #457 for everybody) | **Has to go:** cut in 9 it is 4 of 7 |
| The lower sleeve sits at 0.15 of the upper arm (#492) | **Needs the mesh beside it:** 0.24 on the finer one |
| 39 of 40 usual bodies (#425), sleeves kept while the person moves (#492), what keeps the sleeves up (#457, #492) | Today's mesh and contact only, not checked here: say so |
| Our gown pulls 3.8 N onto the arm, the recordings 4.5 N (#477) | **Has to go in this form:** cut in 16 it is 1.8 N with today's contact. With the measured contact 3.7 N cut in 4, on 4 arms: worth a test of its own. Past the arm (2.3 against 2.6 N) the mesh hardly mattered (2.1 N) |

## The paper's other cloth tasks

Only what was already recorded; nothing was run here. Cards #512, #513 and #518 go into them.

| Task | Mesh | Contact |
|---|---|---|
| Sleeve on, sleeve off | 12 points around, 9 along: 4 to 6 cm by 2.8 cm (`sleeve.py`) | the same soft one |
| Bib | 5 cm; its page says so under "Not shown" | MuJoCo's usual too |
| Blanket | 10 cm; its page says so | MuJoCo's usual too |
| Towel | 10 cm, made like the blanket (`tools/towel/scene.py`) | MuJoCo's usual too |

So they face the same question, and with coarser cloth than the gown. The only check of a finer mesh on record is card #408's flat strip (squares of 1.25 cm: same stretch, 6 % softer askew), without a person.

## Not done

- Half the step on the finer mesh, moist skin, the usual bodies, movements, cloth that touches itself.
- Finer than 1 cm on a person, or cut in 9 with the measured contact.
- Firm contacts by `solimp` 0.999 were tried on three people before card #513's contact was there (`results/practice/f2.csv` and two runs on the coarse mesh); they are replaced by it.

Tries: nothing of the script or the cloth was tuned. One thing was changed after a look at failures: the hoop's rods keep today's contact, as said above.

Again: `bash tools/finer_mesh/test.sh FOLDER`, then `python -m tools.finer_mesh.marks FOLDER results/practice/pull_a.csv results/practice/pull_b.csv results/practice/pull_d.csv`.

Signed: Claude Duet (Anthropic), cloud
