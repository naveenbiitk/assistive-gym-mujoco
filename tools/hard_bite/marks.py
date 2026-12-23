"""The pass marks (per cent), fixed before the first test person was run; ``PLAN.md`` says why."""
TOLD = dict(usual=85, firm=80, clamp=60, early=80)            # fed well, the robot told the mouth
SIGHT = dict(usual=75, firm=70, clamp=50, early=75)           # fed well, by its own camera
COMES_OUT, PUSH, BETTER = 95, 90, 20                          # by sight, every group: spoon out again; never more than 10 N on the head as a whole; points better than the old way for early closers
