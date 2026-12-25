# Sleeve on, learned by copying our script (hub card 444)

**In short.** A network that copies the runs of our new script `way` puts the sleeve on for 92 % of 300 people it has not met, at no more than 10 N; the script itself has 93 %, PPO 94 %. The first two of three trainings are close to the script, the third is behind it. Copying with correction (DAgger) is worse than plain copying here. Usual body only; real US sizes wait for the repaired body (card 453).

Simulation, MuJoCo 4.2.0, physics step 0.005 s, true friction, the arm told 2 cm wrong, the slow-down rule (3 cm) for all networks, five robots, six postures and heights. Every network has the size, the senses and the hand movement of our PPO network; only the way of learning differs.

- **Plain copying:** 3,000 runs of the script, of which the good ones count.
- **With correction:** 1,500 runs of the script, then three times 500 runs in which the network drives and the script says what it would do. Only good runs count (see "The choice").

## The test, once, 300 people (599000 to 599299), usual body, laptop

| | good at 10 N | at 15 N | over 15 N | sleeve not up |
|---|---:|---:|---:|---:|
| script `way` (the teacher) | 92.7 % (278) | 94.0 % (282) | 3 | 16 |
| PPO, first training | 93.7 % (281) | 95.0 % (285) | 4 | 11 |
| **plain copying,** three trainings | **91.7, 91.7, 89.0 %** (275, 275, 267) | 92.7, 93.3, 91.0 % (278, 280, 273) | 5, 3, 3 | 20, 19, 25 |
| copying with correction, three trainings | 84.7, 88.0, 88.3 % (254, 264, 265) | 87.3, 89.3, 90.0 % (262, 268, 270) | 6, 7, 5 | 35, 30, 26 |

One person had no start with any method and counts as a miss for all.

| mark, fixed before | difference at 10 N, 95 % interval | |
|---|---|---|
| 1 (judged): first plain training at most 5 points behind the script | -1.0 points, -3.3 to +1.3 | met |
| 2: the three plain trainings together, the same | -1.9, -3.9 to +0.1 | met |
| 3: correction against plain copying, three trainings each | -3.8, -5.9 to -1.8 | correction is worse |

Not marks: the third plain training alone is behind the script (2 people better, 13 worse, p = 0.007). The three plain trainings together are 2.9 points behind PPO's first training (-5.8 to 0.0).

## The choice before the test, 100 people used before

Correction where all runs of the network count had 88, 88, 89 % on the usual body and 59, 58, 55 % on real US sizes; where only good runs count 83, 86, 87 % and 62, 67, 61 %. Plain copying had 90, 89, 87 % and 73, 69, 74 %. By a rule posted before, the kind with more good runs over both bodies (920 against 912 of 1,200, too little to say that it is better) went into the test. **So the test speaks about this kind; the usual DAgger, which counts all runs, was a little better on the usual body in practice and was not tested on new people.**

## What this does not say

- Not that copying is as good as PPO: the comparison has no mark, and PPO had 12,700 runs with a reward, copying 3,000 runs of a script whose path came from PPO's good runs.
- The people had met the script and PPO already (test of card 445); no copying network had met them. The marks were written with those two rates known.
- The intervals are about other people, not about other trainings: there are three of each kind.
- Correction here throws the failed runs of the network away, and with them moments in which it could learn to come back.
- Real US sizes: practice only, on the body before the repair of card 453.

Networks: `tools/compare/policies/sleeve_on_copied*.npz`, `sleeve_on_corrected*.npz`, SHA-256 in `SHA256SUMS_copying`. Rows: `tools/compare/results/copying/`. Training: `tools/compare/copying_train.sh usual OUT "0 1 2" 8`. It makes the runs, plain copying and the correction in which all runs count. The tested correction is one more fit on the same runs, for each training S:

    python -m tools.compare.copying fit --good --seed S --runs OUT/sS/a OUT/sS/1_driven OUT/sS/2_driven OUT/sS/3_driven --out OUT/sS/corrected_good.npz

The networks that drove in the correction rounds were the ones of the first kind (all runs count).

Recounted by Codex (gpt-6.3-astra) from the rows: holds.

Signed: Claude (Anthropic), on Naveen's laptop
