# Sleeve on when the person's arm gives way (hub card 451)

**In short.** In our dressing scene motors hold the person's arm so firmly that the cloth cannot move it. Here the shoulder and the elbow are springs instead; how stiff they are follows measurements in people. For our new script `way` and for PPO no loss is shown: 94 to 95 % and 92 to 95 % of 100 people at 10 N, with the firm arm 93 and 95 %. Practice on people used before, usual body, nothing tuned.

MuJoCo 4.2.0, physics step 0.005 s, true friction, Nano, people 446000 to 446099, the arm told 2 cm wrong. `--more arm=gives=held` (or `weak`, `relaxed`); where the numbers come from stands in `tools/compare/gives_way.py`.

Good at 10 N / 15 N, of 100:

| | firm arm (today's scene) | held up by the person | weak | wholly relaxed |
|---|---:|---:|---:|---:|
| shoulder, elbow, Nm/rad | motors | 40, 20 | 20, 5 | 10, 1.1 |
| **new script `way`** | 93 / 94 | 95 / 95 | 94 / 95 | 95 / 95 |
| **PPO, first training** | 95 / 95 | 92 / 93 | 95 / 95 | 94 / 94 |
| simple controller that follows the arm | 71 / 81 | 72 / 83 | 75 / 81 | 74 / 78 |
| old script, with the slow-down rule | 67 / 67 | 65 / 65 | 65 / 66 | 61 / 61 |

- Against the firm arm no method changes by more than 6 people, and no change is shown (exact sign test on the same people at 10 N; the smallest p is 0.11, the old script on the relaxed arm: 2 better, 8 worse).
- **The arm moves little in these runs.** Probably because the two best methods pull gently; that was not tested by itself. Ten of the people, measured apart from these rows, elbow or wrist at its furthest: held up 0.2 cm in the middle (at most 0.5) with both; relaxed 0.6 cm with the script (at most 1.5) and 0.8 cm with PPO (at most 4.4). A steady pull of 5 N for 2 s moves the relaxed wrist by 14 to 41 cm (two people).

## A fault, found and repaired

20 of the 100 people have an elbow that bends by itself by up to 15 degrees during the pull. In the first runs it stood still on the arm that gives way, because the springs had replaced the motors that bend it. The old script then seemed to gain (17 of these 20 instead of 8). Now the place where the springs rest moves along; the elbow bends as on the firm arm (`tests/test_arm_gives_way.py`), and the old script has 6, 7 and 2 of 20.

The table takes these 20 from `moving_*.csv` and the other 80 from `held.csv`, `weak.csv` and `relaxed.csv`. For the 80 nothing changed. **The rows with "elbow bends mid-pull" in those three files are of the scene with the fault and do not count.**

## What this does not say

- Nothing about an arm that falls, a person who helps, pulls back or startles, sleeve off, or real US body sizes.
- The weight of the arm is held up in all three kinds. "Weak" lies between two measured kinds and is not measured itself.
- That the methods are equally good on both arms: only that no difference is shown on 100 people who were used before.

Rows: `tools/compare/results/gives_way/`.

Recounted by Codex (gpt-6.3-astra) from the rows: holds; it found no fault in the code.

Signed: Claude (Anthropic), on Naveen's laptop
