# Sleeve off, real US body sizes: plain copying of our script (hub card 470)

**In short.** Three networks that copy our script for thick bodies take the sleeve off for 82, 71 and 77 % of 282 new people at no more than 10 N; the script has 74 %, PPO 80, 79 and 60 %. At 15 N they have 94, 84 and 88 %, the script 93 %. **The three together show no difference to the script at 10 N (training 1 alone is 8.5 points ahead of it), at 15 N they are 4.5 points behind it, and two of the three press very hard more often.** Real sizes get no verdict (hub card 470); this is what stands beside the usual body's.

Simulation, MuJoCo 4.2.0, physics step 0.005 s, true friction, dry skin, Nano. Bodies as thick as US adults (repaired body, card 453), five robots, four postures, the arm told 2 cm wrong, everything with the slow-down rule (3 cm).

- **Problem before.** In sleeve off on real sizes no copying method had a number. The copies of the usual body learned from another script and another body.
- **What changed.** Three trainings, each from its own 1,004 to 1,096 runs of `script, thick bodies|slow=0.03`, of which only the good ones count: 588, 547 and 514. Of the first two 33 and 47 were kept back to measure how well the network copies, so 555, 500 and 514 were learned from. The hand goes on for a second when the arm seems to be out (`|further=1`, as on the usual body).
- **Fixed before a copying network met these people:** the people, the methods and the comparisons (card 470, comment of 26 December, 17:54). The results of the script and of PPO on them were known by then (card 446). All three trainings are reported.

## The test, once: 300 people (602000 to 602299)

No copying network had met them. Script and PPO are the stored rows of card 446's test of the same people on the same computer; ten of the script's runs were done again first and came out the same. For 18 people the sleeve was not on at the start; they are left out for all methods.

| of 282 | good at 10 N | at 15 N | sleeve still on | over 15 N | over 20 N | largest force |
|---|---:|---:|---:|---:|---:|---:|
| script for thick bodies (the teacher) | 73.8 % (208) | 93.3 % (263) | 3 | 17 | 3 | 25 N |
| **copying, training 1** | **82.3 % (232)** | 93.6 % (264) | 2 | 16 | 6 | 32 N |
| **copying, training 2** | **70.9 % (200)** | 84.4 % (238) | 15 | 38 | 24 | 52 N |
| **copying, training 3** | **77.0 % (217)** | 88.3 % (249) | 3 | 30 | 17 | 57 N |
| PPO, training 1 | 80.1 % (226) | 95.7 % (270) | 8 | 4 | 1 | 21 N |
| PPO, training 2 | 79.1 % (223) | 91.5 % (258) | 21 | 7 | 3 | 21 N |
| PPO, training 3 | 60.3 % (170) | 82.3 % (232) | 33 | 21 | 2 | 21 N |

Differences in points, 95 % interval over people:

| | at 10 N | at 15 N |
|---|---:|---:|
| 1. copying, three together, against the script | +3.0 (-2.1 to +8.0) | **-4.5 (-8.0 to -1.0)** |
| 2. training 1 against the script | +8.5 (+2.6 to +14.4) | +0.4 (-3.5 to +4.2) |
| training 2 against the script | -2.8 (-9.2 to +3.5) | -8.9 (-13.6 to -4.1) |
| training 3 against the script | +3.2 (-2.6 to +9.0) | -5.0 (-9.5 to -0.4) |
| 3. copying, three together, against PPO, three together | +3.5 (-0.9 to +8.0) | -1.1 (-4.0 to +1.9) |

4. By the girth of the upper arm, all trainings of a method together, good at 10 / 15 N:

| | people | script | copying | PPO | copying against the script at 10 N | at 15 N |
|---|---:|---:|---:|---:|---:|---:|
| under 30 cm | 78 | 72 / 97 % | 85 / 94 % | 79 / 90 % | +12.8 (+3.4 to +22.2) | -3.0 (-7.5 to +1.5) |
| 30 to 34 cm | 86 | 65 / 92 % | 74 / 85 % | 72 / 91 % | +8.9 (-1.2 to +19.1) | -7.0 (-14.2 to +0.2) |
| 34 to 38 cm | 83 | 86 / 92 % | 77 / 89 % | 71 / 90 % | -8.8 (-16.7 to -1.0) | -2.4 (-9.3 to +4.5) |
| 38 cm and more | 35 | 71 / 91 % | 66 / 85 % | 67 / 88 % | -5.7 (-19.8 to +8.3) | -6.7 (-17.6 to +4.3) |

## What stands behind it (looked at afterwards)

- **The script presses in its first move:** of its 72 runs over 10 N, 39 have their largest force while the hand goes down to the sleeve, 33 in the pull. In 53 of the 126 cases in which a copy is good and the script is not, the script was over 10 N in that first move.
- **When the copies press is not known.** Their rows call the whole run "pull", so they cannot tell a first move from a later one. An earlier comment on the card said that copies never press in the first move; that was read from this column and is not shown.
- **Very hard presses:** over 20 N are 47 of the copies' 846 runs (6 %), 3 of the script's 282 (1 %), 6 of PPO's 846 (under 1 %). In five runs of training 2 also the robot's own arm presses with more than 10 N; no other method has one.
- **One training is not the method:** the three copies lie 11 points apart at 10 N, PPO's three 20.

## What this does not say

- Not that copying is better than its script. Only training 1 is ahead at 10 N, it was one of three comparisons of this kind and no correction was made for that.
- The gentler script of card 473 was made for that first move. It was tested on other people and does not stand here; against it the copies' gain may be gone. The copies learned from the script before that change.
- **Diffusion Policy was tried in practice and not tested here:** with both repairs its first training had 41 % at 10 N and 66 % at 15 N of 29 used people, under the half that the rule asked for.
- The copies learned from runs of the laptop and were tested on the Nano. In practice (96 used people, laptop) they had 78, 73 and 79 % at 10 N, the script 76 %.
- The intervals are about other people, not about other trainings.

Rows: `results/copying_off_real/test_602000-602299.csv` (code ac9e2c9), the ten runs done again: `same_nano.csv`; script and PPO: `results/ppo_off_real/test_602000-602299_repaired_body*.csv` of branch `card-446-off-real-test`. Networks: SHA-256 in `policies/SHA256SUMS_sleeve_off_real_sizes_copying`.

Again: `ASSISTIVE_BODY=real ASSISTIVE_FRICTION=true python -m tools.compare.run --step 0.005 --task "sleeve off" --sizes real --start way --people 602000-602299 --methods "copy=tools/compare/policies/sleeve_off_real_sizes_copied0.npz|slow=0.03|further=1" --out rows.csv`, and so on for 1 and 2.

Recounted by Codex (gpt-6.3-astra) from the rows: holds, with the changes it asked for (two numbers, the sentences about when the copies press, the intervals at 15 N by girth).

Signed: Claude (Anthropic), on Naveen's laptop
