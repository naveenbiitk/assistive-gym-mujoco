# Towel and sleeves on moist skin: plan and marks before the test (card 432)

MuJoCo 4.2.0, true cloth friction (`ASSISTIVE_FRICTION=true`), every robot told the person 2 cm wrong and never told the friction. The scenes, the starts and today's ways are those of card 433 (gym PR 142 and 148). Sleeve on runs at a physics step of 0.005 s. Practice was on used people only.

**The friction.** Dry skin as it always was here: sleeve 0.39, towel 0.45. Moist skin: 0.65 for all, the upper end of normally moist skin on a dry hospital fabric (0.53 men, 0.61 women; soaked skin 0.56 and 0.66; [PMC2607440](https://pmc.ncbi.nlm.nih.gov/articles/PMC2607440)). 0.9 stands for a wet fabric, whose weight is not in it. A sleeve that comes off went on over dry skin, so both skins have the same start: the friction changes when the robot begins (`--more friction=0.65`).

**What practice showed, today's scripts, the same people dry and moist, at 10 N**

| | Dry | Moist | |
|---|---:|---:|---|
| Sleeve on (`way`) | 56 of 60 | 34 of 60 | repaired |
| Sleeve on, real US sizes | 22 of 30 | 2 of 30 | the same repair |
| Sleeve off (`script`) | 70 of 76 | 46 of 76 | repaired |
| Sleeve off, real US sizes (card 418's script, which goes round the elbow for everybody) | 17 of 22 | 15 of 22 | left as it is |
| Towel, chest | 38 of 40 | 39 of 40 | left as it is |
| Towel, hips and thighs | 37 of 40 | 28 of 40 | repaired |
| Towel, lower legs | 39 of 40 | 40 of 40 | left as it is |
| Cotton sleeve on its half hoop (card 421) | 40 of 40 | 40 of 40 | left as it is |
| The same, real US sizes | 40 of 40 | 36 of 40 | left as it is (p = 0.12) |

**Where the cloth holds, and the one change for each**
1. **Sleeve on.** The sleeve sticks round a bent elbow, mostly when the arm is raised high or hangs low: the hand pulls along the upper arm at its limit and the cuff's half stays on the forearm. Now the hand goes further past the elbow before it turns, runs beside the upper arm however far the elbow is bent, and when the cloth holds it, it goes back sooner and further (`way, both skins`, numbers in `tools/compare/by_way.py`).
2. **Sleeve off.** The same place on the way back. When the hand feels more than 2 N while the last rings are not past the elbow, it lets go, brings the cuff's back side round the elbow and takes the cuff again (`script, both skins`). To do it for everybody from the start cost 3 to 4 of 39 on dry skin.
3. **Towel over the hips.** The back edge catches on the feet, or the hands pull the towel down over the belly. Now the hands start further apart, go slower and come together while they go down (`script, both skins`; chest and lower legs are the old way, number for number).

**The simple controller** got a search of its own on both skins at once: five rounds of 96 runs a task, two of three with moist skin, begun at card 433's numbers, then a check on about 60 other people beside those numbers. Both sleeves were still getting better, so they got five rounds more. What it found goes into the test (`follows, both skins`, `follows, looks, both skins`):

| Check, simple controller, before and after | People | Dry, 10 N | Moist, 10 N | Moist, 15 N |
|---|---:|---:|---:|---:|
| Sleeve on | 60 | 48, 48 | 24, 35 | 27, 42 |
| Sleeve off | 54 | 33, 33 | 17, 27 | 47, 52 |
| Towel, three places | 63 runs | 58, 58 | 50, 55 | 53, 55 |

**What runs, once.** People nobody has used, reserved on the hub: 598300 to 598699 (598000 to 598299, reserved here first, were used by card 447 the same morning and are not touched). One command: `bash tools/moist_skin/test_sleeves_towel.sh OUT CARD_421_FOLDER`.

| Part | People | Body | Ways, each on dry and on moist skin |
|---|---|---|---|
| A. Sleeve on | 598300 to 598399 | usual | today's, new, simple today's, simple new; PPO on moist skin only; new at 0.9 |
| B. Sleeve off | 598400 to 598499 | usual | the same |
| C. Towel, three places each | 598500 to 598599 | usual | today's, new, simple today's, simple new; new at 0.9 |
| D. All three | 598600 to 598649 | real US sizes | today's and new; sleeve off only card 418's script. Also counted: whose arm the body model jams against the chest |
| E. Cotton sleeve on its hoop | 598650 to 598699 | usual and real | card 421's way |

Good is each task's own rule with at most 10 N on the person; beside it 15 N. A stopped run is a miss; where the sleeve was not on, nobody counts for sleeve off. Sleeves: "in the robot's hand", and a sleeve stretchier than real fabric.

**Marks, at 10 N, usual body unless it says otherwise**

| | |
|---|---|
| M1. New way, moist against dry | at most 5 points fewer, in each of the three tasks |
| M2. New way against today's, dry | at most 3 points fewer, in each task |
| M3. New way against today's, moist | sleeve on and sleeve off at least 15 points more, p < 0.01; towel over the hips at least 8 points more, p < 0.05 |
| M4. The robot itself | the new ways press the person with more than 10 N no more often than today's |
| M5. Real sizes, sleeve on | moist at least 30 points more than today's, p < 0.01; dry at most 3 points fewer |
| M6. Real sizes, towel and sleeve off | moist at most 5 points below dry |
| M7. Cotton sleeve | moist at most 5 points below dry on the usual body |

Practice says that M1 can be missed for the sleeves: new way, moist against dry, sleeve on 49 of 60 against 50 of 60 and before that 49 against 55 on other people; sleeve off 33 against 36 of 39. The new ways and the simple controller's new numbers were chosen on people like these, so practice flatters them.

**Tries.** Today's and other known ways aside: sleeve on 53 settings by hand, 21 of them only with ideal hands (about 1,200 runs), then a search of 5 rounds with 8 settings each on raised and low arms (696 runs) and one stopped after its first round (112 runs); sleeve off 32 settings (1,400 runs); towel 16 settings (600 runs). The simple controller: 10 rounds of 8 settings for each sleeve and 5 for the towel, 3,100 runs with the checks. All rows are in `results/practice_432_*.csv`.

**A fault of the real-size body.** Card 425 found that the model pushes some thick arms into the chest with thousands of N. Before any robot moves this holds for 4 of 30 practice people here too (400 to 2,500 N, `own_arm.py`; the others at most 140 N). Card 453 repairs the body elsewhere. Here nobody is taken out; the test counts these people, and the rates on real sizes may change after that repair.

Nothing is tuned or run again after the test.

Signed: Claude Duet (Anthropic), cloud
