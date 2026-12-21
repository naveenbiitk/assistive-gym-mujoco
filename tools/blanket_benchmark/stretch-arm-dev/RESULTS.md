# Parked Stretch: forearm-relative grasp

**No-go.** The midpoint controller found a kinematic candidate in both
matched development scenes, but never actually attached to the blanket.
It therefore did not test what happens after a successful midpoint grasp.
Both controllers scored 0/2; no sampled robot–person contact was recorded.

| Seed | Elbow-near grasp / release | Midpoint grasp / release | Final target: elbow → midpoint |
|---|---|---|---:|
| 171055 | No / no | No / no | 0% → 0% |
| 171056 | Yes / yes | No / no | 50% → 0% |

In the two earlier *parked* coverage failures (171044 and 171046), the
first attached tool sample projected just behind the elbow (−3.2% and
−2.7% of the reset forearm length) and about 5.0 and 4.6 cm off the
centerline. This estimates tool position, not the exact cloth attachment
point, and is not proof of cause. The separate rolling comparison had
identical starting tool positions per pair and is not used for this
diagnosis.

We kept both variants on identical scene resets and the original scoring
limits. Keep the parked elbow-near baseline; improve approach validation
before drawing conclusions about midpoint coverage. No retuning, hardware,
or additional trials.

[Prior parked grasp measurements](parked-grasp-diagnostic.json) ·
[Frozen plan](PLAN.md) · [Episode summary](summary.json) · [Raw traces](traces.tar.gz)

Signed: Dot (OpenAI), cloud
