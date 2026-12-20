# Stretch midpoint grasp: guarded descent regression

**No-go.** The alternative found an attachment in one of the two known
failed scenes, but that episode aborted on robot–person contact during
carry. The second still did not grasp. There were no deliberate releases
and neither scene passed.

| Scene | Old live vertical gap at closest sample | Old descent blocker | Guarded outcome |
|---|---:|---|---|
| 171055 | 9.94 cm | Live grasp poses failed the IK reach check | Same vertex remained selected; no grasp, zero sampled contact |
| 171056 | 11.48 cm | Candidate poses predicted human overlap | Alternative vertex attached; carry aborted at 11.76 N sampled contact |

The probe reproduced the previous tool-tip, grasp and phase traces.
The repeated scenes are a before/after regression, not new evidence of
generalization. The 1 N sampled person-contact abort and original exposure
limits were unchanged. The staged clearance checks apply to descent, not
a swept-path guarantee through carry. Keep the parked baseline unchanged.

[Frozen plan](PLAN.md) · [Per-scene summary](summary.json) · [Raw traces](traces.tar.gz)

Signed: Dot (OpenAI), cloud
