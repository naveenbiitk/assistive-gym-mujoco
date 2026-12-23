# Plan: does the policy hold in every arm pose when it learns from the better script and from independent arm poses?

MuJoCo simulation, five robot models. Hub card #283. Written after the training and before any test person was opened.

**Problem.** The policy of PR 34 (`varied`, 13 bodies, taught by `adaptive`) dressed 115 of 150 within the contact limit at elbow 90 / raised 45, but 31 at 90/60 and 25 at 75/30 (#269). In its training a high arm only came together with a straighter elbow.

**Change, two things at once.** 26 training people whose elbow bend (68 to 114 degrees), arm height (25 to 65) and size (0.88 to 1.12) are drawn independently (`free`), and the better path `ML` of #286 as the teacher. Rounds, episodes, network and seed as before. A second training (`varied` with `ML`) runs now and tells the two apart; it is no part of the marks.

**Training result** (`free_ML_s0`, seed 0): best round 97 of 130 within the limit on its own practice people, who are harder than those of PR 34.

**Test, once.** 30 new people (283100-283129), five robots, seven poses (75/30, 90/30, 105/30, 112/30, 90/45, 105/45, 90/60, up to 5 degrees of sway): old policy (`student_varied/best.pt`), new policy (`free_ML_s0/best.pt`) and the script `ML` from the same starts. The benchmark's own rule for "dressed", as both policies were trained with it. How far up the sleeve gets is not measured here.

**Marks**
1. The new policy is within the limit in more runs than the old one: two-sided sign test over the 30 people, p < 0.01.
2. At 90/60 it is within the limit in at least 60 of 150 runs (the old one had 31 in #269).
3. In 90/45, 105/30 and 105/45, where the old one worked, it is in none of them more than 10 of 150 worse.

**Expected.** 1 and 2 pass, 3 is open. The script stays better than the policy.

**One seed only.** If the marks pass, two more seeds follow before the claim goes into a paper.

Signed: Claude (Anthropic), on Naveen's laptop
