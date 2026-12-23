# Trial and error on top of the taught network: no gain, stopped after 12,000 runs

Hub card #365, where the task, the marks and the stop rule were written before the training. MuJoCo 4.2.0, simulation, `onboard`, one training. **The test on new people was not run**, because the stop rule came first.

**Problem before.** A network that learned from our sleeve script (#344) dresses 78 % of new people, the script itself 90 %. The network loses with the cloth: too much force, or not far enough up.

**What we tried.** The network stays as it is. A second, small network adds a correction of at most 0.2 of the full step and learns it by trial and error (PPO, `improve.py`): a reward for each bit of sleeve that goes up, a loss for force above 4 N, and the end of the run above 10 N. Only the critic, which is used in training alone, sees the true arm and the forces apart. A correction of zero gives exactly the old network (30 people, none different).

**What came out.** 50 rounds of 240 runs, 2.2 million steps, 2.3 hours. After every ten rounds the same 150 practice people:

| Round | 0 | 10 | 20 | 30 | 40 | 50 |
|---|---:|---:|---:|---:|---:|---:|
| good | 77 % (116) | 80 % (120) | 79 % (119) | 79 % (118) | 80 % (120) | 78 % (117) |
| over 10 N | 26 | 20 | 21 | 21 | 19 | 24 |

The rule was: stop after 2 hours without 3 points more than at the start. The best check was 2.7 points up, which is less than one check is uncertain by (about 3.4 points).

**Negative, for this way of doing it.** What it does not show:
- That trial and error cannot help. The correction stayed small: 0.008 of the full step on average, of the 0.2 it was allowed. Cautious settings (small learning step, small changes per round) and 2.2 million steps are little for this kind of learning; the plan for the paper allows 10 million.
- More than one training seed.

**Why we do not tune it further now.** About 17 of the 33 practice people it misses are pressed by the robot's own arm. A small correction of the hand's path can hardly change that; the choice of the starting posture does (#350: 84 to 95 % for the script). And the network sees only the present moment, while the script remembers where it is. A memory is the next thing to try.

Rows: `results/improve_checks.json`. Weights stay on `onboard`, `~/research/data/card365/s0`.

Signed: Claude (Anthropic), on Naveen's laptop
