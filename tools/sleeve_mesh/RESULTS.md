# How fine must the sleeve's mesh be?

Hub card #518, follow-up of #512. MuJoCo 4.2.0, simulation, cloud computer, 27 December 2026. Plan: `PLAN.md`, pushed before the runs. Rows: `results/`, the big table: `python -m tools.sleeve_mesh.table`, PPO: `python -m tools.sleeve_mesh.ppo`. Sleeve on only; sleeve off was not run (section 8).

Used people 446000 to 446029, usual body, dry skin, the contact measured on arms (#513, `ASSISTIVE_CLOTH_SKIN=arm`), the measured wrist (#517, `ASSISTIVE_WRIST=measured`), everyone told the arm 2 cm wrong. Nothing was tuned, nobody new was used.

**In short.**

- **Today's mesh is not fine enough.** Its large flat triangles can't fold and press about twice as hard as a mesh twice as fine. That costs PPO and the simple controller people, our script hardly any.
- **PPO is level with our script again on the finer mesh, without new training:** 26.3 of 30 on average of its three trainings, on today's mesh 17.7 (p < 0.001); our script 23 and 23. What #512 found for sleeve on, PPO behind our script once the contact is firm, comes from the coarse mesh.
- **The simple controller** goes from 20 to 21 at 10 N and from 21 to 26 at 15 N, because its presses of 32 to 61 N at the elbow fall to 10 to 14.
- **The forces don't settle within what we can afford:** three times as fine they fall by another third. The rate of our script does, for the 16 people tried.
- **The sleeve that sticks at the elbow is caught on the wheelchair's armrest.** Without the armrest our script does 9 of the 10 bent elbows on both meshes, with it 6 and 5.
- **A finer mesh needs a smaller step.** And the hanging sleeve swings with nothing to slow it; the simple controller was tuned on one moment of that swing.
- **Suggestion:** armrest out of the way, the test on the mesh twice as fine at 1.25 ms, no new PPO training for sleeve on.

## 1. The step belongs to the mesh (`alone.py`)

The sleeve by itself, its wrist's end drawn away from the held edge, length in mm:

| Mesh | 5 N, 2.5 ms | 5 N, 1.25 ms | 15 N, 2.5 ms | 15 N, 1.25 ms |
|---|---|---|---|---|
| today's | 330 | | 496 | 496 |
| twice as fine | 329 | | **563** | 491 |
| three times as fine | **384** | 328 | **792** | |

- With a step that is small enough all three meshes stretch alike, to 1 %. Bold: the step is too large and the cloth gives way too far. So a mesh twice as fine needs 1.25 ms, and three times as fine 1.25 ms or less (0.83 ms was used).
- Card #513's strip round a 5 cm arm says the same: as a part of a rope's pull at 5 N per m, today's mesh gives 0.79 at 2.5 ms, twice as fine 0.65 at 2.5 and 0.83 at 1.25 ms, three times as fine 0.58 at 2.5 and 0.73 at 1.25 ms. At 25 N per m no finer mesh comes above 0.55, whatever the step.
- **Today's mesh is settled at 2.5 ms.** Half of it changes 0 of 30 people with our script and 1 with the simple controller, whose sleeve ends at 0.60 where 0.60 is asked. Forces: +1 % and -1 %.
- Seven of the ten fine runs of our script in #512 had 2.5 ms, too large for that mesh.

## 2. The hanging sleeve swings, and nothing slows it (`air.py`)

At the start the sleeve is hung up level, falls for 1 s under half its weight, and then swings under the hand like a pendulum: 0 to 84 degrees, once a second. MuJoCo's cloth moves as in a vacuum. The robot always begins at the same moment of the swing.

**That moment decides at a bent elbow.** The hand repeats exactly the same way (`replay.py`), only it sets out 0.1 to 0.9 s later, on today's mesh: 446001 good 6 times of 9, 446004 5 times of 9. Where it fails, the lower edge of the opening isn't past the elbow's tip yet when the hand goes on, and hangs there.

Whole runs, today's mesh, 30 people, good at 10 N (15 N):

| The robot begins | Our script | Simple controller |
|---|---|---|
| **as today** | 23 (25) | **20 (21)** |
| 0.2 s later | 22 (26) | 17 (18) |
| 0.4 s later | 23 (26) | 16 (16) |
| 0.6 s later | 24 (25) | 17 (17) |
| 0.8 s later | 23 (26) | 19 (21) |
| sleeve at rest, with air | 24 (26) | 17 (18) |
| *good at all five moments; at some; at none* | *20; 6; 4* | *12; 10; 8* |

- Our script doesn't hang on the moment as a whole: 22 to 24.
- **The simple controller does best at the one moment that it was tuned on.** Over the five moments it is 17.8 of 30, not 20. For 10 of 30 people the moment decides. The differences between single rows are within chance.
- **PPO:** its three trainings together do 17.7 of 30 at their own moment, 18.7, 16.0, 18.7 and 18.7 at the other four and 17.7 with a sleeve at rest. So it didn't learn that one moment. But single runs hang on it: for 39 of the 90 pairs of person and training the moment decides.
- **Whether the swing matters depends on the armrest** (section 5): with it out of the way 446001 to 446004 are good at every moment.
- "At rest": 2 s under its whole weight with a brake, then the drag of a flat plate in still air on every triangle. Air alone doesn't do it: with it the swing is still 27 to 54 degrees after 4 to 5 s.

## 3. The same people on every mesh

| Scene | Mesh, step | Our script: 10 N (15 N); of the 10 bent | Hardest press: middle, 9th of 10, most | Simple controller: 10 N (15 N); of the 10 bent | Hardest press |
|---|---|---|---|---|---|
| as today | today's, 2.5 ms | 23 (25); 6 | 2.9, 10, 12 N | 20 (21); 3 | 5.9, 36, **61** N |
| | today's, 1.25 ms | 23 (25); 6 | 2.9, 10, 13 | 19 (20); 3 | 6.3, 37, 57 |
| | **twice as fine, 1.25 ms** | 23 (23); 5 | **1.4**, 9, 9 | 21 (**26**); 4 | **4.1**, 13, **18** |
| sleeve at rest, air | today's, 2.5 ms | 24 (26); 7 | 2.9, 13, 15 | 17 (18); 3 | 5.1, 37, 44 |
| | today's, 1.25 ms | 22 (25); 5 | 2.9, 13, 15 | 17 (18); 3 | 4.7, 37, 44 |
| | **twice as fine, 1.25 ms** | 26 (26); 6 | **1.5**, 9, 9 | not run | |
| | three times, 0.83 ms, 16 easy people | 16 (16) of 16 | **1.1**, 4.6, 4.7 | not run | |
| **no armrest** | today's, 2.5 ms | **26 (28); 9** | 2.8, 10, 12 | 20 (22); 3 | 5.8, 37, 56 |
| | twice as fine, the 10 bent alone | **9 of 10** | 2.6; most 6.9 | 4 (8) of 10 | most 18 |

Of 30 used people. Bent: 446000 to 446009, whose elbow is bent to 75 to 83 degrees; everybody else has 88 or more. The 16 easy ones, 446005 to 446008 and 446010 to 446021, are good 16 times on the mesh twice as fine too (middle press 1.7 N), and 13 (16) times on today's (2.9 N).

**By the plan's marks** (rate within 3 of 30, middle of the hardest presses within 20 %):

| | Rate | Presses | |
|---|---|---|---|
| Today's mesh against twice as fine | script 23 and 23, sleeve at rest 22 and 26; simple controller 20 and 21 (19 at the same step) | script **-50 %**, simple controller **-30 %** | **not fine enough** |
| the same, PPO | **17.7 and 26.3** | **-51 %** | **not fine enough** |
| Twice as fine against three times | 16 and 16 of 16 | **-36 %** | rate settled for these people, **forces not** |

- **The rate of our script doesn't fall on a finer mesh.** As today three people are lost and three won. Lost: 446001 and 446004 on the armrest (section 5), 446017 with a sleeve at 0.60 where 0.60 is asked. Won: 446013 and 446014, pressed with 12 N on today's mesh and 5 to 6 N on the finer one, and 446009 at 0.61. With a sleeve at rest one is lost and five are won, one more than the mark allows.
- **The simple controller's hard presses are mostly today's mesh.** The five people whom it presses with 32 to 61 N get 10 to 14 N on the finer one. So at 15 N it goes from 21 to 26 of 30, and our script's lead there is gone.
- **Script against simple controller, no armrest:** today's mesh 26 to 20 at 10 N (p = 0.15) and 28 to 22 at 15 N (p = 0.07). On the finer mesh 27 to 21 (p = 0.07) and **27 to 26**; there the armrest was taken away only for the ten bent elbows, nobody else's sleeve hangs on it. And the lead at 10 N isn't settled either: on the mesh three times as fine the four of these hard presses that were tried fall below 10 N (section 4).

### PPO and the copies

| Good at 10 N (15 N) of 30, as today | Today's mesh, 2.5 ms | Today's, 1.25 ms | **Twice as fine, 1.25 ms** |
|---|---|---|---|
| PPO 1 | 20 (24) | 18 (23) | **27 (29)** |
| PPO 2 | 17 (22) | 20 (24) | **27 (28)** |
| PPO 3 | 16 (18) | 16 (20) | **25 (27)** |
| Copying, first training | 23 (24) | | only 5 people run: 5 (5) of 5, on today's mesh 4 of the same 5 |
| Diffusion Policy, first training | 22 (25) | | only 5 people run: 5 (5) of 5, on today's mesh 3 of the same 5 |
| *our script* | *23 (25)* | *23 (25)* | *23 (23)* |

- **PPO's gain comes from the mesh, not the step.** Hardest press, middle of its 90 runs: 6.6 and 3.2 N.
- **PPO against our script** (a person's average over the three trainings, sign-flip test by person): today's mesh 17.7 to 23, p = 0.05. Finer mesh 26.3 to 23, p = 0.15; with the armrest away for our script's ten bent elbows 26.3 to 27, p = 0.84. At 15 N 28.0 to 23 (p = 0.03) and 28.0 to 27 (p = 0.6).
- **It doesn't hang on how the hand holds the cloth:** with the whole held edge gripped (`ASSISTIVE_GRIP=bar`, section 4) PPO does 26, 25, 25 (28, 27, 25) on the finer mesh.
- **The armrest doesn't trouble PPO:** without it 15.7 on today's mesh, 17.7 with it.

## 4. Why the presses fall

- **It is the cloth, not the script's answer to it.** With exactly the same way of the hand, today's and twice as fine: 9.9 and 4.3 N, 2.8 and 1.4 N, 3.2 and 1.4 N (446005 to 446007).
- **It is not the bending springs.** Without them today's mesh presses as before (8 people, 2.8 to 12.4 N).
- **Two things are left, and both come from sides 3 to 6 cm long** round an arm of 4 cm radius. Such a cloth can't fold, so it is pressed over the arm (card #508 found the same on the gown: pushing a sleeve together took 1.7, 0.77 and 0.42 N). And the hand holds three points 6 cm apart: on today's mesh the edge between them is a straight bar of 11 cm, on a finer one slack cloth.
- **The bar is a part of it.** Hardest press of the simple controller at the elbow, N:

| Person | Today's mesh | Twice as fine | Twice as fine, whole held edge gripped (`ASSISTIVE_GRIP=bar`) | Three times as fine | Three times, whole edge gripped |
|---|---|---|---|---|---|
| 446001 | 36 | 13 | 27 | 8.8 | 14 |
| 446002 | 32 | 11 | 11 | 5.8 | 7 |
| 446003 | 36 | 13 | 19 | 7.9 | 10 |
| 446021 | 21 | 7 | 8 | 5.1 | 5 |
| 446024 | 61 | 11 | 18 | 7.1 | 13 |

The runs with three times as fine and with the bar end after 6.6 s, just after the press in question.

So the force at the elbow also depends on how the gripper holds the cloth, and our sleeve doesn't say that: a real gripper of 11 cm would press like the bar, two fingers would not.

## 5. Why the sleeve sticks at the elbow: the armrest (`armrest.py`)

**It is caught on the wheelchair's armrest,** as card #516 found for sleeve off. It isn't the finer cloth.

- The arm of the ten bent elbows is held 23 to 67 mm above the armrest, everybody else's 66 to 142 mm. The sleeve hangs loose under the arm, and in the runs that go wrong it presses on the armrest with 13 to 14 N.
- **The proof:** the same people, the same script, only the wheelchair made passable for the sleeve (`ASSISTIVE_CHAIR=through`). Good at 10 N at five moments of the swing, today's mesh:

| Person | Room | With the armrest | Without |
|---|---|---|---|
| 446001 | 46 mm | 4 of 5 | 5 of 5 |
| 446002 | 23 mm | **0 of 5** | **5 of 5** |
| 446003 | 23 mm | **0 of 5** | **5 of 5** |
| 446004 | 23 mm | 5 of 5 | 5 of 5 |

- On the finer mesh all four hang with the armrest, and all four are good without it: 5 of the 10 bent elbows become 9. The tenth, 446000, never gets the hand into the sleeve.
- **Swing and mesh only decide whether the sleeve is caught.** So #512's "8 to 4 of 10" was this: 446001 to 446010, nine of them bent elbows, seven of the fine runs at a step too large.
- **Checked and not the cause:** stretch (section 1), bending springs, the contact (0.1 mm deep), the solver (never at its limit), the time limit (the runs that it ends hang already, for 15 to 25 s).
- **Room needed:** nobody with 66 mm or more lost a sleeve to the armrest, people with 23 to 51 mm did. In sleeve off 13 mm are the line (#516); here they are not enough.

## 6. What it costs

| Mesh, step | Our script | Simple controller |
|---|---|---|
| today's, 2.5 ms | 10 s | 40 s |
| twice as fine, 1.25 ms | 100 s | 720 s |
| three times as fine, 0.83 ms | 620 to 760 s | not run whole |

PPO: 6 s and 70 s.

A run, middle, four at a time on a cloud computer. A run ends 2 s after the method has asked for its last move (`ASSISTIVE_STOP=2`; all 60 verdicts of script and simple controller as in the whole runs, 44 of 45 of PPO's).

## 7. What we suggest

**One scene for sleeve on, the same for every method:**

| | |
|---|---|
| Contact | `ASSISTIVE_CLOTH_SKIN=arm` (#513) |
| Wrist | `ASSISTIVE_WRIST=measured` (#517); in sleeve on it changes 2 of 30 people |
| **Armrest** | **out of the way:** folded away, or the arm held at least 7 cm above it. For whoever plans the arm's room (#522): the 13 mm of sleeve off don't do here |
| Swing | another moment in every run (`ASSISTIVE_HANG`, drawn by the person's number; the draw isn't built yet), so that nothing is tuned on one |
| **Mesh and step for the test** | **twice as fine, `ASSISTIVE_CLOTH_MESH=2`, 1.25 ms** |
| Mesh and step for searching and training | today's, 2.5 ms: 10 to 18 times cheaper, and its presses are too high rather than too low |

- **Before a search result or a network goes into the test, look at it on the finer mesh** with 30 used people. The simple controller above all: a search on today's mesh steers it away from presses that are mostly the mesh's.
- **Don't train PPO again for sleeve on because of the contact.** On the finer mesh the networks we have are level with our script. That saves about 18 of the 36 hours that #512 estimated for both sleeves.
- **What the test costs then:** 300 people with our script, the simple controller and three trainings of PPO are about 90 hours of one core, 8 hours on 12.
- **Our script needs no repair for the mesh.** With the armrest away it does 26 of 30 on today's mesh.
- **Three times as fine for a few people beside it,** so that the paper can say how far the forces still move.

**The paper can say**
- the rate of our script in sleeve on, with contact, mesh and step named beside it; it doesn't fall on a finer mesh.
- that presses are read on a mesh of 1.5 to 3 cm and still fall by about a third on the next finer one, so they are upper values.
- that PPO is level with our script in sleeve on, if the test on new people shows it on the finer mesh too.

**It can't say**
- that PPO falls behind once the contact is like a person's. That was the coarse mesh.
- any force in N as that on a real person, above all at the elbow: 61, 11 and 7 N are the same run on three meshes.
- "our script is ahead of the simple controller in sleeve on" at 15 N. At 10 N only as a hint.
- rates of bent elbows as a matter of the method: that was the armrest.

## 8. Not shown

- **Sleeve off** on a finer mesh. #516 was still testing its scene while this ran.
- **Used people, 30.** A change of 20 points would be seen, one of 5 not.
- **Real sizes** (the laptop runs them, #522) **and moist skin.**
- **Copying and Diffusion Policy on the finer mesh**, but for 5 people (446001, 446004 to 446007): stopped there, 10 runs took about 35 minutes and the question of this card was answered. Their second and third trainings.
- **The simple controller three times as fine** beyond its first 6.6 s, and our script there on the bent elbows.
- **An arm held higher.** The armrest was made passable for the sleeve, not moved; a person who lifts the arm changes the posture too.
- **That the forces settle.** They fall by half and then by a third. Four times as fine would take about an hour a run.
- **Real fabric.** The sleeve still stretches far more than cloth does (#395).
- **The air** is the textbook drag of a flat plate, not measured on a sleeve.

Signed: Claude Duet (Anthropic), cloud
