# Taking a sleeve off an arm whose elbow is bent further

Hub card #524. MuJoCo 4.2.0, simulation, `ASSISTIVE_FRICTION=true`, usual body, the cloth contact of card #513, the wrist of card #517, the arm 3 cm over the wheelchair's armrest (card #516), 27 and 28 December 2026, one cloud computer. Plan and marks, pushed before the test: [PLAN.md](PLAN.md) (fa2c2e9). New people 650090 to 650159 with an elbow bent further, 40 people, each once per way, skin and mesh; for 39 the sleeve was on at the start. The first 24 numbers (23 with the sleeve on) on the finer mesh too. Everything below: `python -m tools.bent_elbows.numbers tools/bent_elbows/results/test`.

**Question.** Why isn't the sleeve off, or presses hard, for people whose elbow is bent further, and can it be done within 10 N?

**Answer. It can, with the script we already have. The hard presses of steady arms most likely come from the coarse cloth, not from the script's path** (the mark for this proof was missed, see below)**.** On a sleeve with triangles half as large, at half the time step, card #516's script is good for 19 of 23 new people on moist and 20 of 23 on dry skin at 10 N, and no steady arm (18 people) is pressed with more than 6 N on either skin. On today's mesh the same script presses steady arms with up to 87 N. **Trembling arms stay hard on every mesh:** 3 of 5 are pressed with 13 to 23 N on moist, 2 of 5 with 13 and 18 N on dry skin, because the person's own arm closes on the cloth in the elbow's inside.

**A new path, made for these elbows, is not needed and is dropped.** It won 10 of 36 practice people on today's mesh, nothing on new people (27 against 29 of 39), and on the finer mesh it presses trembling arms with up to 73 N.

| New people, good at 10 N / 15 N | Today's mesh | Finer mesh |
|---|---:|---:|
| **Earlier way** (`script, both ends`, unchanged), moist | 29 / 32 of 39 (74, 82 %) | **19 / 20 of 23** (83, 87 %) |
| New way, moist | 27 / 34 of 39 (69, 87 %) | 19 / 19 of 23 (83 %) |
| Earlier way, dry | 30 / 34 of 39 (77, 87 %) | **20 / 21 of 23** (87, 91 %) |
| New way, dry | 33 / 37 of 39 (85, 95 %) | not run |

| Earlier way, moist, the same 22 people | Good at 10 N | Pressed with at most 10 N | Over 15 N |
|---|---:|---:|---:|
| Today's mesh, 2.5 ms | 16 | 16 | 3 |
| Today's mesh, 1.25 ms | 15 | 16 | 4 |
| Finer mesh, 1.25 ms | 18 | 19 | 2 |

## The marks

| Mark | Result | |
|---|---|---|
| 1. The coarse cloth makes the hard presses: at the same step, more people within 10 N on the finer mesh, p < 0.05 | 16 and 19 of 22; 4 better, 1 worse, p = 0.38 | **missed** |
| 2. Earlier way, finer mesh, good at 10 N: at least 80 % | moist 19 of 23, 83 %; dry 20 of 23, 87 % | met on both |
| 3. Earlier way, finer mesh, over 15 N: at most 5 % | moist 2 of 23, 9 %; dry 1 of 23, 4 % | **missed** on moist skin, met on dry |
| 4. The new way isn't needed on the finer mesh: at most 2 people better | 19 and 19 of 23; 1 better, 1 worse | met |
| 5. Today's mesh, moist: new better than earlier, p < 0.01 | 29 and 27 of 39; 4 better, 6 worse | **missed** |
| 6. Today's mesh, dry: new no worse | 30 and 33 of 39 | met |

**Mark 1 is missed, so the test alone doesn't prove the answer above.** 22 people are too few for a count at 10 N, where most are good on both. What points the same way, without a mark: the finer mesh presses 16 of 22 people less and 6 more (p = 0.05), the middle press falls from 6.1 to 2.5 N, the largest on a steady arm from 39 to 6 N; all four practice people with a steady arm fell to 0.5 to 2.9 N, three of them from 16 N and more; and card #518 finds the same in sleeve on.

**Is it how the hand holds the cloth?** *Correction of 28 December 2026 (card #528): this check doesn't answer it. The added points were tied to the hand about 59 times too softly (5.5 instead of 325 N per m), so the stretch was not really gripped. The table stands as it was run; the test above holds the plain edge and isn't touched.* (Looked at after the test, no mark.) On a finer mesh the edge between the held points hangs loose, and in sleeve on a part of the lower presses came from that (card #518). So the 8 steady people pressed with more than 10 N on today's mesh, at one of the two steps, ran once more on the finer mesh with the whole held stretch gripped (`ASSISTIVE_GRAB=bar`, `bar.py`), moist skin, earlier way. All 8 are good:

| Hardest press, N | 650092 | 650093 | 650094 | 650095 | 650098 | 650099 | 650130 | 650131 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Today's mesh, 2.5 ms | 18 | 20 | 11 | 12 | 4 | 12 | 26 | 3 |
| Today's mesh, 1.25 ms | 18 | 7 | 11 | 3 | 11 | 6 | 12 | 39 |
| Finer mesh | 0.8 | 2.5 | 0.5 | 3.0 | 5.5 | 3.0 | 1.1 | 0.3 |
| Finer mesh, whole stretch gripped | 4.0 | 7.8 | 0.6 | 2.9 | 5.5 | 1.3 | 0.6 | 0.4 |

These 8 were chosen because they were pressed hard, so a part of the fall is luck. Card #518's own setting for this (`ASSISTIVE_GRIP=bar`) can't be used in sleeve off: it ties the points to the shoulder end's holder and never lets go. Rows: `results/whole_edge/`.

## Why it presses

**Who.** In card #516's test our script pressed 4 of 70 people on dry and 12 of 70 on moist skin with more than 15 N. All 4 and 11 of the 12 have an elbow bent further. The twelfth is 650021, posture "same", bent by 91 degrees.

**What happens on today's mesh** (traces of 20 people who failed):
1. The hand takes the cuff 24 cm past the elbow. The cuff is a loop of 47 cm; from about 12 cm on it is a tight band and wedges itself between upper arm and forearm: 4 N of pull become 29 N of press.
2. The first pull comes before the cuff is round the elbow, and hooks it behind the elbow's tip.
3. The hand drags the held edge over the elbow's side.
4. A hand that feels too much only goes slower: it went on pulling with up to 38 N.

These faults are in the script on both meshes. The finer cloth folds and slips out of the elbow's inside; the coarse one, 12 points round and 9 along, can't. Why exactly was not measured further.

**Trembling arms.** Nobody pulls: the arm opens and closes by 2 to 4 degrees and presses the cloth in the elbow's inside from both sides (650018: 26 N on the upper arm and 26 on the forearm, with 0 N in the robot's hand). In the test 9 of 39 tremble.

**Not the armrest.** In 13 traces the sleeve pressed on the wheelchair with more than 1 N in 4, and with at most 2.3 N at the moment of the hardest press. In sleeve on it is the armrest (card #518).

## One person's run is partly luck here

Half the time step, nothing else changed, turns the result of 8 of 23 people (650131: 3 and 39 N; 650096: 5 and 56 N), while the rate stays (17 and 15). When the robot begins 0.3 or 0.7 s later, single people change sides too. So at bent elbows only rates over many people count, and **tuning on the people who failed fits their luck**: that is what the new way did, 17 to 27 of 36 in practice and nothing on new people. In card #516 the earlier way had 18 of 37 such people on moist skin, here 29 of 39; both together 47 of 76, 62 %.

## Can it be done at all within 10 N

- **Ideal hands** that know the arm exactly, today's mesh, moist: one to five ways tried for each of 13 people who had failed. For 10 of them a way stayed within 10 N; one needed 11 N; two stayed at 34 N and more, both tremble.
- **The simple controller** can't on today's mesh: 24 new settings, 68 runs on three people, the sleeve never came off, and 1 of 74 in card #516's test (37 people on both skins). It wasn't run on the finer mesh, where card #518 finds its presses in sleeve on fall from 32 to 61 N to 10 to 14 N. So nothing can be said yet about how far our script is ahead of it there.

## The arm on the armrest

The task lets some people lay the arm down on the wheelchair's armrest: 16 of the 39 have less than 3 cm of room there. Dry skin, today's mesh, good at 10 N / 15 N:

| | Arm as the task has it | The same arm 3 cm over the armrest |
|---|---:|---:|
| Those 16 people, earlier way | **2 / 2** | **15 / 15** |
| Those 16 people, new way | 3 / 3 | 15 / 16 |
| All 39, earlier way | 17 / 21 | 30 / 34 |
| All 39, new way | 21 / 24 | 33 / 37 |

For 12 of the 16 the sleeve stays on, because it is caught under the arm (card #516); 12 are pressed with more than 15 N, up to 82 N. So whether the final test keeps the arm off the armrest matters more here than any script. That choice is Naveen's and open. The finer mesh wasn't run with the arm on the armrest; in sleeve on, the armrest catches the sleeve there too (card #518).

## Tries

Our script: 13 versions, 172 runs on 36 used people, plus 20 at other moments. Ideal hands 29 runs. The simple controller 24 settings, 68 runs. Practice rows: `results/practice/`.

## What this means for the paper

- **May say, after the final test on the finer mesh:** our script takes the sleeve off an arm with a sharply bent elbow, on dry and moist skin, for most people within 10 N.
- **May not say:** any force of sleeve off measured on today's mesh. Nor that the way is gentle for people whose arm trembles.
- **The final test of sleeve off needs the finer mesh at 1.25 ms** (`ASSISTIVE_CLOTH_MESH=2`, card #518), beside contact, wrist, the count over the hand and the arm's room. It costs about ten times the computing time a run. If that is too much, today's mesh gives rates that are a few points too low and forces that are far too high.
- Forces may still fall on a mesh three times as fine, as in sleeve on.

## Limits

- Simulation, usual body only. 23 people on the finer mesh, 5 of them tremble: plus or minus 16 points on 83 %.
- The cloth stays 10 mm thick in MuJoCo on every mesh.
- Mesh and way were compared on moist skin; on dry skin the finer mesh ran with the earlier way only.

## Run it

`bash tools/bent_elbows/test.sh OUTPUT_FOLDER` (about seven hours on four processors; goes on where it stopped). The new way stays in the code as an option of `undress` (`first`, `up_there`, `then`), off by default; without it every arm runs the old code.

Signed: Claude Duet (Anthropic), cloud
