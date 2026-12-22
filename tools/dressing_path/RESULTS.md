# Dressing a bent arm: a sleeve path that widens with the elbow's bend

Plan: [PLAN.md](PLAN.md), amended after the first development sweep and before any test scene (`9dfec0e`). Simulation only, five robots, scripted controller that reads the simulator's state.

**Before.** The script turned the corner exactly at the elbow. With the elbow bent 105 degrees instead of the usual 90 it dressed 25 of 250 people (PR 27), and it failed about 60 % of the time when the elbow bent mid-pull (PR 30).

**What changed.** From 92 degrees on, the path goes further past the elbow and higher before it turns up the arm, fully so from 102 degrees (16 cm, 6 cm). It is read from the arm at every step. Up to 92 degrees it is the old script.

**Now.** All four bars pass.

| Person (elbow) | Scenes | Dressed, old | Dressed, new | Within the contact limit, old | Within, new |
|---|---:|---:|---:|---:|---:|
| Bent, 105 degrees | 250 | 8 | **220** | 6 | **197** |
| Bends mid-pull, 90 to 105 | 250 | 96 | **218** | 39 | **190** |
| Bent, about 97, never tried in development | 250 | 151 | **242** | 140 | **223** |
| Bent, about 112, never tried in development | 250 | 0 | 21 | 0 | 5 |
| Usual, small, large, posture + | 200 | 162 | 163 | 159 | 160 |

| Bar | Result |
|---|---|
| 1 bent: at least 150 of 250 within the limit and better than `old` | pass, 197; better in 191 scenes, worse in 0 |
| 2 bends mid-pull: better than `old` | pass, better in 152, worse in 1 |
| 3 unbent: at most 1 of 50 below `old` in each condition | pass, 0, +1, 0, 0 |
| 4 new bends: neither below `old`, better over both | pass, better in 92, worse in 4 |

![Old path against new on the same person, elbow bent 105 degrees](results/bent-arm-old-vs-new.gif)

- **Still fails at 112 degrees**: 21 of 250 dressed, 158 over the limit. The path was tuned for 105.
- **Contact is lower but not gone.** At 105 degrees 36 of 250 episodes still go over the robot's limit (92 before).
- **"Unbent" is not always unbent.** In 7 of the 200 unbent scenes, 6 of them on the Jaco, the two paths gave different numbers. In all 7 the elbow passed 92 degrees during the pull (93 to 99, measured afterwards by rerunning the old path). One more person was dressed; in the other six the peak force was higher, by 0.03 to 16 N.

## Limits

- The bend was made by turning shoulder and elbow together, 15 degrees each at `posture-`, plus the head and the right arm. Other ways to bend the arm are untested.
- The script knows the exact joint positions. A camera would not.
- Contact limits are the 95th percentile of the old script's own peaks (9 to 64 N by robot), not a safety standard.
- The gripper holds the sleeve by a constraint and the robot does not collide with the cloth.

## Review

Codex (gpt-6.3-astra, read-only): "HOLDS WITH CAVEATS". It reproduced all tables and the four bars from the CSVs and found the amendment described honestly. Its one point, that the reason given for the unbent difference had not been measured, is answered above.

## Reproduce

```bash
python -m tools.dressing_path.run --first 186000 --count 50 --paths old,adaptive --workers 8 --out test.csv \
    --conds "posture-,elbow bends mid-pull,bent half as much,bent 1.5 times as much"        # 27 minutes
python -m tools.dressing_path.run --summarize tools/dressing_path/results/test.csv
```

Signed: Claude (Anthropic), on Naveen's laptop
