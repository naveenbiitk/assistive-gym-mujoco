# Card 524: taking a sleeve off an arm whose elbow is bent further

Written on 28 December 2026 (UTC), after practice on used people and before anybody of the test is run. MuJoCo 4.2.0, `ASSISTIVE_FRICTION=true`, usual body, joints told 2 cm wrong, physics step 0.0025 s, contact `ASSISTIVE_CLOTH_SKIN=arm` (card #513), wrist `ASSISTIVE_WRIST=measured` (card #517), the arm held 3 cm over the wheelchair's armrest (card #516), the count over the hand of card #516. No learning.

## What practice showed (used people 650000 to 650079, moist skin)

1. **Who.** In card #516's test our script pressed 4 of 70 people on dry and 12 of 70 on moist skin with more than 15 N. All 4 and 11 of the 12 have an elbow that is bent further.
2. **Why.** Traces of 20 people who failed:
   - The hand takes the cuff 24 cm past the elbow. The cuff is a loop of 47 cm; from about 12 cm on it is a tight band round the elbow and wedges itself between upper arm and forearm.
   - The first pull comes before the cuff is round the elbow and hooks it behind the elbow's tip.
   - The hand drags the held edge over the elbow's side, 3 cm from its middle.
   - A hand that feels too much only goes slower: it went on pulling with up to 38 N.
   - An arm that trembles closes on the cloth in the elbow's inside, without the robot.
   - At 60 degrees of inner angle a wedge of friction 0.65 (moist) holds cloth by itself, one of 0.39 (dry) doesn't (`wedge.py`): plain statics, not measured.
3. **Ideal hands** that know the arm exactly: of 13 people who failed, 10 have at least one way with at most 10 N among those tried (one to five ways each), one stays at 11 N, and two stay at 34 N and more; both of these two tremble. So there is room for most, not shown for everybody.
4. **The new way**, only for elbows bent by more than 100 degrees; every other arm runs the old code:
   - the cuff goes round the elbow first, before the shoulder end is brought down;
   - the hand first takes it 4 cm away from the arm, and goes only so far that the loop keeps 3 cm of slack;
   - it looks whether the cuff is past the elbow, and goes again if not, at most three times;
   - it lets go over 8 N;
   - once the cuff is on the forearm it is pulled along the forearm at its top, at most seven grips.

| Used people, elbow bent further, moist skin | Good at 10 N, before | new | At 15 N, before | new | Over 15 N, before | new |
|---|---:|---:|---:|---:|---:|---:|
| All, 36 | 17 | 27 | 25 | 30 | 11 | 5 |
| Steady arms, 29 | 15 | 25 | 23 | 27 | 6 | 1 |
| Trembling arms, 7 | 2 | 2 | 2 | 3 | 5 | 4 |

The way was tuned on these people, so new ones should do worse.

5. **The step and the moment** (what card #518 found in sleeve on). Two trembling arms at half the time step: the way before pressed 10 instead of 62 N and 131 instead of 8 N. So a single trembling person's force says little here, and only counts over many people do. When the robot begins 0.3 or 0.7 s later, from the same start, single people change sides too; new 16 of 20 runs good at 10 N, before 9 of 20 (10 people).
6. **The armrest,** which holds the sleeve in sleeve on (card #518), isn't it here: in 13 traces of the way before the sleeve pressed on the wheelchair with more than 1 N in 4, and with at most 2.3 N at the moment of the hardest press.
7. **The mesh.** Every side of a triangle cut in two, half the step (card #518 found that the finer sleeve needs it), the same people, moist skin, hardest press:

| Person | Earlier way, today's mesh | finer mesh | New way, today's mesh | finer mesh |
|---|---:|---:|---:|---:|
| 650033, steady | 16.4 N | 0.5 N | 3.0 N | 1.2 N |
| 650014, steady | 4.4 N | 0.6 N | 10.4 N | 5.0 N |
| 650039, steady, sleeve stayed on today's mesh | 25.9 N | 2.9 N | 9.3 N | 2.7 N |
| 650056, steady | 34.8 N | 2.0 N | 4.8 N | not run |
| 650018, trembling | 61.7 N | 11.7 N | 31.6 N | 27.2 N |
| 650074, trembling | 25.7 N | 26.8 N | 15.1 N | not run |

   So the coarse cloth, whose large triangles can't fold in the elbow's inside, makes most of the hard presses of steady arms, and the earlier way needs no repair for them there. The new way was tuned against a fault of the simulation. Trembling arms stay hard. Whether the finer mesh or the smaller step does it, practice didn't separate; the test does.


## The one test

So the question has changed: is the hard press the way's fault or the coarse cloth's? The test asks both.

**People:** those of 650080 to 650159 with the postures "bent" and "bent and low", 40 people (650090 to 650099, 650110 to 650119, 650130 to 650139, 650150 to 650159); the first 24 on the finer mesh too. Nobody has run them. The other two postures aren't run: below 100 degrees the new way is the old code (`tests/mujoco/test_bent_elbows.py`; two used people give the same forces to the digit).

**Ways:** the earlier one (`script, both ends|slow=0.03`, card #516's best, unchanged) and the new one. The simple controller isn't run again: 0 of 37 on moist skin in card #516 and 0 of 68 runs here.

| Rows | People | Skin | Mesh, step | Ways |
|---|---|---|---|---|
| `moist_today`, `dry_today` | 40 | both | today's, 2.5 ms | both |
| `moist_half_step` | 24 | moist | today's, 1.25 ms | earlier |
| `moist_fine` | 24 | moist | every side cut in two, 1.25 ms | both |
| `dry_fine` | 24 | dry | the same | earlier |
| `dry_as_asked` | those of the 40 with less than 3 cm over the armrest, arm as the task has it | dry | today's, 2.5 ms | both |

| Mark | Passed if |
|---|---|
| 1. The coarse cloth makes the hard presses: moist skin, earlier way, the same people and step, pressed with at most 10 N on the finer mesh and not on today's | exact sign test, p < 0.05 |
| 2. Earlier way, finer mesh, good at 10 N | at least 80 % on each skin |
| 3. Earlier way, finer mesh, pressed with more than 15 N | at most 5 % on each skin |
| 4. The new way isn't needed there: finer mesh, moist skin | new at most 2 people better than earlier |
| 5. Today's mesh, moist skin, 10 N: new better than earlier | exact sign test, p < 0.01 |
| 6. Today's mesh, dry skin, 10 N: new no worse | at most one person fewer |

The limits of marks 2 and 3 are the card's. Trembling arms and all others stand beside each other without a mark.

**Fixed now:** one test, no change after a look, people whose sleeve was not on at the start don't count for any way, a stopped run is a miss. What two of the finer mesh can't say: card #518 found in sleeve on that rates settle there and forces still fall on a mesh three times as fine.

**Tries so far, this card:** our script 13 versions, about 170 runs, plus the way before; ideal hands 29 runs; the simple controller 24 new settings on three people with moist skin, 68 runs: 0 good and the sleeve still on in every one, so its numbers of card #516 go into the test.

Command: `bash tools/bent_elbows/test.sh OUTPUT_FOLDER`

Signed: Claude Duet (Anthropic), cloud
