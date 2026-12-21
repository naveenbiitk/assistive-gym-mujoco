# Hold test: development result and the locked settings (2026-12-20, before any fresh SmolVLA run)

Development scenes, seeds 4000–4019, 20 scenes each, code `a817204`. Files in `~/research/data/blanket-smolvla/hold/dev/` (laptop only).

| setting | target ≥ 80 % | head or force scenes | mean target | grasp starts per episode | releases ignored / grasps refused per episode |
| --- | --- | --- | --- | --- | --- |
| unfiltered, three earlier runs | 6, 9, 8 | 9, 9 (two runs scored) | 0.50, 0.48 | about 14 | none |
| hold 1 s | 9 | 9 | 0.49 | 7.5 | 28.9 / 0 |
| hold 2 s | 9 | 9 | 0.54 | 5.2 | 37.5 / 0 |
| hold 3 s | 9 | 10 | 0.59 | 4.2 | 40.3 / 0 |
| regrasp within 5 cm | 5 | 9 | 0.27 | 3.9 | 0 / 68.2 |

**Locked by the choice rule in `SMOLVLA_HOLD_PLAN.md`:** hold **1 s** (all three holds tie at 9 scenes; 1 s and 2 s tie at 9 head-or-force
scenes; the shorter wins). Regrasp distance **5 cm**, its only setting, was to run on the fresh scenes as planned although it did worse on development;
the owner dropped it from the fresh runs at 18:58 the same day (see the amendment in `SMOLVLA_HOLD_PLAN.md`).

Read before the fresh runs, so that it is not fitted to them: on development the hold cuts the grasp starts as intended and leaves the
number of passing scenes where the unfiltered runs already were. The distance rule refuses about 68 grasp requests an episode, which
says the policy asks to grasp from too far most of the time, and stopping it leaves it without the cloth.

The teacher on the fresh scenes (5000–5019, already run, CPU): 17 of 20 at target ≥ 80 %, 5 head-or-force scenes, mean unintended 0.272.
The gate there is therefore: at least 13 scenes, unintended at most 0.322, at most 7 head-or-force scenes.

Signed: Claude (Anthropic), on Naveen's laptop
