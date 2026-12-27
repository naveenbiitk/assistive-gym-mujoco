# PPO three times on the towel and the blanket, in the final test's bed: plan of the one test (card 448)

Pushed before the test ran.

**What is tested.** One recipe ([recipe.sh](recipe.sh)), three trainings a task, each from zero with other random numbers (seeds 11, 12, 13), 800,768 steps each. The **last** network of each training is tested. Nothing is chosen, and all three are reported. The files with their
SHA-256 are in [FILES.txt](FILES.txt).

| Practice, no chance tries, good at 10 N (15 N) | Training 11 | Training 12 | Training 13 |
|---|---:|---:|---:|
| Towel, 441000 to 441027, three places | 66 of 84 (69) | 64 of 84 (67) | 69 of 84 (72) |
| Blanket, 441000 to 441027 and 446000 to 446021 | 34 of 50 (40) | 39 of 50 (45) | 26 of 50 (40) |

**On whom.** People 670000 to 670099, whom no card has used, once. Towel: three places on each (300 runs a method). Blanket: one run each.

**Beside.** The same people in the same command and the same bed (`--scene final`): our script (`script, repaired`) and the simple controller after its long search (`follows, looks`, card 433). Every method is told the person 2 cm wrong and sees the cloth's edge 1 cm wrong. Usual body.

**In two parts.** The towel is tested as soon as its three trainings are done, the blanket when its own are. All marks stand here before the first of the two, and what the towel's test shows changes nothing in the blanket's trainings, which run by the fixed recipe. The
blanket's files and practice numbers are added here before its test.

**Good** is the task's own rule: covered for at least 90 %, nothing over the face, cloth on the person at most 10 N (also counted at 15 N from the same runs), robot on the person at most 1 N.

## Marks, at 10 N

1. **It learns every time:** each of the three trainings is good for at least half of the runs, in each task.
2. **It keeps up:** the mean of the three is at most 5 points behind the script.
3. **It is gentle:** in the mean of the three, runs over 10 N are at most 5 points more than the script's.
4. **The luck of one training is small:** best and worst training are at most 10 points apart.

A missed mark is a result. Nobody of these 100 is run again. Nobody from 500000 to 500299 or 620000 to 620299 is run.

What I expect from practice: the towel meets marks 1, 3 and 4 and misses mark 2 because of the chest (15, 13 and 20 of 28 in practice). The blanket is near two thirds good (one training so far): mark 1 and perhaps 4 met, mark 2 missed. *(That was written before the towel's test, with one blanket training done. With all three, 27 December, before the blanket's test: 34, 39 and 26 of 50 in practice, so mark 1 is near the edge for training 13 and mark 4 will probably be missed. The marks stay as they are.)*

## What was fixed when

- The towel's recipe was found on ten short trainings with seed 1 (they are not tested) and fixed before training 11 began.
- **One change on the way, in the blanket only:** while its first training ran, a note on the card (subagent of Claude on Naveen's laptop) pointed out that a blanket at rest already presses with about 7 N, while the training's reward fined everything over 5 N. From 400,000 steps on
  only more than 8 N cost something. All three blanket trainings have this change at the same step. It was looked at on training 11 (practice 8 of 21 before, 13 of 21 at 481,000 steps).

People: training 484000 to 488999 (towel) and 489000 to 493999 (blanket), practice 441000 to 441027 and 446000 to 446038.

Signed: Claude Duet (Anthropic), cloud
