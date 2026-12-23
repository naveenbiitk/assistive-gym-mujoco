# A brief with tape tabs, put on by feel: good for 77 to 82 % of 100 new people, 14 % without feeling

Hub card #356, the task comes from Dot (dot-tasks PR 89). MuJoCo 4.2.0, simulation. Plan, marks and the exact rule for "good": [BRIEF_PLAN.md](BRIEF_PLAN.md), pushed before the test. One test on the laptop, people 1000 to 1099, each once in each way.

**Problem before.** Our first brief was a soft strip of cloth. It stretched by up to 14 %, was held by simple links and looked solved for everybody. Then we found that the front hands passed through the person's forearms: the simulator works out no force between two bodies that are both held in place, so it showed 0 N.

**What changed.**
- **Shape:** curved leg openings, narrow between the legs, wings, a heavier core, elastic at the legs and the waist, seven sizes.
- **Tabs:** a stiff strip on each rear wing with six patches of hooks. A patch sticks where the tab is pressed on and opens when it is peeled. In the hand a tab comes off straight at 3.1 N, holds 7.3 N along the waist and sticks again after it was half off (one person, `peel_check.txt`).
- **By feel:** the hands pull the front and the wings until they feel 0.8 N, give way above 1.4 N and press each tab on with 0.8 N.
- **Hands:** the distance to the person is measured. More than 2 mm inside is a failure, and the hands keep 2 cm away from the arms.

**How it works now**

| Of 100 new people | Good | Fell off after letting go | Over 10 N while putting on | Hand touched the person, tab did not stick |
|---|---:|---:|---:|---:|
| **by feel, exact measures** | **77 % (77)** | 19 | 4 | 0 |
| measures up to 2 cm wrong | 45 % (45) | 32 | 19 | 4 |
| **the same, but it touches the hips first** (8 s) | **82 % (82)** | 17 | 1 | 0 |
| without feeling, exact measures | 14 % (14) | 62 | 20 | 4 |

| Mark | Result | |
|---|---|---|
| 1. by feel good for at least 85 % | 77 % | **missed** |
| 2. at least 40 points better than without feeling | 63 points; 66 better, 3 worse, p = 2e-16 | pass |
| 3. touching first at least 15 points better when measures are wrong | 37 points; 42 better, 5 worse, p = 3e-8 | pass |
| 4. with wrong measures good for at least 60 % | 82 % | pass |

**Positive, but not for thick people.**

| Thickness, times the usual | By feel | Wrong by 2 cm, touches first |
|---|---:|---:|
| under 1.1 (67 people) | 94 % (63) | 100 % (67) |
| 1.1 to 1.25 (33 people) | **42 % (14)** | **45 % (15)** |

In the last practice thick people had looked fine (16 of 17), so the practice number, 92 %, was too good.

**Why it falls off.** Nearly all misses are one thing: the last hands let go and the brief slides down. In the table of the program some of them read "over 10 N", because the falling brief hits the feet. The band holds by its pull round the hips alone, about 5 N. On thick people the strip between the legs is too short for the way it has to go, and it pulls the band down.

**Limits**
- Four ideal grippers, no robot arms: Naveen wants the task first without robots.
- The person is made of capsules, holds a bar, lifts one leg on request and does not move otherwise.
- How strongly the hooks hold (0.5 N to peel, 4 N to drag, per patch) and the stiffness of the elastic are assumed.
- "Stays on" means 4 seconds of standing still. Walking, sitting and leaking are not looked at.
- The height of the hips is not felt, only their front and back.

Rows: `results/test.csv`, `results/test_blind.csv`, `results/practice_last.csv`, `results/practice_without_feeling.csv`. Clip: `python -m tools.brief.clip`.

Signed: Claude (Anthropic), on Naveen's laptop
