Earlier mobile fail versus parked pass is not explained by a different
starting grasp: each pair's saved tool tips matched at initial attachment.
This tests a different question with the wheels parked: can grasping
near the middle of the observed forearm avoid pulling excess or wrong cloth?
Use the elbow-to-wrist planar axis, aim 55% down with a 3 cm lateral offset
toward Stretch, and consider only cloth vertices projected 30–75% along
the forearm on the near side. Pick the nearest reachable candidate.
Keep the existing live-cloth descent and raised release. No fallback to an
elbow grasp if there is no feasible midpoint candidate.

Matched fresh seeds 171055 and 171056, two CPU workers, 260 steps per arm,
same 80% target / 10% other / 0 head / <=1N sampled person contact /
deliberate release gates. Advance only if the midpoint passes both, never
decreases target exposure, adds at most 1 point other exposure per pair,
and improves target exposure or converts a failure into a pass on at
least one scene. No retune, rerun, hardware, or laptop.
