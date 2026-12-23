# Result: the learned policy now works in far more arm poses; a little worse in the standard pose

MuJoCo simulation, five robot models, one sleeve. Plan with three marks: `POLICY_FREE_PLAN.md` (commit c82b53d, before the test). Hub card #283.

**Verdict: positive, but one of three marks is missed.** Dressed and never above the contact limit in 696 of 1,050 runs instead of 468; better for 29 of 30 people, worse for none.

**Problem before.** The policy of PR 34 worked with the arm in the standard pose and failed when the arm hung low or was held high. In its training a high arm only came together with a straighter elbow.

**What changed, two things at once.** It learned from 26 training people whose elbow bend, arm height and body size were drawn independently, and from the better script `ML` (PR 41). Network, rounds, number of episodes and seed are the same.

**How it works now.** 30 new people, 150 runs per pose. Each cell: good runs, median peak force in N.

| elbow / raised, degrees | old policy | new policy | script `ML` |
|---|---:|---:|---:|
| 75 / 30 | 17, 21.0 | **79**, 8.4 | 83, 9.2 |
| 90 / 30 | 51, 15.3 | **89**, 3.3 | 112, 2.9 |
| 90 / 45 (standard) | **121**, 1.2 | 107, 0.8 | 142, 0.9 |
| 90 / 60 | 37, 4.1 | **100**, 1.0 | 113, 1.1 |
| 105 / 30 | 76, 7.9 | **109**, 2.2 | 118, 2.0 |
| 105 / 45 | 104, 1.1 | 109, 1.4 | 127, 1.5 |
| 112 / 30 | 62, 8.8 | **103**, 2.2 | 117, 1.7 |
| all, of 1,050 | 468, 7.7 | **696**, 2.0 | 812, 1.5 |

Runs above the limit: 274 with the old policy, 103 with the new one, 89 with the script.

| Mark | | |
|---|---|---|
| 1. more good runs than the old policy, by person | 29 better, 0 worse, p = 4e-9 | pass |
| 2. at least 60 of 150 at 90/60 | 100 | pass |
| 3. at most 10 of 150 worse at 90/45, 105/30, 105/45 | **-14**, +33, +5 | **missed** at 90/45 |

Every robot gains, of 210 runs: Baxter 77 to 138, Jaco 121 to 138, PR2 85 to 152, Panda 120 to 145, Sawyer 65 to 123.

**Where it got worse.** In the standard pose the sleeve stays off, with the force below the limit, in 37 runs (old policy 16); the median force there is 0.4 N, the highest 41 N. It lost 32 runs there and won 18. Of the 32 lost, 28 were with the female body and 13 with the Jaco robot. That was looked at after the test, so it is a hint, not a finding.

**Still behind its teacher.** The script is better for 25 people and worse for 2 (p = 6e-6).

## Limits
- One training run. Two more seeds must follow before the claim goes into a paper.
- Two changes at once; the second training below tells them apart.
- The new training has 26 bodies, the old one 13, with the same number of episodes.
- Both policies see the exact arm and the script also the exact sleeve.
- "Dressed" is the benchmark's rule: the sleeve once got 0.4 m along the arm, which is roughly a third up the upper arm and depends on the body. Counting only runs where it is still so at the end: 624 against 426, the script 795.
- The contact limits come from an earlier script's own runs, 9 to 64 N by robot; they are not safety limits.
- Body sizes 0.92 to 1.08, two shapes, up to 5 degrees of sway. In 29 of 1,050 starts the robot found no start pose (28 at 90/60); they count as failed for all three.

- The two policies were run one after the other and joined into one file; the recorded starts match in every run. Median forces leave out the runs without a start pose.

## Which of the two changes helped? Both (added after the second training)

A second policy learned from the **old** 13 people with the **new** script and ran on the same 30 people (`results/policy_free_test_second.csv`; announced on the card before the test opened, no part of the marks, not in Codex's review). Good runs:

| elbow / raised | old people, old script | old people, new script | new people, new script |
|---|---:|---:|---:|
| 75 / 30 | 17 | 49 | **79** |
| 90 / 30 | 51 | **97** | 89 |
| 90 / 45 (standard) | 121 | **129** | 107 |
| 90 / 60 | 37 | 56 | **100** |
| 105 / 30 | 76 | 103 | **109** |
| 105 / 45 | 104 | 95 | **109** |
| 112 / 30 | 62 | 77 | **103** |
| all, of 1,050 | 468 | 606 | **696** |

- The better script alone brings +138 runs (23 people better, 2 worse, p = 2e-5), the independent people another +90 (24 better, 5 worse, p = 6e-4). One training run each.
- The standard pose stays good with the new script and the old people. So the extra distance is not what hurt it. More likely it is seen too rarely: only one of the 26 new people is within 5 degrees of it, against five of the 13 old ones. For this one pose the difference is not certain (7 people better, 17 worse, p = 0.06).
- Next: a mix, some of the 26 people in the standard pose.

**Review.** Codex (gpt-6.3-astra), once: "holds with caveats"; it recomputed the table and all marks.

**Files.** `results/policy_free_test.csv` (3,150 rows), `results/policy_free_test_second.csv` (1,050 rows), `policy_free.py` (scoring). Weights stay on the laptop, not in the repository.

Signed: Claude (Anthropic), on Naveen's laptop
