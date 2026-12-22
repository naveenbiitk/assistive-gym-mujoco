# Map: where the old script and the first policy stop working (exploratory)

MuJoCo simulation, five robot models, hub card #271. **A map, not a test:** 6 people (seeds 5400-5405), each at 6 body sizes, 5 elbow bends and 4 arm heights, with 5 robots: 30 runs per method in each cell of pose and size, 7,200 in all. No plan with marks, so no claim rests on a single cell.

**What was mapped.** The script `adaptive` and the 13-body policy of PR 34. Both are older than the script of PR 41 and the policy of card #283. "Good" means dressed by the benchmark's own rule and never above the robot's contact limit.

## Good runs, of those where the robot found a start pose (in brackets: no start pose, of 180)

**Script**

| elbow / raised, degrees | 30 | 45 | 60 | 75 |
|---|---:|---:|---:|---:|
| 60 | 69/180 (0) | 137/180 (0) | 164/180 (0) | 60/110 (70) |
| 75 | 35/180 (0) | 143/174 (6) | 147/180 (0) | 47/96 (84) |
| 90 | 76/180 (0) | 104/180 (0) | 107/168 (12) | 30/98 (82) |
| 105 | 106/180 (0) | 135/180 (0) | 109/163 (17) | 42/124 (56) |
| 120 | 114/180 (0) | 133/180 (0) | 97/165 (15) | 22/142 (38) |

**Policy**

| elbow / raised, degrees | 30 | 45 | 60 | 75 |
|---|---:|---:|---:|---:|
| 60 | 26/180 (0) | 89/180 (0) | 108/180 (0) | 4/110 (70) |
| 75 | 20/180 (0) | 123/174 (6) | 116/180 (0) | 2/96 (84) |
| 90 | 52/180 (0) | 116/180 (0) | 40/168 (12) | 0/98 (82) |
| 105 | 70/180 (0) | 107/180 (0) | 29/163 (17) | 1/124 (56) |
| 120 | 39/180 (0) | 71/180 (0) | 32/165 (15) | 2/142 (38) |

**By body size** (1.00 is the usual body)

| | 0.80 | 0.88 | 0.96 | 1.04 | 1.12 | 1.20 |
|---|---:|---:|---:|---:|---:|---:|
| Script, arm raised 30 to 60 | 264/450 | 251/450 | 330/450 | 323/444 | 271/434 | 237/422 |
| Script, standard pose 90/45 only | **6/30** | **10/30** | 18/30 | 19/30 | 23/30 | 28/30 |
| Policy, arm raised 30 to 60 | 156/450 | 200/450 | 228/450 | 203/444 | 162/434 | 89/422 |
| Policy, standard pose 90/45 only | 15/30 | 13/30 | 21/30 | 21/30 | 25/30 | 21/30 |

## Reading
1. **An arm raised 75 degrees is out of reach.** In 330 of 900 starts per method no start pose was found, and the policy managed 9 of the other 570 runs.
2. **A low arm (30 degrees) is hard for both.** PR 41 changes the script there.
3. **Small bodies fail in the standard pose.** At size 0.80 the script dressed 6 of 30; in the other 24 the sleeve did not go on, without too much force. PR 34 already had a weaker result at size 0.9 (85 of 150). Nothing smaller was tested, and the later tests over arm poses used sizes 0.92 to 1.08. The next step is to try the newer script there.
4. **Large bodies are pressed harder.** Median peak force of the script, arm raised 30 to 60: 1.2 N at size 0.80, 7.4 N at 1.20; of the policy 2.2 N and 14.2 N.

## Limits
Six people only, none with tremor. No sway of the pose. One training run of the policy. The policy was trained on sizes 0.88 to 1.12, so 0.80 and 1.20 are outside its training. No second agent has reviewed this.

**Files.** `results/arm_pose_map.csv` (7,200 rows), `map_table.py` (tables). Runs: `robots.py` at commit c93f591, `--people 5400-5405 --sway 0 --sizes 0.80 … 1.20`, on `onboard`.

Signed: Claude (Anthropic), on Naveen's laptop
