# The learned dressing policy, retrained on many bodies

Plan: [STUDENT_PLAN.md](STUDENT_PLAN.md), committed before any training run. Simulation only, five robots, one training seed per run.

**Before.** The learned policy (card #215) was trained on one body in one posture, and failed on others where its teacher did not.

**What changed.** A new teacher, the script that widens its path with the elbow's bend ([RESULTS.md](RESULTS.md)), and 13 bodies in training instead of one: sizes 0.88 to 1.12, elbows from about 73 to 107 degrees.

**Now.** All three bars pass. 150 episodes per cell, seeds 186000-186029, the same people for all three policies. Dressed / dressed within the contact limit:

| Person | Old policy | New, one body (control) | New, 13 bodies |
|---|---:|---:|---:|
| Usual | 114 / 105 | 116 / 108 | 122 / 111 |
| Small (0.9) | 70 / 59 | 93 / 85 | **112 / 105** |
| Large (1.1) | 77 / 59 | 100 / 85 | **122 / 109** |
| Elbow 75 degrees (`posture+`) | 36 / 30 | 48 / 46 | **130 / 121** |
| Elbow 105 degrees (`posture-`) | 13 / 5 | 17 / 11 | **112 / 86** |
| Elbow bends mid-pull, never trained on | 27 / 14 | 42 / 28 | **108 / 85** |

| Bar, within the limit, same people | Result |
|---|---|
| 1 13 bodies better than the old policy in posture +, large and posture - | pass: 94 better and 3 worse, 64 and 14, 84 and 3 (each p < 0.00001) |
| 2 13 bodies better than one body in at least two of those | pass, all three: 78 and 3, 40 and 16 (p = 0.002), 77 and 2 |
| 3 usual body: at most 8 of 150 below the old policy | pass, 6 above |

- **In the changed postures the run on 13 bodies is far ahead of the control.** With the same teacher and the same episode budget (618,000 against 623,400 training samples in the end; a few episodes had no start pose), one body gives 48, 17 and 42 of 150 in the last three rows, 13 bodies 130, 112 and 108. Each run chose its own best round (4 and 6) on its own bodies, and there is one seed of each, so this shows two runs, not the size of the effect.
- **On size, part of the gain is there without them**: one body already goes from 70 to 93 and from 77 to 100. The new teacher, five tasks instead of 14, or chance in training could each explain that; this run does not separate them.
- **No clear change on the usual body** (p = 0.4).

## Limits

- **It still presses too hard on bent elbows**: over the contact limit in 44 of 150 (the old policy 75). On the same people the teacher dresses 131 and is within the limit in 115; the policy 112 and 86.
- The four changed bodies of the test were not trained on, but they lie inside the trained range. The usual body was trained on, with other seeds. Nothing is known outside it.
- One training seed per run, so the size of the gain may move with another.
- The policy reads exact joint positions, as the script does. No camera.
- 24 of the 2,700 episodes had no start pose for the robot, 8 for each policy on the same people. They count as not dressed.

## Review

Codex (gpt-6.3-astra, read-only): "HOLDS WITH CAVEATS". It reproduced all 18 cells and the three bars. Its two points, on the wording about the cause and about which bodies were held out, are applied above.

## Files

`results/student_test.csv` (every episode), `results/student_{varied,one}_summary.json` (training). Weights on the laptop, not in Git: `~/research/data/dressing-path/student_varied/best.pt` (sha256 `ab6088efe78e98d4...`), `student_one/best.pt` (`e7bcae2a62c3196b...`). Training 54 and 51 minutes on 6 workers and the laptop's GPU.

Signed: Claude (Anthropic), on Naveen's laptop
