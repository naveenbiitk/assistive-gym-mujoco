# A brief with tape tabs, put on by feel: it holds on 95 % of 100 new people, but its strip hangs 13 cm too low

Hub card #356, the task comes from Dot (dot-tasks PR 89). MuJoCo 4.2.0, simulation. Plan, marks and the exact rule for "good": [BRIEF_PLAN.md](BRIEF_PLAN.md); the plan of each test was pushed before it ran.

**In short.** The first test showed that the brief slid off people thicker than 1.1 times the usual. With longer big sizes it holds. Three of the four marks of the second test are met; the third is missed by half a point.

**The brief is not worn right yet.** "Good" asks that it is closed, holds for four seconds and presses with at most 10 N. It does not ask where the strip between the legs is. Codex's review pointed at this gap, so we measured it: in the good runs the middle of the strip hangs 13 cm under the body (middle value; 8 to 19 cm in most runs), with the old, shorter brief 9 cm. A real brief lies against the body there. So this result says "the closing works and holds", not "the brief fits". The next version (card #377) gets this as a mark.

## Second test: longer big sizes

**Problem before.** On a thick person pulling the brief up ends early, when the hands feel 3.5 N. The tabs then end level with the widest place of the hips, and the brief slides down. We took the strip for too short. That is not the cause: it hangs loose under the body even then. More likely it is caught between the thighs (not tested on its own).

**What changed,** two things at once, so the test cannot say which of them helps. A bigger size now gets longer 1.6 times as fast as it gets wider, before half as fast. The tabs are worn at most 4.5 cm above the widest place of the hips, so that the hands stay clear of the forearms.

**How it works now** (people 2000 to 2099, never used before, each once in each way, on `onboard`; no run stopped with an error)

| | Old brief | New brief |
|---|---:|---:|
| Exact measures | 88 % (88 of 100) | **95 % (95)** |
| Up to 2 cm wrong, touches the hips first | 70 % (70) | **89 % (89)** |
| Thicker than 1.1, exact (39 people) | 77 % (30) | **95 % (37)** |
| Thicker than 1.1, 2 cm wrong | 41 % (16) | **82 % (32)** |
| Up to 1.1, exact (61 people) | 95 % (58) | 95 % (58) |
| Up to 1.1, 2 cm wrong | 89 % (54) | 93 % (57) |

| Mark | Result | |
|---|---|---|
| 1. exact measures: good for at least 85 % | 95 % | pass |
| 2. 2 cm wrong, touching first: at least 80 % | 89 % | pass |
| 3. thicker than 1.1, both ways together: at least 30 points more, and p < 0.01 | 29.5 points (59 % to 88 %); 23 people better, 3 worse, p = 0.00009 | **missed by half a point** |
| 4. up to 1.1, both ways together: at most 5 points fewer | 2 points more | pass |

**Positive.** The old brief did better here than in the first test (88 % instead of 77 % with exact measures), because these 100 people are other people; that is why both briefs were run on the same ones.

**What still goes wrong** (16 of 200 runs with the new brief): 10 times over 10 N, mostly a little and while the left wing goes round, and 6 times the brief slides down.

## First test

**Problem before.** Our first brief was a soft strip of cloth. It stretched by up to 14 %, was held by simple links and looked solved for everybody. Then we found that the front hands passed through the person's forearms: the simulator works out no force between two bodies that are both held in place, so it showed 0 N.

**What changed.**
- **Shape:** curved leg openings, narrow between the legs, wings, a heavier core, elastic at the legs and the waist, seven sizes.
- **Tabs:** a stiff strip on each rear wing with six patches of hooks. A patch sticks where the tab is pressed on and opens when it is peeled. In the hand a tab comes off straight at 3.1 N, holds 7.3 N along the waist and sticks again after it was half off (one person, `peel_check.txt`).
- **By feel:** the hands pull the front and the wings until they feel 0.8 N, give way above 1.4 N and press each tab on with 0.8 N.
- **Hands:** the distance to the person is measured. More than 2 mm inside is a failure, and the hands keep 2 cm away from the arms.

**How the first version worked** (one test on the laptop, people 1000 to 1099)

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

**Why it falls off.** Nearly all misses are one thing: the last hands let go and the brief slides down. In the table of the program some of them read "over 10 N", because the falling brief hits the feet. The band holds by its pull round the hips alone, about 5 N. On thick people the tabs end level with the widest place of the hips instead of above it.

**Two more checks with the first version** (same 100 people, `results/test_also.csv`): measures 1 cm wrong without touching first 79 % (79), with touching 78 % (78). Feet together instead of apart 72 % (72).

## Limits

- Four ideal grippers, no robot arms: Naveen wants the task first without robots.
- The person is made of capsules, with legs like tubes, holds a bar, lifts one leg on request and does not move otherwise.
- How strongly the hooks hold (0.5 N to peel, 4 N to drag, per patch) and the stiffness of the elastic are assumed.
- **The strip hangs 8 to 19 cm under the body** (hips' height minus the hips' radius minus the strip's height, from the rows; checked on one person: 135 and 136 mm).
- **A hook patch sticks when the cloth is up to 9 mm from the tab.** With at most 3 mm, three of three practice people were still good, with 4 to 6 instead of 5 to 6 patches on each side. Stricter from card #377 on.
- **Old body.** On the body with real legs, feet and buttocks (card #375) this brief is good for only 45 % (18) of 40 practice people instead of 88 % (35), and 52 % (21) instead of 90 % (36) with wrong measures and touching first: the strip rubs on the thicker thighs. Card #377.
- "Stays on" means 4 seconds of standing still. Walking, sitting and leaking are not looked at.
- The height of the hips is not felt, only their front and back.

Rows: `results/test2.csv` (second test), `results/practice_longer.csv`, `results/test.csv`, `results/test_blind.csv`, `results/practice_last.csv`, `results/practice_without_feeling.csv`. Clip: `python -m tools.brief.clip`.

Signed: Claude (Anthropic), on Naveen's laptop
