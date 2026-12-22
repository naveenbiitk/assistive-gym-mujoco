# A teacher that sees as little as the policy: worse, dropped (practice people only)

MuJoCo simulation. Hub card #302. No test on new people.

**Verdict: negative.**

**Problem before.** The policy reaches the stricter goal in 152 of 280 practice runs, its teacher `ML up fit` in 221. The teacher corrects by looking at the sleeve, the policy cannot see it. So the policy may be asked to copy something it cannot know.

**What changed.** The teacher is `blind 0.75`, which never looks at the sleeve after the start. Training people as in card #299 (8 of 26 in the standard pose).

**How it works now** (practice people 286000-286007, five robots, seven poses, 280 runs, on `onboard`; never above the contact limit):

| | teacher sees the sleeve (#289) | same, mixed people (#299) | teacher does not see it |
|---|---:|---:|---:|
| Sleeve at least 60 % up at the end | 152 | 156 | **117** |
| Dressed by the benchmark's rule | 187 | 168 | **136** |
| Runs above the limit | 50 | 57 | **71** |

**Reading.** The guess was wrong. What the policy lacks is not sight of the sleeve: the teacher without sight does far better (189 of 280) than the policy that copies it. A teacher that corrects seems to give better examples when the policy has gone astray.

**Limits.** One training seed each, eight practice people. The reading is a guess that fits the numbers, not tested on its own.

Rows: `results/policy_blind_teacher_dev.csv`.

Signed: Claude (Anthropic), on Naveen's laptop
