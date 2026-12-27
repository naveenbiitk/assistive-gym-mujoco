# Taking a sleeve off when the cloth can't go through the arm

Hub card #516. MuJoCo 4.2.0, simulation, `ASSISTIVE_FRICTION=true`, usual body, physics step 0.0025 s, the cloth contact of card #513 (`ASSISTIVE_CLOTH_SKIN=arm`), the wrist of card #517, 27 December 2026, one cloud computer. Plan and marks, pushed before the test: [PLAN.md](PLAN.md) (cb17c06). New people 650000 to 650079, each once per way, skin and scene; for 70 the sleeve was on at the start. Tables: `python -m tools.over_hand.table tools/over_hand/results/test/*.csv --misses`; marks: `python -m tools.over_hand.marks tools/over_hand/results/test`.

**Question.** With cloth that can't pass through the body, does our script still take a sleeve off over the hand within 10 N?

**Answer. Yes, once the arm doesn't lie on the wheelchair's armrest.** In the task's posture "low" the forearm rests on the armrest with about 40 N, and the sleeve is caught between the two. Nobody can take it out there, ideal hands neither. Today's soft contact had let the cloth slide through the armrest. With the same arm held 3 cm higher, our script gets the sleeve off for 59 of 70 new people on dry and 50 of 70 on moist skin at 10 N. The simple controller, searched again with about as many runs, gets 18 and 6.

| New people, good over the hand, of 70 | Dry, as asked, 10 N | 15 N | Dry, arm off the armrest, 10 N | 15 N | Moist, arm off the armrest, 10 N | 15 N |
|---|---:|---:|---:|---:|---:|---:|
| **Our script, both ends** (card #454's way, unchanged) | 40 (57 %) | 44 (63 %) | **59 (84 %)** | **66 (94 %)** | **50 (71 %)** | **58 (83 %)** |
| Our script as the final plan has it | 34 (49 %) | 39 (56 %) | 52 (74 %) | 60 (86 %) | 41 (59 %) | 42 (60 %) |
| Simple controller, searched again | 15 (21 %) | 15 (21 %) | 18 (26 %) | 22 (31 %) | 6 (9 %) | 10 (14 %) |
| Simple controller as it was | 2 (3 %) | 2 (3 %) | 1 (1 %) | 1 (1 %) | not run | |

"As asked" on moist skin was not run. Before and after, for the final plan's script on dry skin at 10 N: 34 of 70, then 59 of 70 with both repairs (the arm's room, and both ends of the sleeve).

## The marks

| Mark | Result | |
|---|---|---|
| 1. The armrest blocks the sleeve: of the 23 people with less than 13 mm of room, more good off the armrest | 2 as asked, **21** off it, 19 better, 0 worse, p = 4e-6 | met |
| 2. Ahead of the simple controller searched again, 10 N | dry 59 and 18 (42 better, 1 worse); moist 50 and 6 (44 better, 0 worse) | met |
| 3. Good at 10 N: 80 % dry, 70 % moist | 84 % and 71 % | met |
| 4. At most 5 % pressed with more than 15 N | dry 4 of 70 (5.7 %), moist 12 of 70 (17 %) | **missed** |
| 5. Both ends of the measured contact within 2 people of 24 | of the first 24 people, 21 with the sleeve on: soft end 20, arm 20, bone 19; at 15 N 21, 21, 20; largest press 12, 10, 27 N | met |

New against old script, which had no mark: off the armrest at 10 N dry 9 better and 2 worse (p = 0.07), moist 10 and 1 (p = 0.01); at 15 N dry 8 and 2 (p = 0.11), moist 17 and 1 (p = 0.0001). Sign tests on the same people, not corrected for the number of comparisons.

## The count

`good` = the task's own rule (no ring of the sleeve on the arm, at most 10 or 15 N on the person in all) **and** at most one of the nine rings left the arm more than 5 cm from the finger tips (the laptop's rule in card #512). `count.py` looks after every physics step. Six made-up sleeves with known answers: over the hand none through, sideways out of the arm all nine, stays on, one and four rings through; all right (`tests/mujoco/test_over_hand.py`). On 3,000 random rings it says the same as the task's ring rule.

What it takes away from the old good runs, with today's contact (rows of card #512, nothing run again):
- **Simple controller:** all 17 of its counted sleeves left through the arm, not over the hand (card #512 found 27 of 28 on more people).
- **Our script:** 1 of the 15 good people checked (446006, four rings).
- **PPO:** card #512 has them, three trainings: 10, 15 and 14 of 28 are left; script 24 of 28.
- **With the measured contact** no sleeve left through the arm in any run of this card, so the count takes nothing away there.

## What made the script fail

1. **The armrest.** Room between forearm and armrest in the posture as asked: "low" women -2.4 mm (inside it), men 17; "bent and low" women 12, men 31; trembling and stiff arms less. The cloth is 10 mm thick in MuJoCo. 33 of 100 used people have less than 13 mm. Used people 446000 to 446029, rows of cards #512 and #513, good at 10 N:

   | Contact, method | Less than 13 mm | Others |
   |---|---:|---:|
   | Today, our script | 7 of 7 | 18 of 21 |
   | Measured arm, our script | 0 of 7 | 16 of 20 |
   | Firm, our script | 0 of 6 | 14 of 19 |
   | Firm, PPO, three trainings | 0 of 18 | 19 of 57 |

2. **Ideal hands** that know the arm exactly: 0 of these 7, two ways, 26 to 57 N. The same 7 with the arm held 3 cm over the armrest (the upper arm hangs up to 17.5 degrees less low): 7 of 7 with ideal hands and with the unchanged script, at most 5.3 N.
3. **What is left is the elbow that is bent further.** Off the armrest, the postures "same" and "low": 33 of 33 good at 10 N on dry, 32 of 33 on moist skin. Bent, and bent and low: 26 of 37 dry, 18 of 37 moist. The sleeve catches behind the elbow while the hand pulls or goes back for the other end. Taking both ends in turn repairs part of it: the old script has 20 and 13 of 37 there.

The simple controller fails for another reason: it pulls from one place, and a sleeve pulled at the cuff jams at the elbow (0 of 44 runs, whatever the numbers). Pushed from the shoulder end it comes off nearly only in the postures "same" and "low": 17 of its 18 good runs on dry skin, all 6 on moist.

## Who presses, and how hard

| Our script, both ends, of 70 | Dry, as asked | Dry, off the armrest | Moist, off the armrest |
|---|---:|---:|---:|
| Over 10 N | 30 | 11 | 20 |
| Over 15 N | 24 | 4 | 12 |
| Largest | 102 N | 32 N | 62 N |
| Middle person | 8.3 N | 1.8 N | 4.6 N |
| Over 10 N by the robot itself | 1 (23 N) | 1 (23 N) | 0 |

Nearly all of it is the cloth. The robot's one press is a Panda on its way to the cuff (650073); the repairs of cards #487, #499 and #505 are not in this branch. The 62 N (650018, moist, bent and low) come from the cloth while the hand goes to the sleeve, the same with both scripts; on dry skin the same person feels 3 N. Its cause was not looked for.

**The start.** For 10 of the 80 people the sleeve was not on at the start; by the common rule they don't count for any method. On 8 of these 10 the garment pressed with 10 to 15 N before the robot came. In the 70 that count nobody was pressed with more than 10 N before the robot came.

## Tries

Our script: 6 versions, none tuned, about 220 practice runs. Simple controller: 45 settings, about 260 runs (`search.py`; best of 40 settings: 3 of 11 used people at 10 N, 5 at 15 N, dry). Ideal hands: 22 runs. `script, softly` of card #472 is no better here: its slow pull frees no stuck sleeve with this contact. With and without the wrist the practice numbers were nearly the same (18 used people, dry 15 and 15 good).

## What this means for the paper

- **Out:** every sleeve-off rate measured with today's soft contact, for every method. About a third of the people had the arm on the armrest, where the cloth can only have come out through it, and the simple controller's sleeves went through the arm.
- **The final test** of sleeve off needs four things together: the contact, the wrist, the count over the hand and an arm that doesn't lie on the armrest, the same for every method. PPO and the copies have learned in the old scene and must learn again.
- **May say, after that test:** our script takes the sleeve off for many more people than the simple controller, on dry and moist skin. "As good as the simple controller, or behind it at 15 N" (cards #390, #433, #454, #463) was an effect of the soft contact.
- **May not say:** that the way is gentle on moist skin. One in six is pressed with more than 15 N.

## Limits

- Simulation, usual body only. On real US sizes the sleeve is also pinched between upper arm and trunk (the laptop's card #522).
- MuJoCo's cloth is 10 mm thick here, a real sleeve about 1 mm. A real sleeve under a resting arm would be caught too, but the 13 mm are ours, not a real person's.
- A helper would lift the arm off the armrest. Here the person holds it there; nobody is asked to lift it.
- Whether the paper uses this contact, the wrist and the arm's room is Naveen's decision.
- 70 people a table: about plus or minus 9 points on 84 %. The two ends of the contact were tried on 21 people only, who are easier than the rest (20 of 21 good with the contact used everywhere else), and on dry skin only.

## Run it

`bash tools/over_hand/test.sh OUTPUT_FOLDER` (about 4.5 hours on four processors; goes on where it stopped). `many.py` makes each person's start once and lets every method begin from the same one; its rows equal `run.py`'s to the digit. Practice rows: `results/practice/`.

Signed: Claude Duet (Anthropic), cloud
