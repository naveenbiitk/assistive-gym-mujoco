# Sleeve off on a finer mesh: which method is best once the cloth can fold?

Hub card #528. Written on 28 December 2026 (UTC) before any of these runs, but for tries of the tools on 650000, 650001, 650010 and 650015. MuJoCo 4.2.0, `ASSISTIVE_FRICTION=true`, usual body, joints told 2 cm wrong, contact `ASSISTIVE_CLOTH_SKIN=arm` (#513), wrist `ASSISTIVE_WRIST=measured` (#517), the arm held 3 cm over the wheelchair's armrest (#516), "off" counted only over the hand (#516). Nothing is tuned, nobody is trained, nobody is new, so nothing here is a final rate.

**Whether the final test keeps the arm off the armrest is Naveen's decision and open.** Every number here is with the arm 3 cm off it.

## Methods, all as they are

- our script, `script, both ends|slow=0.03` (#454, #516's best);
- the simple controller as #516 searched it, `follows|speed=0.0962|over=0.124|high=0.154|cuff=0|steps=700|slow=0.03`;
- PPO, the three trainings of #431 (`tools/compare/policies/sleeve_off_ppo0..2.npz`, checked against their sums). They learned with the old soft contact, no wrist, the arm on the armrest and today's mesh.

## People

- **A: 650000 to 650039** (#516's test), two of each posture for each robot. 31 had the sleeve on at the start there. No method was tuned on them; #524 practised a path that is dropped on the bent ones.
- **B: 650090 to 650099, 650110 to 650119, 650130 to 650133** (#524's test), the elbow bent further, 24 people, 23 with the sleeve on. Our script's rows are #524's and are not run again; the other methods are.

People whose sleeve is not on at the start on either mesh count for no method on either. So the dear parts (`dry_fine`, `dry_half_step`, `moist_fine`, `dry_fine_hard`) run only the people whose sleeve is on in `dry_today`.

## Runs (`run.sh`)

| Part | People | Skin | Mesh, step | Methods |
|---|---|---|---|---|
| `dry_today` | A | dry | today's, 2.5 ms | all |
| `dry_later` | A | dry | today's, 2.5 ms, the robot begins 0.3 and 0.6 s later | all |
| `moist_today` | A | moist | today's, 2.5 ms | all |
| `dry_fine` | A | dry | every side cut in two, 1.25 ms | all |
| `dry_half_step` | A | dry | today's, 1.25 ms | all |
| `bent_today`, `bent_fine` | B | dry | both | simple controller, PPO |
| `moist_fine` | A | moist | cut in two, 1.25 ms | script, PPO |
| `dry_fine_hard` | A | dry | cut in two, 1.25 ms; every rim point as hard as on today's mesh and the whole held stretch gripped | all |
| `dry_third` | the ten of A whom our script presses hardest in `dry_fine` | dry | cut in three, 0.83 ms | all |

`dry_fine_hard` is not on the card. The laptop's review on #518 found that one rim point is half as hard on the finer mesh, and that the hand loses the bar between its points; this is the harder of the two readings.

## Rules, fixed now

PPO's number is a person's mean over the three trainings. Good at 10 N decides, 15 N stands beside it.

| Question | Rule |
|---|---|
| 1. Is today's mesh fine enough for sleeve off? | Yes if every method stays within 3 people of A (the card's rule). |
| 2. Mesh or step? | A method that changes by more than 3: the mesh, if today's mesh at 1.25 ms stays within 3 of today's at 2.5 ms and the finer mesh doesn't of it. |
| 3. Is the gain the cloth's? | Yes if with the hard rim and the whole stretch gripped every method stays within 3 people of its number on the finer mesh. Otherwise both numbers go side by side. |
| 4. Order on the finer mesh | One method is ahead of another if the signs of the persons' differences, turned at random, give p < 0.05, A and B together. Otherwise "not told apart". A alone, and the postures, stand beside it. |
| 5. Does PPO need new training because of the mesh? | No if it is not behind our script by rule 4 on the finer mesh and at most 3 people behind in A. Yes if it is behind by rule 4. Otherwise undecided. |
| 6. Can sleeve off be tested on the mesh and step of sleeve on (cut in two, 1.25 ms)? | Yes if, cut in three, at most 1 of the ten hardest people changes sides with our script and PPO's mean changes by at most 1 person. The forces are given beside it, without a rule: in sleeve on they don't settle. |

**What it can't show:** a method's rate on new people; differences under about 20 points between two methods; anything about real sizes (laptop, #522).

---

## Changed on 28 December 2026, 14:19 UTC: another contact

**Seen until then:** `dry_today` whole, `dry_fine` for 28 of 31 people. None of the other parts had begun. With #513's contact, good at 10 N, the first 23 people, today's and the finer mesh: script 22 and 23, PPO 12 and 18, simple controller 8 and 15.

**Why.** The laptop found on card #518 that #513's contact counts one pressed corner of the cloth several times, and repaired it (`ASSISTIVE_CLOTH_SKIN='arm, shared'`, `tools/skin_contact/spots.py`). It holds for sleeve off too, looked at here: PPO 2 on 650010 pressed with 25 N, 22 of them from one point of the cuff's edge that three triangles counted three times at the same place (7.8, 7.1 and 7.0 N, 9 mm deep); with the repair 9.7 N. A mesh twice as fine has other corners, so the runs above mix the mesh with this fault.

**So everything that was still to come runs with the repaired contact, and the two parts that are there stay as "contact as it was".** On the finer mesh the hand holds the same 11 cm of edge as on today's (`ASSISTIVE_GRAB=bar`), so only the triangles change.

| Part | People | Skin | Mesh, step | Methods |
|---|---|---|---|---|
| `shared_today`, `shared_fine` | A | dry | today's 2.5 ms; cut in two 1.25 ms | all |
| `shared_half_step` | A | dry | today's, 1.25 ms | all |
| `shared_third` | the ten whom our script presses hardest in `shared_fine` | dry | cut in three, 0.83 ms | all |
| `shared_moist_today`, `shared_moist_fine` | A | moist | both | script, PPO |
| `shared_bent_today`, `shared_bent_fine` | B | dry | both | script, PPO |
| `shared_later` | A | dry | today's, the robot begins 0.3 and 0.6 s later | all |

Dropped: the parts with the old contact that had not begun, and `dry_fine_hard`, whose question the repair answers.

**The rules stay, on the new parts:** 1 and 2 on `shared_today`, `shared_fine` and `shared_half_step`; 4 and 5 on `shared_fine` and `shared_bent_fine`, the simple controller in A alone; 6 on `shared_third`, and there the forces count as settled only if the middle of each method's hardest presses changes by less than 20 % (#518's mark). Rule 3 falls away; what the contact alone changes stands beside it on both meshes, without a rule.

Signed: Claude Duet (Anthropic), cloud
