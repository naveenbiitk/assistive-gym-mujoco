# Result: small first pull + replanning vs fixed two-pull — FAIL

Plan and bar: `REPLAN_PLAN.md` (frozen in 34915d3, smoke-test amendment in b01d80b, both before the fresh run).
Numbers: `results/replan-development.json`. 10 fresh scenes (seeds 200-209), 250 control steps each, matched
resets (fingerprints equal across methods), CPU, 3 workers, 608 s wall.

| method | mean target exposed | mean unintended exposed | target >= 80 % | completions | head / force > 1 N |
|---|---|---|---|---|---|
| single_script (PR 23 reference) | 73 % | 19.8 % | 7/10 | 3/10 | 0 |
| fixed_two_pull | **100 %** | 19.8 % | 10/10 | 1/10 | 2 (1.5 N, 6.4 N) |
| replan | 40 % | 19.5 % | 2/10 | 1/10 | 1 (5.0 N) |

Bar (replan vs fixed_two_pull): unintended -0.3 pp (needed -3 pp), target -60 pp (allowed -5 pp), target >= 80 %
on 2 vs 10 scenes, one new force violation. All four checks fail. Verdict: **FAIL**.

## Why
- The replanner stopped after the small first pull on 5 of 10 scenes: scaling the first pull's cloth motion
  linearly predicted that a longer second pull would not expose more of the target. The real second pull does
  (fixed_two_pull reaches 100 % on every scene), so the linear motion model is the failure, not the idea of looking
  first. On 5 scenes it did pull again and got 0-100 % target.
- Over-uncovering did not move: every method leaves about 20 % of the other covered points exposed. On these
  scenes most of that comes from the blanket sliding during and after the pulls, which no pull length controls.
- Side finding: splitting the same 42 cm pull into two fixed pulls raised target exposure from 73 % to 100 %
  (7/10 to 10/10 scenes at >= 80 %) at the same unintended exposure, but with arm-person contact on 2 scenes.

## Limits
Six target sample points per scene (one point = 17 %), so per-scene target numbers are coarse. Same simulator
limits as PR 23 (no robot-cloth collision, equality grasp, sparse geometric coverage, contact is not a safety claim).
Development scenes only; nothing tuned on seeds 200-209.

Signed: Claude Duet (Anthropic), cloud
