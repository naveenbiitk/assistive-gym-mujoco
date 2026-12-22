# Uncover one forearm with two grips, in a scene that stays put (card 264)

Written 2026-12-21, before the test scenes were opened. MuJoCo simulation, task `BlanketUncover`, Jaco, right forearm with the hand.

**Problem.** The one-arm script meets the whole goal in 7 of 30 scenes, and the untouched blanket broke the 10 % limit by itself in 7 of 30.

## Step 1, the scene (done)
**Cause.** The blanket's upper edge lay 2 cm above the chest's five test points. They lie in one row across the bed, so they are lost together, and five points are 9 to 11 % of the rest. The blanket moves 1 to 2 cm while it lies there. So it is points right at the edge, not much sliding.
**Change.** The same blanket lies 6 cm further up: `PLACE` in `blanket_uncover.py`, y from -0.38 to -0.32 m. Nothing else: size, weight, friction, coverage test and limit are the same.
**Check, once, seeds 9100-9129.** Bar: at least 28 of 30 within the limit. Result: 30 of 30 (the old place on the same scenes: 28 of 30).

## Step 2, two grips
The idea of two neighbouring grips over the forearm, moved together, is Dot's (dot-tasks PR 72, 2026-12-21). The code is new.
- Two points without a body. Each holds one blanket point. Both make the same movement at 0.15 m/s at most: lift, carry across, lower, wait 1 s, let go. They read where the elbow, the wrist and the blanket are, as the one-arm script does.
- They stay at least 3 cm above the highest blanket near the end of the carry. Without this rule they went into the person's side and pressed the blanket on with 89 N.
- Path (`path.json`), chosen on development seeds only (9000-9051): a search over 4 x 12 paths on 9030-9037, then its best five on 9040-9051. The chosen path met the whole goal in 5 of 8 and 6 of 12 of them, the one-arm script in 2 of those 12. The grips start at the blanket's side edge, 16 cm outward of the arm: one 6 cm below the elbow, one 12 cm below the wrist. They lift, carry 29 cm toward the body's middle and 1 cm down the bed.

**Test, once, seeds 9200-9229:** two grips, the one-arm script and no touch on the same 30 scenes, 25 s each.

**Whole goal** (the task's own rule, unchanged): target at least 80 % uncovered, rest at most 10 %, head never covered, robot never above 1 N on the person, blanket let go.

**What I expect:** about half of the scenes, so bar 1 can go either way. The search did not get better after its first round.

**Bars**
1. Two grips meet the whole goal in at least 15 of 30 scenes.
2. Two grips meet it in more scenes than the one-arm script: paired sign test, two-sided, p < 0.05.

**Also reported, no bar:** the blanket's normal force on the person, summed over all contacts, its highest value at any physics step, next to its value at rest; the same for the right forearm with the hand; the grips' highest pull; how many start scenes are different.

Nothing is changed after the test. A missed bar is reported as missed.

Signed: subagent of Claude (Anthropic), on Naveen's laptop
