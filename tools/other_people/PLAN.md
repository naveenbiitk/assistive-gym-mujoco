# Other kinds of people with the repaired cloth scripts: plan and marks

Hub card #396. Written and pushed before anybody of the test was opened. MuJoCo 4.2.0, simulation, true friction (`ASSISTIVE_FRICTION=true`), cloud.

**Question.** The scripts of five cloth tasks were repaired on usual people. Do they still work when one thing about the person changes?

**The scripts are not changed.** They are those of the common command (card #389, commit e1be4ce): sleeve on #385, sleeve off #354, bib #331, blanket #384, towel #388. Every robot takes the person to be 2 cm from where the person is. The common command does not do that for sleeve off; here it is added, as in card #390.

**Physics of every rate here**

| Task | Body | Cloth, kg per square metre | Friction | Judged |
|---|---|---:|---:|---|
| Sleeve on | tubes | as in the scene | 0.39 | in the robot's hand (the loose sleeve slides off afterwards, #397) |
| Sleeve off | tubes | as in the scene | 0.39 | the whole sleeve off |
| Bib | real legs | 0.42 | 0.45 | after letting go |
| Blanket | real legs | 0.32 | 0.45, on the mattress 1.0 | after letting go |
| Towel | real legs | 0.45 | 0.45, on the mattress 1.0 | after letting go |

The sleeve stretches far more easily than real fabric (#395), so the sleeve rates do not hold for real sleeves. **Good** is each task's own rule with at most 10 N on the person; for the blanket the count with its own 20 N stands beside it.

**People.** 516000 to 516059: 60 in every group. Each person is in every group, with the same robot, posture and measuring error, and one change:

| Group | Tasks | What is changed |
|---|---|---|
| usual | all | nothing. For the sleeves: a healthy arm, the usual size |
| weak arm | sleeves | holds its pose with a quarter of the strength |
| limited movement | sleeves | half the range in every joint of the arm |
| tremor, strong tremor | sleeves | every joint shakes, up to 10 or 20 degrees either way |
| sudden movement | sleeves | once, at a random moment while the robot works: elbow 20 and shoulder 12 degrees in 0.3 s, held 0.4 s, and back; the wrist goes 11 cm |
| 1.3 and 1.6 times thicker | all | trunk and limbs |
| on the front | blanket, towel | the same person turned over, legs straight, arms beside the body, head turned to one side |
| tall, short | blanket, towel | 1.11 and 0.89 times the usual height |
| head not still | bib | nods, tilts and turns the head all the time, up to 12, 8 and 30 degrees either way, once in 3 to 5 s; the robots know the head only as it was at the start |

Sleeves: five robots in turn, for sleeve off also four postures of the arm in turn. Towel: chest, middle and lower legs for everybody, so 180 runs a group. Sleeve off counts a person when the sleeve was on at the start in both groups. A stopped run or no starting posture is a miss. 2,640 runs, once.

**Practice** (used people, 7 to 20 a group, `results/practice_*.csv`, 538 runs). Nothing was tuned on them. One thing was changed after a first look: the head moved half as far at first and the bib did not notice; now it moves further. Thick bodies lose most: sleeve on 7 of 15 and 1 of 15 against 12 of 15, blanket 8 of 14 and 1 of 14 against 12 of 14.

**Marks.** A script *holds* for a group when at least 80 % are good and it costs at most 10 points against the usual people.

1. The comparison is sound: usual people at least 80 % good in both sleeve tasks and the blanket, at least 85 % with the towel, at least 90 % with the bib.
2. Arms that are weak, stiff, trembling or make one sudden movement: the script holds in all eight (four kinds, sleeve on and sleeve off).
3. Lying on the front, tall, short: it holds in all six (blanket and towel).
4. Bib: it holds for the 1.3 times thicker person and for the head that is not still.
5. Why thick arms fail, sleeve on: it is the arm's thickest radius and not the group. Over all groups, people under 5 cm at least 75 % good, people from 5 cm on at most 35 %.

Strong tremor and 1.6 times thicker are the hard ends; they are reported and have no mark. With 60 people a loss of 10 points is about the smallest that can be told from chance. A missed mark stays missed; nothing is run again after the test.

Then: the three groups that lose most, with the cause from one traced run each. Repairs are separate cards.

Signed: Claude Duet (Anthropic), cloud
