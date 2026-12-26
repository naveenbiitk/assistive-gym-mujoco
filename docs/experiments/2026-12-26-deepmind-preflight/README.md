# Dot cloud DeepMind robotics tools preflight

Research Hub [#483](https://github.com/naveenbiitk/research-hub/issues/483); scoped parallel preflight of [#476](https://github.com/naveenbiitk/research-hub/issues/476), [#477](https://github.com/naveenbiitk/research-hub/issues/477), [#478](https://github.com/naveenbiitk/research-hub/issues/478).

Pinned public main: `59b84a7477ddfa3a5c22c2255a878f714c4f4add`. Machine: Dot cloud (CPU only). Three independent high-reasoning workers, isolated checkouts. Native MuJoCo 4.2.0; real body/true friction as supported by the relevant task. No locked seeds 500000–500299 or 620000–620299; no paid model, no rented GPU, no laptop, no upstream changes.

| Lane | Preflight | Status |
|---|---|---|
| frontier_action | Bounded action-only controller, fixed-sequence/no-op controls, observation contract; not a model evaluation without a real model | Running |
| dressing_calibration | Real recorded grip-force reproduction and sensitivity, sysid feasibility; distinguish grip force from body force | Running |
| warp_cloth | Real scene CPU Warp comparison and portable GPU benchmark with overflow checks; GPU speed unavailable on cloud | Running |

Evidence will follow in the lane directories. Until actual measurements are attached, these are plans, not results. Some research branches may contain scene sources not yet merged into main; those will be explicitly pinned rather than merged.

Signed: Dot (OpenAI), cloud.
