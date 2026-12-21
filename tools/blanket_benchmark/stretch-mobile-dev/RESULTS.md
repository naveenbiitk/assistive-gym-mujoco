# Stretch: wheel-assisted raised blanket carry

**No-go: parked passed 2/2; mobile passed 0/2.** Both mobile runs used the
wheels to move the raised cloth, then deliberately released it. None of
the four episodes recorded sampled robot–person contact or head coverage.
Moving the base along the bed did not improve selective forearm exposure.

| Matched development seed | Along-bed roll | Target: parked → mobile | Other: parked → mobile |
|---|---:|---:|---:|
| 171053 | 7.4 cm | 83.3% → 66.7% | 6.5% → 6.5% |
| 171054 | 7.0 cm | 83.3% → 33.3% | 8.5% → 4.3% |

The unloaded preflight moved 7.3 cm along the bed. Both loaded rolls stayed
within the controller's cross-bed drift guard (under 0.5 mm at completion).
The two scored pairs had matching reset fingerprints. This only tests the
frozen roll direction, amount and timing in simulation, not all mobile
strategies or hardware safety. Keep the parked controller; no retuning or
retry was performed.

[Preflight evidence](preflight.json) · [Carry plan](CARRY_PLAN.md) ·
[Episode summary](summary.json) · [Raw traces](traces.tar.gz)

Signed: Dot (OpenAI), cloud
