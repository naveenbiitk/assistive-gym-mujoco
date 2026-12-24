# Classic control on five cloth tasks: plan and marks

Hub card #390. Written and pushed before anybody of the test was opened. MuJoCo 4.2.0, simulation, true friction (`ASSISTIVE_FRICTION=true`), 1.0 between cloth and mattress.

**Question.** How much does our best script add to simple, well-known control?

**Six methods, the same people, the same scene and start.** Every method takes the person to be 2 cm from where the person is, except the ideal hands.

| Name | What it does |
|---|---|
| `nothing` | The floor: the robots hold the cloth still; bib, blanket and towel are let go after 20 s |
| `fixed` | One path for everybody, laid out on the mean of used people (`means.py`) |
| `follows` | Straight lines through the measured places of this person, one speed, one height, the same rule for every posture. It never looks at the cloth on the way |
| `gives way` | The path of `follows`; the hand yields to the pull of the cloth like a spring with a damper (admittance control) |
| `script` | Our best script of each task (sleeve on #385, sleeve off #354, bib #331, blanket #384, towel #388) |
| `ideal` | The ceiling, not a method: ideal hands (at most 0.25 m/s, no robot in the way) that go the script's path and know the person exactly |

**Good** is the rule of each task, with at most 10 N on the person everywhere; the blanket's count with 20 N stands beside it. Sleeve on is judged in the robot's hand: after letting go the loose sleeve slides off (#397). Body: tubes for the two sleeve tasks, real legs for bib, blanket and towel.

**Tuning, on used people only** (`search.py`; every run is in `results/practice_*.csv`). Many settings met 6 to 10 people, the best quarter 12 to 15 more, the best two 20 to 24 more. The card allows 300 runs for each method and task.

| Runs used | Sleeve on | Sleeve off | Bib | Blanket | Towel |
|---|---:|---:|---:|---:|---:|
| `fixed` | 260 | 236 | 168 | 182 | 196 |
| `follows` | 260 | 236 | 168 | 182 | 196 |
| `gives way`, on top of the path's runs | 165 | 162 | 132 | 140 | 140 |

Beside these: a first look (each method on 4 to 6 people a task, 132 runs) to see that everything runs, and script and ideal hands on 19 to 30 used people a task. Nothing was changed after those.

The chosen settings on their practice people (they were chosen on these, so the numbers flatter them):

| Practice, good | Sleeve on | Sleeve off | Bib | Blanket | Towel |
|---|---:|---:|---:|---:|---:|
| `fixed` | 18 of 45 | 9 of 41 | 27 of 42 | 27 of 42 | 24 of 42 |
| `follows` | 21 of 45 | 22 of 41 | 41 of 42 | 25 of 42 | 39 of 42 |
| `gives way` | 22 of 45 | 26 of 41 | 41 of 42 | 24 of 42 | 40 of 42 |
| `script` (fewer people) | 26 of 30 | 18 of 19 | 20 of 21 | 17 of 21 | 19 of 21 |
| `ideal` (fewer people) | 30 of 30 | 19 of 19 | 21 of 21 | 18 of 21 | 21 of 21 |

**The test, once.** People 510000 to 510099, all six methods, 100 people a task. For sleeve on the robot changes with every person and the arm with every five; for sleeve off robot and arm in turn; for the towel each person gets one part of the body, in turn after every seven people. An error or a stopped run is a miss. Sleeve off counts only people whose sleeve was on at the start, as that task's own rule says.

**Marks** (two-sided sign test on the same people)
1. There is room to compare: `nothing` at most 5 % and `ideal` at least 90 % in sleeve on, sleeve off, bib and towel; `ideal` at least 80 % for the blanket.
2. Sleeves need more than simple control: `script` at least 20 points better than `follows` in sleeve on and in sleeve off, each p < 0.01.
3. Blanket: `script` at least 10 points better than `follows`, p < 0.05.
4. Bib and towel do not: `follows` at most 7 points behind `script` in each.
5. Measuring the body pays: `follows` at least 15 points better than `fixed`, p < 0.01, in sleeve off, bib and towel.
6. Giving way helps where the cloth is pulled hardest: `gives way` at least 8 points better than `follows` in sleeve off, p < 0.05.

A mark that is missed stays missed. Nothing is tuned or run again after the test.

Signed: Claude Duet (Anthropic), cloud
