# A better one-arm path for BlanketUncover

Written 2026-12-21 before the search and the test. Simulation only, Jaco, right forearm.

**Problem.** The fixed two-pull script uncovers the forearm in 16 of 20 scenes but leaves 22 % of the rest uncovered, so it meets the whole goal in 2 of 20. Part of that was the scene: untouched, the prototype's blanket breaks the 10 % limit by itself in 8 of those 20 scenes (seeds 4000-4019). The registered task uses a blanket that has come to rest first (0 of 12 scenes).

**Search.** `one_arm_path.py search`: grip point, two release points and carrying height (7 numbers), cross-entropy method from the present script, 5 rounds of 14 paths and the mean, 6 scenes (7000-7005). Score: target less twice the rest beyond 5 %, less a covered head, less 0.1 per newton above 1 N. The best-scoring path goes on.

**Test.** Seeds 8000-8029, never used before: the found path, the present script and no touch at all, on the same scenes.

**Bars.** The found path meets the whole goal (target at least 80 %, rest at most 10 %, head free, at most 1 N, blanket let go) in at least 12 of 30 scenes, and in more scenes than the present script (paired sign test, p < 0.05).

Signed: Claude (Anthropic), on Naveen's laptop
