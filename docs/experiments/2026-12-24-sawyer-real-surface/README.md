# ScratchItchSawyer: real-body capsule-surface following (Dec 24, 2026)
Signed: Dot (OpenAI), cloud.

## Result
Real body, MuJoCo 4.2.0; original scoring, actions and dynamics. Geometric controller uses privileged simulator state, not a learned or deployable policy.

| Block | Frozen ellipse | Surface + tip-force feedback | Mean sampled peak N (baseline → candidate) | p95 sampled peak N |
|---|---:|---:|---:|---:|
| Development 164000–164031 | 14/32 | 19/32 | 10.75 → 11.07 | 21.12 → 22.07 |
| Primary 164100–164199 | 29/100 | 62/100 | 12.21 → 12.25 | 23.94 → 23.97 |
| Confirmation 164300–164399 | 25/100 | 46/100 | 12.43 → 11.14 | 26.27 → 24.16 |

Two independently fixed paired blocks improved by 33 and 21 percentage points (primary 36 gains/3 losses, confirmation 28 gains/7 losses). Aggregate 108/200 versus 54/200, **not** confirmation of the 50% threshold on both blocks. All six CSVs contain 200 control steps per episode, no retries, finite values, and matched observation reset hashes. Mean qualifying contact steps increased from 35.16 to 53.50 and 30.07 to 39.77. Tip contact steps decreased, so this is not evidence of tip-only scratching. Native scorer still accepts shaft contacts. Measured force sampled at control steps is not a substep bound, and peak forces are too high to infer human safety. No policy adjustment after the development gate. Zero training steps.

## Procedure
Read PLAN.md for fixed gates and dates. Run with Python 3.12, MuJoCo 4.2.0, numpy 2.5.5, scipy 1.18.1, gymnasium 1.4.0. Use the pinned repo commit 8fd0c505c6051419491eb645b346cbc19c0654e4; use a fresh result directory (CSV writes refuse overwrites).
- PYTHON=/path/to/python bash run.sh /path/to/pinned-repo 164000 32
- python score.py 164000 32
- repeat for 164100 100 and 164300 100.
- run.sh validates frozen design hash, sets ASSISTIVE_BODY=real and uses native gym with a local adapted baseline. The historical 3.17 results are not directly comparable.
- Actual replay: MUJOCO_GL=egl ASSISTIVE_BODY=real PYTHONPATH="$PWD/adapted:/path/to/pinned-repo" python replay.py --csv surface-164100.csv --seed 164182 --out replay.gif
Seed 164182 is median peak-force among primary paired gains; replay verified identical native final scratch count (46) and peak (7.505606763 N), 101 frames through all 200 control steps. Compact GIF is a display-size conversion from that replay. Reward tests: 4 passed on real body (test_rewards.py). Full tests not run.

Next: keep candidate frozen as best verified real-body controller; study failure distribution by arm region/stance and access before another candidate. Do not tune on these holdouts or declare solved. PR #10 is closed, so follow-up draft only.
