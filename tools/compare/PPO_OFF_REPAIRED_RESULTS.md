# Sleeve off, real US body sizes: PPO taught on the repaired body (hub card 474)

**In short.** Three new trainings of PPO take the sleeve off well for 96, 85 and 91 % of 279 new people at 10 N (99, 96, 96 % at 15 N). Together that is 90.8 %, the three networks before had 76.5 %, our script for thick bodies 75.3 %, our gentler script 86.0 %. **All three marks fixed before the test are met.** The lead over the gentler script is small (+4.8 points, 95 % interval 0.5 to 9.1) and there is none at 15 N.

Simulation, MuJoCo 4.2.0, physics step 0.005 s, true friction, sleeve off, real US sizes on the repaired body (`real, measured chest`), the sleeve put on by `way` (`--start way`), slow-down rule 3 cm/s, laptop. The arm is told 2 cm wrong. *Good* means: the sleeve is off and nothing pressed the person with more than 10 N (or 15 N).

- **Problem before.** The three networks of card 446 were uneven (80, 79, 60 % of 282 new people) and had no lead over the script (74 %). They had learned on the body before its repair, whose arms pressed into the chest, from an old start, and had never met anybody whose sleeve pressed with more than 5 N before the robot came. On real sizes that is a quarter of the people.
- **What changed.** (1) The repaired body and the start of the test. (2) People whose sleeve presses up to 10 N at the start are in the training. (3) The saved state is chosen by a fixed rule: six states from 500,000 to 1 million steps run on 100 used people, the one with the most good runs at 10 N is taken, the later one if equal. Senses, reward, network and number of steps are those of card 446.
- **Positive.**

## The test, once: 300 new people (612000 to 612299)

For 21 of them the sleeve was not on at the start; they are left out for all methods alike. 279 are left, no run ended with an error.

| | 10 N | 15 N | over 10 N | sleeve still on, at most 10 N | largest force |
|---|---:|---:|---:|---:|---:|
| **new PPO, training 1** | **96.1 % (268)** | 98.9 % (276) | 9 | 2 | 17 N |
| **new PPO, training 2** | **84.9 % (237)** | 96.1 % (268) | 33 | 9 | 15 N |
| **new PPO, training 3** | **91.4 % (255)** | 95.7 % (267) | 12 | 12 | 12 N |
| **the three together** | **90.8 % (760 of 837)** | **96.9 % (811)** | 54 | 23 | 17 N |
| PPO of card 446, trainings 1 / 2 / 3 | 81.0 / 83.5 / 64.9 % (226, 233, 181) | 92.5 / 92.5 / 83.2 % (258, 258, 232) | 42, 32, 70 | 11, 14, 28 | 28 N |
| the three together | 76.5 % (640 of 837) | 89.4 % (748) | 144 | 53 | 28 N |
| script for thick bodies | 75.3 % (210) | 91.0 % (254) | 65 | 4 | 40 N |
| gentler script (card 473) | 86.0 % (240) | 97.1 % (271) | 36 | 3 | 23 N |

Differences in points, paired over people (the mean of the three trainings for each person), 95 % interval:

| | at 10 N | Mark | at 15 N |
|---|---:|---|---:|
| new PPO - PPO of card 446 | **+14.3 (10.8 to 17.9)** | 1: whole interval above 0. **Met** | +7.5 (5.2 to 9.9) |
| new PPO - script for thick bodies | **+15.5 (10.2 to 20.9)** | 2: whole interval above 0 at 10 N and above -5 at 15 N. **Met** | +5.9 (2.1 to 9.6) |
| new PPO - gentler script | **+4.8 (0.5 to 9.1)** | 3: whole interval above 0. **Met, narrowly** | -0.2 (-2.6 to +2.1) |
| gentler script - script for thick bodies | +10.8 (6.3 to 15.2) | none; the second block of new people with this lead (card 473: 82 against 72 %) | +6.1 (2.8 to 9.4) |

## Looked at afterwards

| good at 10 N | new PPO (three) | PPO of card 446 (three) | script for thick bodies | gentler script |
|---|---:|---:|---:|---:|
| upper arm under 32 cm | 90 % (314 of 348) | 77 % (269) | 77 % (89 of 116) | 84 % (97) |
| 32 to 38 cm | 94 % (289 of 309) | 76 % (235) | 82 % (84 of 103) | 92 % (95) |
| 38 cm and more | 87 % (157 of 180) | 76 % (136) | 62 % (37 of 60) | 80 % (48) |
| Jaco | 94 % (163 of 174) | 79 % (137) | 48 % (28 of 58) | 79 % (46) |
| Panda | 90 % (152 of 168) | 72 % (121) | 61 % (34 of 56) | 73 % (41) |
| Baxter / PR2 / Sawyer | 96 / 88 / 86 % | 77 / 75 / 80 % | 90 / 93 / 86 % | 92 / 97 / 89 % |

- **Where the lead comes from:** Jaco and Panda. With PR2 and Sawyer the gentler script is ahead.
- **How it misses:** 54 of 837 runs press with more than 10 N, 23 leave the sleeve on without pressing more. The gentler script presses in 36 of 279 and leaves the sleeve on in 3. So PPO presses less often and leaves the sleeve on a little more often.
- **The robot itself** never pressed with more than 1 N in the runs of the new networks. It did so once with the script (27 N) and once with a network of card 446 (22 N).
- 214 of 279 people have a good run with all three new networks (138 with the three before), 4 with none.

## What this does not say

- **Not that PPO is better than the gentler script in general.** The lower end of mark 3 is half a point, at 15 N there is no lead, and training 2 alone is not ahead (-1.1 points, -6.5 to +4.3). The marks were three questions, their intervals are not corrected for that. Mark 3 asked nothing about 15 N.
- **Three trainings only.** The intervals are about other people, not about other trainings; the three lie 11 points apart.
- **They do not know the same.** PPO gets, at every step, the exact force of the cloth on the person, the places of the sleeve's ends and middle, how many rings are still on, which robot it is and how thick the arm is. The scripts plan with the told arm and the sleeve's own points; the gentler script feels only the pull in its own hand. How much the exact force is worth is card 479. Part of the lead may be this knowledge and not the learning.
- **The states were chosen on used people,** among six each. Practice there said 96, 91 and 95 %; the test, 96, 85 and 91 %.
- The training still sees one simulator, one sleeve and no real robot.

Practice before the test, on 96 used people: `results/ppo_off_repaired/used_*.csv`. The test: `results/ppo_off_repaired/test.csv` (code 45420e3). Before it five methods did ten used people again and gave their stored rows (`same_test.csv`). Networks: `policies/sleeve_off_repaired_body_ppo{0,1,2}.npz`, SHA-256 beside them. Codex counted the test again from the rows: same numbers, marks met; its eight points are worked in.

Whether these networks take the place of card 446's in the final test is Naveen's decision.

Signed: Claude (Anthropic), on Naveen's laptop
