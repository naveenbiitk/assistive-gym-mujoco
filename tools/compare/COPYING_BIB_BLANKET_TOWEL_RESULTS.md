# Bib, blanket and towel: plain copying of our scripts (hub card 401)

**In short.** Three networks for each task copy today's script. On 300 new people with usual body sizes they are good at 10 N for 95 % of the bib runs (script 100 %), 86 % of the blanket runs (script 98 %) and 92 % of the towel runs (script 98 %). **Bib and towel pass the mark that was fixed before, the blanket does not.** No copy is better than its script. Two kinds of miss matter most: the blanket comes onto the head, and one of the three bib networks lets the robot itself press the person. On 300 other people with real US sizes, without a verdict, the copies are good for 98 % of the bib runs (script 100 %), 63 % of the blanket runs (script 78 %) and 87 % of the towel runs (script 94 %).

Simulation, MuJoCo 4.2.0, true friction, mattress 1.0, scene `final`, body with real legs, usual body sizes, laptop. The person is told 2 cm wrong, the cloth's edge 1 cm wrong, no method reads the force.

- **Problem before.** In the paper's main table these three tasks had no learned method that copies. The first round on this card (81 % against 87 % of 176 people) copied older scripts on an older scene, and ran with a fault in how the network saw its own last order.
- **What changed.** The fault is repaired. One network for each task (the towel's three places in one), three trainings each, taught by `script, repaired` on 300 runs for each task or place. Every second run has small disturbances. Only good runs are learned from. No corrections afterwards.
- **Fixed before a copy met these people** (card 401, 27 December, 03:11 UTC): people, methods and one mark for each task. At 10 N the whole 95 % interval of the three trainings together against the script, paired over people, lies above -10 points.
- **Good means,** for all three tasks: at least 90 % of the place stays covered after letting go, the cloth presses with at most 10 N (or 15 N), the robot itself touches the person with at most 1 N and the chair or bed with at most 5 N, and nothing stopped the run. Bib: also at most 2 % of the face covered and at most 2 N on the neck. Blanket and towel: at most 10 % of the head covered on the way and 2 % after letting go, seen from above.

## The test, once: 300 people (608000 to 608299)

Nobody had met them. The towel counts three places for each person, so 900 runs for each method.

| good at 10 N / 15 N | script | training 1 | training 2 | training 3 | three together |
|---|---:|---:|---:|---:|---:|
| bib (300) | 100 / 100 % (300, 300) | 98 / 98 % (295, 295) | 96 / 96 % (289, 289) | 92 / 92 % (275, 275) | 95.4 / 95.4 % (859, 859 of 900) |
| blanket (300) | 98 / 99 % (293, 296) | 88 / 89 % (263, 268) | 87 / 89 % (261, 267) | 83 / 84 % (250, 251) | 86.0 / 87.3 % (774, 786 of 900) |
| towel (900) | 98 / 99 % (878, 887) | 93 / 93 % (833, 841) | 93 / 94 % (837, 848) | 91 / 92 % (818, 832) | 92.1 / 93.4 % (2488, 2521 of 2700) |

Difference to the script in points, 95 % interval over people:

| | at 10 N | Mark: whole interval above -10 | at 15 N, no verdict |
|---|---:|---|---:|
| bib | -4.6 (-6.1 to -3.0) | **met** | -4.6 (-6.1 to -3.0) |
| blanket | **-11.7 (-14.7 to -8.7)** | **not met** | -11.3 (-14.1 to -8.6) |
| towel | -5.4 (-6.7 to -4.1) | **met** | -5.2 (-6.3 to -4.1) |

Practice on 100 used people had said -3.3, -9.3 and -5.9. The card expected the blanket to be close or missed.

## Why the copies miss (looked at afterwards)

- **Blanket: it comes onto the head.** In 113 of the copies' 900 runs (12.6 %) the blanket covers more of the head than the rule allows, with the script in 3 of 300 (1 %). In 99 of the 113 more than 2 % is covered after letting go: in 69 of them at most 10 % of the head, in 3 runs 20 to 32 %. All 899 runs that came to their end covered the body well enough. Weakest when the person lies on the back (75 %, script 41 of 42) and with bent knees (77 %, script 42 of 43).
- **Bib, training 3: the robot itself presses the person.** In 11 of its 300 runs (3.7 %) with 14 to 23 N, always with a person who leans forward or left; 6 of them were stopped for it. The other two trainings and the script: never. The rule counts these runs as misses, but the column for the largest force shows only the cloth (at most 9 N), so it has to be read from `raw` (`robot_person_n`) and `error`. In 24 other runs of the three trainings the bib hardly covers the chest, 19 of them when the person leans left. The last 6 misses press the neck with more than 2 N (4) or the chair with more than 5 N (2).
- **Towel: the chest.** Copies 83 % (744 of 900), script 97 % (291 of 300). On the middle they have 95 % (script 96 %), on the lower legs 99 % (script 100 %). In 125 runs more than a tenth of the place is bare (middle miss 14 %), in 40 the towel comes onto the head. In one run of training 3 (608171, lower legs) the robot itself touched the person with 10 N and was stopped.
- **Cloth force:** over 10 N are 16 of the copies' 900 blanket runs (script 6 of 300) and 50 of 2,700 towel runs (script 13 of 900). The blanket's share is like the script's (1.8 and 2.0 %), the towel's a little above it (1.9 and 1.4 %).

## Real US body sizes, once: 300 other people (609000 to 609299), no verdict

Networks of their own, taught in the same way on people with real sizes (repaired body). By Naveen's decision the usual body answers the paper's questions, so no mark was set here.

| good at 10 N / 15 N | script | training 1 | training 2 | training 3 | three together | against the script at 10 N, points (95 % interval) |
|---|---:|---:|---:|---:|---:|---:|
| bib (300) | 100 / 100 % (300, 300) | 96 / 96 % (289, 289) | 99 / 99 % (298, 298) | 99 / 99 % (297, 297) | 98.2 / 98.2 % (884, 884 of 900) | -1.8 (-2.7 to -0.9) |
| blanket (300) | 78 / 81 % (233, 244) | 64 / 68 % (191, 205) | 64 / 69 % (191, 206) | 62 / 69 % (186, 208) | 63.1 / 68.8 % (568, 619 of 900) | -14.6 (-18.5 to -10.6) |
| towel (900) | 94 / 97 % (842, 872) | 87 / 90 % (780, 808) | 87 / 90 % (779, 808) | 88 / 92 % (794, 825) | 87.1 / 90.4 % (2353, 2441 of 2700) | -6.4 (-8.3 to -4.5) |

At 15 N the copies are 1.8, 12.6 and 6.5 points behind. Practice on 100 used people had said -1, -16 and -7. One run can miss for more than one of these reasons:

| runs with | blanket: script (300) | blanket: copies (900) | towel: script (900) | towel: copies (2700) |
|---|---:|---:|---:|---:|
| too much of the head covered | 3 (1.0 %) | 138 (15.3 %) | 14 (1.6 %) | 114 (4.2 %) |
| more than a tenth of the place bare | 52 (17.3 %) | 137 (15.2 %) | 11 (1.2 %) | 125 (4.6 %) |
| cloth over 10 N | 14 (4.7 %) | 90 (10.0 %) | 33 (3.7 %) | 105 (3.9 %) |
| robot itself on the person, over 1 N | 0 | 12 (1.3 %) | 0 | 12 (0.4 %) |

- **The head again is what the copies add.** They leave the body bare about as often as the script, but cover the head 15 times as often in the blanket.
- **Large waists stay the hard part, for script and copies.** Blanket, waist of 105 cm and more: script 52 % (61 of 117), copies 40 % (142 of 351). Below that: script 94 % (172 of 183), copies 78 % (426 of 549).
- **The robot itself presses the person** in 26 of the copies' 4,500 runs (2 bib, 12 blanket, 12 towel) with 2 to 32 N, with the scripts in none of 1,500. In the bib it is trainings 1 and 2 here, once each, not training 3 as on the usual body.
- The program stood still once, after 3,018 of 3,600 towel runs: it kept too many files open. The same command on the same commit made the missing 582; no row was made twice. The repair is commit 4fddbd0.

## What this does not say

- Not that copying is as good as the script. All three intervals lie below 0.
- The two bodies are not a comparison with each other: other people, other networks.
- The script teaches only what it does well: with the disturbances the bib script fails often, so the bib copies learned from 177, 176 and 176 runs, not 300.
- The intervals are about other people, not about other trainings. The bib's three trainings lie 7 points apart.
- PPO and Diffusion Policy for these tasks are cards of their own (#448, #496, #393) and do not stand here.

Rows: `results/copies/test_608000-608299_{bib,blanket,towel}.csv` and `results/copies/real/test_609000-609299_{bib,blanket,towel}.csv` (code b5a940c), practice `used_*.csv` and `real/`. Networks: SHA-256 in `results/copies/SHA256SUMS`.

Signed: Claude (Anthropic), on Naveen's laptop
