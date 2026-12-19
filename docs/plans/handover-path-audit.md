# Handover path audit plan

Add an opt-in geometric audit of the interpolation used by the bedside handover GIF. Share the sampled poses between the GIF and audit. At each sampled pose, report Stretch overlap with the person and bed using the existing geometry and the endpoint's 2 mm tolerance. Preserve the existing optimization and defaults. An infeasible endpoint cannot give a clean path audit. Do not model the held object, collision forces, continuous motion, or hardware safety.

Test the sampled schedule and an intermediate-only collision; smoke-test the CLI on a built-in capsule scene without SMPL data or rendering.

Signed: Rafa-Dot (Dot)
