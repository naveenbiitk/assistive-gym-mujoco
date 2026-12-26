# Which physics numbers decide our cloth results

Hub card #395. MuJoCo **4.2.0**, simulation only, cloud computer, 23 and 24 December 2026. Plan and reading rules: [PLAN.md](PLAN.md), pushed before the runs (cb367dc). Rows: `results/`.

**Problem before.** Two numbers changed our results a lot, the friction of the cloth and that of the mattress, and both were found by accident. Nobody knew which others matter.

**What was done.** One number at a time was changed in the simulator, for 50 people per task who had all been used before. The five scripts are unchanged and nothing was tuned. The card asks for a search for weak points, so this is **not a test**: no new people and no pass marks.

**Answer.** Three numbers decide the results: **how heavy the cloth is, how much it rubs, and, for the sleeves, how much it stretches.** The time step, the stiffness against bending and the mattress (0.6 to 1.5) do not: no change above 8 points. **No task is safe against all changes.**

## Change in points, 50 people per task

| Number | Sleeve on | Sleeve off | Bib | Blanket | Towel |
|---|---:|---:|---:|---:|---:|
| **Unchanged** | 96 % (48 of 50) | 93 % (43 of 46) | 94 % (47 of 50) | 84 % (42 of 50) | 87 % (131 of 150) |
| Weight, double | **-24** (a) | **-11** (a) | **-42** | **-84** | **-53** |
| Friction, 1.5 times | **-48** | **-13** (b) | **-32** | **-18** | -8 |
| Stretching, twice as stiff | **-18** | **-24** | +2 | -8 | -2 |
| Weight, half | -2 | 0 | +6 | **+12** | +1 |
| Friction, half | +2 | +2 | +6 | +8 | -4 |
| Stretching, half as stiff | +2 | +4 | -4 | 0 | -2 |
| Time step, half | -8 | +2 | 0 | +6 | -3 |
| Mattress 1.5 / 0.6 | | | | -6 / +6 | -3 / -1 |
| Bending, twice / half as stiff | -4 / -6 | -4 / +2 | none in the model | none | none |
| Nothing (friction times 1.001) | -2 | +2 | 0 | +2 | -3 |

Bold: more than 10 points, the card's limit. Sleeve on is judged **in the robot's hand**; after letting go the sleeve falls off everybody (card #397). Body: tubes for the sleeves and the bib, real legs (`ASSISTIVE_BODY=real`) for blanket and towel. Good: the task's rule with at most 10 N on the person.

(a) Not the weight itself, see point 1. (b) 2 better, 8 worse, p = 0.11: not clear with 46 people.

## What is behind it

1. **A heavier sleeve is a stiffer sleeve in MuJoCo.** The edges of the cloth are constraints, and they get stiffer with the mass at their ends: a strip of double weight stretches by 14 instead of 28 %. With double weight but the old stretchiness the sleeve goes on for 96 % (48 of 50) again instead of 72 %, and comes off for 89 % (41 of 46) instead of 83 %. The weight of the sleeve itself hardly matters.
2. **Our cloth stretches far too easily.** A strip 20 cm wide pulled with 5 N gets longer by 28 % (sleeve), 49 % (bib), 17 % (blanket) and 12 % (towel) (`stretch.py`). A polyester fabric of 158 g/m² stretches by 2.3 % under a load 20 times as large (Kawabata test, 490 N/m). With cloth **ten times** as stiff, still 3 % for the sleeve: sleeve on **2 % (1 of 50)**, sleeve off 44 % (4 of 9; for the other people it did not go on first), blanket **28 % (14 of 50)**, towel **67 % (100 of 150)**, bib 92 % (46 of 50). It is not the solver: with half the time step sleeve on gives 2 % (1 of 50) again.
   **This does not prove that the scripts fail on real cloth.** Our triangles become stiff in every direction, while woven cloth stays soft when pulled askew, which it needs at a bent elbow. It does show that both sleeve rates hang on a solver setting that nobody took from real cloth.
3. **Friction hurts early.** At 1.25 times the usual, sleeve on has 74 % (37 of 50, friction 0.49) and the bib 82 % (41 of 50, friction 0.56).
4. **Weight hurts bib and towel within the range of real products.** Bib with 0.63 kg/m²: 68 % (34 of 50). Towel with 0.60: 77 % (115 of 150).
5. **The blanket loses by the 10 N limit, not by the cover.** A blanket of double weight weighs 14.7 N, so 10 N is out of reach. With the task's own limit of 20 N the blanket has 92 to 98 % under every change, also ten times as stiff, except double weight (60 %, 30 of 50).

## Measured or guessed

| Number | Ours | Source | Verdict |
|---|---|---|---|
| Friction on the person | 0.39 sleeve, 0.45 others | Forearm skin on a cotton and polyester fabric: 0.41 to 0.42 dry, 0.53 (men) and 0.61 (women) normally moist, 0.88 to 0.95 wet (1). Other hospital fabrics, dry: 0.27 to 0.38 (2) | **Measured, but only for dry skin.** Normally moist skin lies where sleeve on, bib and blanket lose |
| Weight | sleeve 0.146, bib 0.42, blanket 0.32, towel 0.45 kg/m² | Patient gowns 0.110 to 0.135 (seller, 3); terry 0.32 to 0.63 and cotton blankets 0.30 to 0.34 (card #328); bath towels 0.45 to 0.60 (seller, 4) | Real values, the sleeve a little heavy. **Bibs and towels can be heavier** |
| Stretching | sleeve d = 0.99, others 0.95 | None: settings of the solver | **Guess, and far from real cloth** |
| Bending | sleeve 0.5 N/m, others none | None: weak springs that stand in for it | Guess, hardly matters for the sleeve |
| Mattress | 1.0 | Woven on woven 0.55 to 0.97 (card #384) | Choice, hardly matters between 0.6 and 1.5 |
| Time step | 0.01 s, bib 0.005 s | | Fine enough |

(1) Gerhardt and others, [PMC2607440](https://pmc.ncbi.nlm.nih.gov/articles/PMC2607440). (2) [Lubricants 4(1), 6](https://mdpi.com/2075-4442/4/1/6). (3) [SHD Medical](https://www.shdmedical.co.uk/resources/files/standard-patient-gowns.pdf). (4) [Richard Haworth](https://www.richardhaworth.co.uk/bath-linen/bath-linen-guide). Stretch of the polyester fabric: [PMC6316920](https://pmc.ncbi.nlm.nih.gov/articles/PMC6316920), control sample. No stretch value for hospital cotton was found.

## Which rates the paper can use

| Rate | Holds for | Do not claim |
|---|---|---|
| Blanket, 20 N limit | every change tried except double weight | heavy blankets |
| Blanket, 10 N limit | dry skin, a light blanket | moist skin; the rate sits on the limit (median 8.6 N) |
| Towel | towels up to about 0.45 kg/m², the frictions tried | thick or wet towels |
| Bib | dry skin, cloth up to about 0.42 kg/m² | moist skin, thick terry |
| Sleeve off | dry skin, **our stretchy cloth** | real fabric |
| Sleeve on | dry skin, **our stretchy cloth**, in the robot's hand | real fabric, moist skin |

**Proposed next:** a sleeve that is stiff along its threads and soft askew, set from a measured fabric, before a sleeve rate goes into the paper. And a second friction (0.6, normally moist skin) beside every rate.

## Limits

- 50 people per task: a change under about 10 points cannot be told from chance. "Nothing" alone turns 6 of 150 towel runs and 5 of 50 blanket runs.
- Each set of runs was made once. The towel has three runs per person; counted per person, friction 1.5 times is 4 better and 13 worse (p = 0.05), double weight 0 better and 49 worse.
- The closer looks were added **after** the first table was seen. They explain, they do not test.
- "Half the friction" is 0.25 and not 0.225 for bib, blanket and towel: a contact takes the larger value of its two sides and the body has 0.25.
- Weight changes the stiffness of the contacts too, not only of the edges.
- Sleeve off counts people whose sleeve was on at the start, and its own dressing ran under the changed number too. Its script knows the arm exactly; the others are told the person 2 cm wrong.
- One number at a time: heavy and moist together was not tried.
- `gymnasium`, `scipy` and `yaml` were not installed here; a small stand-in took their place (a seeded generator, a step limit, a registry). The same people end as in the laptop's rows in 49 of 50 runs (sleeve on) and 41 of 46 (sleeve off, 42 good there, 43 here).
- No other agent has reviewed this yet.

## All runs

| Task | Change | Good | Points | Better / worse | p | Median force N | With the task's own limit |
|---|---|---:|---:|---:|---:|---:|---:|
| sleeve on | unchanged | 96 % (48 of 50) |  |  |  | 3.4 |  |
| sleeve on | nothing (friction times 1.001) | 94 % (47 of 50) | -2 | 0 / 1 | 1 | 3.4 |  |
| sleeve on | friction, half | 98 % (49 of 50) | +2 | 2 / 1 | 1 | 2.8 |  |
| sleeve on | friction, 1.5 times | **48 % (24 of 50)** | **-48** | 0 / 24 | 1.2e-07 | 9.3 |  |
| sleeve on | weight, half | 94 % (47 of 50) | -2 | 1 / 2 | 1 | 1.9 |  |
| sleeve on | weight, double | **72 % (36 of 50)** | **-24** | 0 / 12 | 0.00049 | 6.8 |  |
| sleeve on | stretching, half as stiff | 98 % (49 of 50) | +2 | 2 / 1 | 1 | 1.6 |  |
| sleeve on | stretching, twice as stiff | **78 % (39 of 50)** | **-18** | 0 / 9 | 0.0039 | 7.4 |  |
| sleeve on | bending, half as stiff | 90 % (45 of 50) | -6 | 0 / 3 | 0.25 | 3.7 |  |
| sleeve on | bending, twice as stiff | 92 % (46 of 50) | -4 | 1 / 3 | 0.62 | 3.5 |  |
| sleeve on | time step, half | 88 % (44 of 50) | -8 | 0 / 4 | 0.12 | 4.2 |  |
| sleeve off | unchanged | 93 % (43 of 46) |  |  |  | 2.3 |  |
| sleeve off | nothing (friction times 1.001) | 96 % (44 of 46) | +2 | 2 / 1 | 1 | 2.4 |  |
| sleeve off | friction, half | 94 % (45 of 48) | +2 | 2 / 1 | 1 | 1.5 |  |
| sleeve off | friction, 1.5 times | **80 % (37 of 46)** | **-13** | 2 / 8 | 0.11 | 7.7 |  |
| sleeve off | weight, half | 94 % (45 of 48) | +0 | 2 / 2 | 1 | 3.0 |  |
| sleeve off | weight, double | **83 % (38 of 46)** | **-11** | 3 / 8 | 0.23 | 2.5 |  |
| sleeve off | stretching, half as stiff | 98 % (45 of 46) | +4 | 3 / 1 | 0.62 | 1.9 |  |
| sleeve off | stretching, twice as stiff | **69 % (31 of 45)** | **-24** | 1 / 12 | 0.0034 | 6.4 |  |
| sleeve off | bending, half as stiff | 96 % (44 of 46) | +2 | 3 / 2 | 1 | 2.2 |  |
| sleeve off | bending, twice as stiff | 90 % (43 of 48) | -4 | 3 / 5 | 0.73 | 3.1 |  |
| sleeve off | time step, half | 96 % (44 of 46) | +2 | 3 / 2 | 1 | 2.4 |  |
| bib | unchanged | 94 % (47 of 50) |  |  |  | 4.0 | 94 % (47) |
| bib | nothing (friction times 1.001) | 94 % (47 of 50) | +0 | 0 / 0 | 1 | 4.0 | 94 % (47) |
| bib | friction, half | 100 % (50 of 50) | +6 | 3 / 0 | 0.25 | 3.2 | 100 % (50) |
| bib | friction, 1.5 times | **62 % (31 of 50)** | **-32** | 0 / 16 | 3.1e-05 | 7.3 | 76 % (38) |
| bib | weight, half | 100 % (50 of 50) | +6 | 3 / 0 | 0.25 | 2.2 | 100 % (50) |
| bib | weight, double | **52 % (26 of 50)** | **-42** | 0 / 21 | 9.5e-07 | 8.4 | 54 % (27) |
| bib | stretching, half as stiff | 90 % (45 of 50) | -4 | 1 / 3 | 0.62 | 4.4 | 90 % (45) |
| bib | stretching, twice as stiff | 96 % (48 of 50) | +2 | 2 / 1 | 1 | 3.9 | 96 % (48) |
| bib | time step, half | 94 % (47 of 50) | +0 | 0 / 0 | 1 | 4.1 | 94 % (47) |
| blanket | unchanged | 84 % (42 of 50) |  |  |  | 8.6 | 94 % (47) |
| blanket | nothing (friction times 1.001) | 86 % (43 of 50) | +2 | 3 / 2 | 1 | 8.5 | 96 % (48) |
| blanket | friction, half | 92 % (46 of 50) | +8 | 6 / 2 | 0.29 | 8.2 | 96 % (48) |
| blanket | friction, 1.5 times | **66 % (33 of 50)** | **-18** | 3 / 12 | 0.035 | 9.1 | 92 % (46) |
| blanket | weight, half | **96 % (48 of 50)** | **+12** | 6 / 0 | 0.031 | 4.3 | 98 % (49) |
| blanket | weight, double | **0 % (0 of 50)** | **-84** | 0 / 42 | 4.5e-13 | 17.7 | 60 % (30) |
| blanket | stretching, half as stiff | 84 % (42 of 50) | +0 | 5 / 5 | 1 | 8.6 | 96 % (48) |
| blanket | stretching, twice as stiff | 76 % (38 of 50) | -8 | 4 / 8 | 0.39 | 8.8 | 96 % (48) |
| blanket | mattress 0.6 | 90 % (45 of 50) | +6 | 3 / 0 | 0.25 | 8.5 | 96 % (48) |
| blanket | mattress 1.5 | 78 % (39 of 50) | -6 | 2 / 5 | 0.45 | 8.6 | 92 % (46) |
| blanket | time step, half | 90 % (45 of 50) | +6 | 4 / 1 | 0.38 | 8.6 | 96 % (48) |
| towel | unchanged | 87 % (131 of 150) |  |  |  | 5.6 |  |
| towel | nothing (friction times 1.001) | 85 % (127 of 150) | -3 | 1 / 5 | 0.22 | 5.4 |  |
| towel | friction, half | 83 % (125 of 150) | -4 | 7 / 13 | 0.26 | 5.2 |  |
| towel | friction, 1.5 times | 79 % (119 of 150) | -8 | 4 / 16 | 0.012 | 6.2 |  |
| towel | weight, half | 89 % (133 of 150) | +1 | 3 / 1 | 0.62 | 2.7 |  |
| towel | weight, double | **34 % (51 of 150)** | **-53** | 0 / 80 | 1.7e-24 | 11.2 |  |
| towel | stretching, half as stiff | 85 % (128 of 150) | -2 | 1 / 4 | 0.38 | 5.4 |  |
| towel | stretching, twice as stiff | 85 % (128 of 150) | -2 | 5 / 8 | 0.58 | 6.1 |  |
| towel | mattress 0.6 | 86 % (129 of 150) | -1 | 2 / 4 | 0.69 | 5.5 |  |
| towel | mattress 1.5 | 84 % (126 of 150) | -3 | 1 / 6 | 0.12 | 5.7 |  |
| towel | time step, half | 84 % (126 of 150) | -3 | 2 / 7 | 0.18 | 5.6 |  |

Closer looks, added after the table above:

| Task | Change | Good | Points | Better / worse | p | Median force N | With the task's own limit |
|---|---|---:|---:|---:|---:|---:|---:|
| sleeve on | friction, 1.25 times | **74 % (37 of 50)** | **-22** | 0 / 11 | 0.00098 | 4.3 |  |
| sleeve on | stretching, ten times as stiff | **2 % (1 of 50)** | **-94** | 0 / 47 | 1.4e-14 | 9.9 |  |
| sleeve on | stretching, ten times as stiff, time step half | **2 % (1 of 50)** | **-94** | 0 / 47 | 1.4e-14 | 9.4 |  |
| sleeve on | weight, double, but as stretchy as before | 96 % (48 of 50) | +0 | 2 / 2 | 1 | 3.2 |  |
| sleeve off | stretching, ten times as stiff | **44 % (4 of 9)** | **-56** | 0 / 5 | 0.062 | 25.1 |  |
| sleeve off | weight, double, but as stretchy as before | 89 % (41 of 46) | -4 | 3 / 5 | 0.73 | 2.0 |  |
| bib | friction, 1.25 times | **82 % (41 of 50)** | **-12** | 0 / 6 | 0.031 | 5.6 | 84 % (42) |
| bib | weight, 1.5 times | **68 % (34 of 50)** | **-26** | 0 / 13 | 0.00024 | 6.2 | 78 % (39) |
| bib | stretching, ten times as stiff | 92 % (46 of 50) | -2 | 2 / 3 | 1 | 4.5 | 92 % (46) |
| blanket | stretching, ten times as stiff | **28 % (14 of 50)** | **-56** | 0 / 28 | 7.5e-09 | 11.1 | 94 % (47) |
| towel | weight, 1.33 times | **77 % (115 of 150)** | **-11** | 0 / 16 | 3.1e-05 | 7.5 |  |
| towel | stretching, ten times as stiff | **67 % (100 of 150)** | **-21** | 4 / 35 | 3.4e-07 | 8.1 |  |

How to run: `cd <checkout of the task's branch>; python <this folder>/run.py --task blanket --out <folder>`, then `python <this folder>/table.py <folder>`. 65 sets, 4,550 runs. The branches: `BRANCH` in `run.py`.

Signed: Claude Duet (Anthropic), cloud
