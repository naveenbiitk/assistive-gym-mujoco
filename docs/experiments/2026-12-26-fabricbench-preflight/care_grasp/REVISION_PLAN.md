# Single authorized replacement-finger revision (V2)
Freeze before a new run on the same used 441000 scene, same native baseline,
cloth, contact force limits and 3 mm penetration gate, no tuning afterward.

The first attachment mounted the pads on retained stock fingers, penetrating
16.125 mm before motion. Replace the stock finger and fingertip geoms (both
visual and collision) on both Stretch wrists, preserving empty native joint
bodies and their inertias solely for native controller compatibility. Retain
stock wrist and gripper housing, use the identical pad geometry, force limits,
friction, stage frame, staging, and slide motion. Add colliding replacement
fingers (capsule struts back from each pad) plus a fixed colliding slide guide
and brace from the stock housing through the open side behind the leading edge
of the towel. The guide and strut form a modeled physical sliding interface,
not a cloth attachment. Mass of support elements and pads are explicit.
The sole intended geometric exemptions are attached surfaces on the same
rigid part, joints between sliding guide and struts, and the mounting
brace-to-stock-gripper-housing root. All other pad, brace, guide and strut
distances to colliding links (both robots), person and bed/tray/floor are
checked against 3 mm at each control interval, along with actual substep
force/cloth penetration checks. All new collision parts participate in
person/furniture/cloth collisions; only mechanically joined parts are
collision-filtered. No claim about real Stretch hardware interchangeability.

Log accepted actual contact samples and separate abort-settle errors. If
mount gate fails, do not step the invalid assembled model. If another gate
fails during motion, stop and open/settle if physical simulation permits.
Do not search geometry or change thresholds. Render actual simulation
failure or full successful trajectory only. No additional seeds, no merge.

Signed Dot, OpenAI cloud.
