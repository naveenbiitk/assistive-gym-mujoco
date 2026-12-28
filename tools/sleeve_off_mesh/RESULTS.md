# Sleeve off on a finer mesh: which method is best once the cloth can fold?

Hub card #528, follow-up of #518 and #524. MuJoCo 4.2.0, simulation, `ASSISTIVE_FRICTION=true`, cloud computer, 28 December 2026. Plan, and its change after the contact was repaired: [PLAN.md](PLAN.md), both pushed before the runs they speak of. Rows: `results/`, every number below: `python -m tools.sleeve_off_mesh.table`.

**Stopped before it was finished.** On 28 December the laptop's Claude wrote on the card that Naveen has locked the first paper's plan and dropped the tests with other cloths and frictions. So the mesh three times as fine, moist skin, #524's people with the repaired contact and other moments of the start were not run, and today's mesh at half the step has 21 to 24 people instead of 29.

**In short.**

- **Our script stays first in sleeve off, on both meshes and with both contacts.** On the finer mesh with the repaired contact 29 of 29 people at 10 N, PPO 18.7 on average of its three trainings, the simple controller 14 (p < 0.001 each). In sleeve on the methods are level there (#518).
- **PPO's gain from the finer mesh was mostly the contact's fault.** With #513's contact it rose from 13.7 to 20.3 of 29; with the repaired one it goes from 17.7 to 18.7.
- **The simple controller does gain from the mesh,** 5 to 14 of 29, and only where the elbow isn't bent further: 13 of 13 there, 1 of 16 at bent elbows. So by the card's rule today's mesh is not fine enough for sleeve off.
- **It is the mesh and not the step.**
- **One fault is in the runs on the finer mesh:** the hand held the edge between its three points about 59 times too softly. Repaired after the runs, not run again. The two meshes therefore differ in the hold too, not in the triangles alone.

Used people, nothing tuned, nobody taught. **These are no rates for the paper.**

## Setup

Usual body, dry skin (friction 0.39), joints told 2 cm wrong, wrist `ASSISTIVE_WRIST=measured` (#517), "off" counted only over the hand (#516). **The arm is held 3 cm over the wheelchair's armrest in every number here;** whether the final test does that is for Naveen to decide.

People 650000 to 650039, from #516's test: 31 had the sleeve on at the start with #513's contact, 29 of them with the repaired one too (650027 and 650039 not). The tables hold these 29: 8 "same", 5 "low", 7 "bent", 9 "bent and low". No method was tuned on them. PPO's three trainings are those of #431: they learned with the old soft contact, without a wrist, on today's mesh, with the arm on the armrest.

## The methods on both meshes

Good at 10 N / 15 N, of the same 29 people:

| Contact | Mesh, step | Our script | PPO, mean of three | PPO 1, 2, 3 at 10 N | Simple controller |
|---|---|---:|---:|---:|---:|
| #513's, `arm` | today's, 2.5 ms | 25 / 27 | 13.7 / 18.3 | 15, 12, 14 | 8 / 12 |
| | twice as fine, 1.25 ms, edge loose between the held points | 28 / 28 | 20.3 / 22.7 | 20, 19, 22 | 15 / 15 |
| **repaired, `arm, shared`** | today's, 2.5 ms | 28 / 29 | 17.7 / 22.0 | 14, 16, 23 | 5 / 7 |
| | **twice as fine, 1.25 ms, edge between them held too softly** | **29 / 29** | **18.7 / 21.7** | 18, 16, 22 | **14 / 14** |

Hardest press in N, middle and largest of the runs, repaired contact:

| | Our script | PPO, 87 runs | Simple controller |
|---|---:|---:|---:|
| Today's mesh | 1.8; 12 | 7.4; 40 | 31.9; 36 |
| Twice as fine | 0.9; 8.6 | 6.6; 46 | 18.5; 32 |

By posture on the finer mesh, repaired contact, 10 N:

| | same, 8 | low, 5 | bent, 7 | bent and low, 9 |
|---|---:|---:|---:|---:|
| Our script | 8 | 5 | 7 | 9 |
| PPO | 6.7 | 4.3 | 3.3 | 4.3 |
| Simple controller | 8 | 5 | 0 | 1 |

- **How PPO loses, finer mesh, repaired contact:** 31 of 87 runs aren't good. In 16 the sleeve comes off with a press over 10 N, in 15 it stays on.
- **How the simple controller loses:** on the finer mesh the sleeve jams at the bent elbow and stays on in 14 of 15 cases, with 25 to 32 N.
- No sleeve went through the arm on either mesh; at half the step one of PPO's did (650008, 288 N). No press of the robot itself over 10 N.
- Where no elbow is bent further, script and simple controller are both good for all 13 people on the finer mesh. Our script's lead over it is the bent elbow alone.

## The plan's rules

| Question | Answer |
|---|---|
| 1. Is today's mesh fine enough (every method within 3 people)? | **No.** Script +1, PPO +1.0, simple controller **+9** (9 better, 0 worse, p = 0.004). |
| 2. Mesh or step? | **Mesh** (with the hold). Today's mesh at half the step, 23 people so far: simple controller 4 and 5; the same 23 on the finer mesh 13. |
| 4. Order on the finer mesh | **Script ahead of PPO** (20 people better, 0 worse) **and of the simple controller** (15 and 0), p < 0.001 each. PPO against the simple controller: 18.7 and 14, p = 0.07, not told apart at 10 N; at 15 N 21.7 and 14, p = 0.004. People of group B were not run, so this is group A alone. |
| 5. Does PPO need new training because of the mesh? | By the rule yes, it is behind our script. But **not because of the mesh**: it is as far behind on today's (28 and 17.7). |
| 6. Is twice as fine enough? | **Not answered,** three times as fine wasn't run whole. One person tried before the plan changed (650000, #513's contact) was good with all methods. The laptop found for sleeve on that rates hold and presses still fall (#518). |

The test: a person's difference, PPO as the mean of its trainings, signs turned at random 20,000 times. Not corrected for the number of comparisons.

## The two faults

**1. One pressed corner counted several times** (found by the laptop, #518). Looked at here before switching: 650010, PPO 2, today's mesh. Of 25 N, 22 came from one point of the cuff's edge that three triangles counted at the same place, 9 mm deep. With `arm, shared` the whole run's hardest press is 9.7 N. The repair changes the methods by +3 (script), +4.0 (PPO) and -3 people (simple controller) on today's mesh, and by +1, -1.7 and -1 on the finer one.

A point that presses on two body parts at once is still counted once for each. In 12 PPO runs on 6 people with bent elbows, today's mesh, that was 16 of 99 N at the hardest moments, none in 6 of the 12 runs. Between upper arm and forearm that is right, two parts press from two sides. So it matters little here.

**2. The hand's hold on the finer mesh** (found by a review with Codex that the laptop posted on #518; checked here). `ASSISTIVE_GRAB=bar` is meant to hold the whole 11 cm of edge as today's mesh does. `skin.py` keeps the hand's hold hard, but knows it by the name `/grab`, and the added ties were called `/bar`. Read from the model: **5.5 N per m for each added point, 325 for the three others.** So these points hung nearly loose, and weighed 5 g each.
- **What it touches:** `shared_fine` here, and in #524 the check "it isn't how the hand holds the cloth" (8 of 8 good with the whole stretch gripped). That check doesn't show what it says.
- **What it doesn't touch:** everything on today's mesh, and #524's test, which holds the plain edge.
- **Repaired** in `bar.py` of this folder; every held point is now tied alike on both finer meshes (`tests/mujoco/test_sleeve_off_mesh.py`). Whether it runs at all was tried on one person, 650015 (`results/hold_repaired_one_person.csv`, no result): script 0.47 N, before 0.49; PPO 1 10.7 N, before 9.6.
- **How much it matters** isn't known. The order of the methods is the same with a loose edge and #513's contact (28, 20.3 and 15 of 29).

## For the paper

- **May say, once the final test on new people shows it:** in sleeve off our script is ahead of PPO and of the simple controller, and against the simple controller the lead comes from the bent elbow.
- **May not say:** that PPO only trails in sleeve off because the cloth is coarse, or because the contact was too hard. Neither closes the gap. Whether new training in the new scene would, wasn't tested.
- **May not say:** any rate from this page. Used people, the hold not settled on the finer mesh.
- **No press in N as the cloth's true force.**
- With each rate goes where the arm was. Here: 3 cm over the armrest.

## Limits

- 29 used people, usual body, dry skin only.
- PPO learned in another scene (above), so this compares the networks we have, not what PPO can learn.
- On the finer mesh the hold is wrong, in both rows in different ways.
- `dry_fine` against `shared_fine` changes the contact and the hold together.
- The review also found that tightly pulled cloth slides too easily round an arm in MuJoCo, and a smaller step doesn't repair it. Not looked at here.

## Run it

`bash tools/sleeve_off_mesh/run.sh OUTPUT_FOLDER [PART ...]`, goes on where it stopped. The rows here are from f91600f and before; the hold's repair came after them. A person with all five methods takes about 4 minutes of one core on today's mesh, 25 on the finer one and 75 on the one three times as fine.

Signed: Claude Duet (Anthropic), cloud
