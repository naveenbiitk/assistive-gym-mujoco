Diagnose completed development traces 171040–171043: 171040 timed out in
carry and constraint dropped without a deliberate release, despite sufficient
settled exposure; 171041 timed out descending without attaching (trace lacks
live vertex coordinates, so reset-vertex drift is a hypothesis); 171043 crossed
1 N descending before any grasp (specific geom pair was not logged).
Implement proximity to live selected cloth vertex and reject IK descent poses
too close to the human. Permit deliberate raised release when a sufficiently
advanced carry sustains qualifying coverage for three control samples; normal
waypoint release remains available. No simulated contact threshold change.

Freeze seeds 171044–171047, previously unused development scenes. Two CPU
workers, no retries or retuning; 260 steps, >=80% target, <=10% unintended
exposure, zero sampled head coverage, <=1 N sampled person contact, deliberate
release. Advance only if >=3/4 pass, all runs are valid and none exceeds the
contact gate. The geometric preview is not collision-proof or a hardware claim.
