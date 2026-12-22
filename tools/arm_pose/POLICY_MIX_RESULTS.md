# Some training people in the standard arm pose: no gain, dropped (practice people only)

MuJoCo simulation. Hub card #299. No test on new people.

**Verdict: negative.** The policy does not win the standard pose back, and by the benchmark's rule it is worse.

**Problem before.** Training with independent arm poses helps almost everywhere, but not in the standard pose 90/45 (#283).

**What changed.** The same 26 training people, but 8 of them get the pose 90/45. Teacher, rounds and seed as in card #289.

**How it works now** (practice people 286000-286007, five robots, seven poses, 280 runs each, on `onboard`; first number: sleeve at least 60 % up at the end, second: dressed by the benchmark's rule, both never above the contact limit):

| Arm pose, of 40 | policy of #289 | with 8 standard-pose people |
|---|---:|---:|
| 75/30 | 10 / 15 | 17 / 18 |
| 90/30 | 25 / 32 | 22 / 24 |
| 105/30 | 30 / 34 | 24 / 27 |
| 112/30 | 23 / 28 | 20 / 22 |
| **90/45, the standard pose** | **32 / 37** | **31 / 33** |
| 105/45 | 21 / 29 | 29 / 31 |
| 90/60 | 11 / 12 | 13 / 13 |
| all, of 280 | 152 / 187 | 156 / 168 |
| people better / worse | | 4 / 4 and 2 / 6 |

Runs above the limit: 57 instead of 50.

**Reading.** With the same number of training people, poses are only traded against each other. 84 of 130 at the end of training looked better than #289's 77, but those were other practice people; on the same people nothing is left of it.

**Limits.** One training seed each, eight practice people.

Rows: `results/policy_mix_dev.csv`.

Signed: Claude (Anthropic), on Naveen's laptop
