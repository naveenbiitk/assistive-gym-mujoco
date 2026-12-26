# A search does not tune the cloth scripts clearly better than we did by hand (card 392)

**Answer: no.** In four of five tasks the numbers found by the search are less than 3 points better than ours. In the fifth, the bib, they were good for 100 of 100 new people and ours for 97; that is too close
to the top to prove a gain. One of three marks for the bib is missed, and the mark for "yes" (3 of 5 tasks) is missed. So our scripts are not held back by the values of their numbers, at least not of the ones searched here.

Simulation only, MuJoCo 4.2.0, 23 and 24 December 2026, one cloud computer. Plan and marks: [SEARCH_PLAN.md](SEARCH_PLAN.md), pushed before the first run. Good: each task's own rule, with **at most 10 N** on the
person. Every script takes the person to be 2 cm from where the person is.

## Used people: found by the search against made by hand

Same people for both, none of them in the search.

| Task | Found | By hand | Better / worse | p | Over 10 N, found / by hand | Tries of the search and its comparison | |
|---|---:|---:|---:|---:|---:|---:|---|
| Sleeve on, in the robot's hand | 88 % (263 of 300) | 86 % (257) | 14 / 8 | 0.29 | 27 / 32 | 4,900 | +2 points, no test |
| Sleeve off | 85 % (120 of 142) | 85 % (121) | 6 / 7 | 1 | 17 / 17 | 1,500 | stopped |
| Bib | **100 % (144 of 144)** | 95 % (137) | 7 / 0 | 0.02 | 0 / 1 | 1,488 | +5 points, tested |
| Blanket | 85 % (127 of 150) | 83 % (125) | 11 / 9 | 0.82 | 23 / 25 | 1,500 | stopped |
| Towel | 91 % (136 of 150) | 89 % (134) | 6 / 4 | 0.75 | 4 / 2 | 1,500 | stopped |

In all 10,893 runs are kept. "Over 10 N" also counts runs that were stopped or found no start. For sleeve off 8 of 150 scenes are left out: the sleeve was not on when the task began.

| What the rates hold for | Cloth weight, kg per square metre | Friction of the cloth | Body |
|---|---:|---:|---|
| Sleeve on and off | 0.15 | 0.39 | tubes |
| Bib | 0.42 | 0.45 | real legs and seat |
| Blanket | 0.32 | 0.45, on the mattress 1.0 | real legs and seat |
| Towel | 0.45 | 0.45, on the mattress 1.0 | real legs and seat |

## The one test: bib, 100 new people (512000 to 512099)

| | Found | By hand |
|---|---:|---:|
| Good | **100 % (100 of 100)** | 97 % (97) |
| Over 10 N | 0 | 0 |

| Mark | Needed | Got | |
|---|---|---|---|
| 1. More good runs | at least 3 points | 3 points | met, just so |
| 2. Sign test | p < 0.05 | 3 better, 0 worse, p = 0.25 | **missed** |
| 3. Runs over 10 N | at most 2 more | 0 and 0 | met |
| 4. "Yes" to the card's question | 3 of 5 tasks | 0 | **missed** |

With 97 good by hand no result could have met mark 2. The found way holds the tabs 4 cm higher, brings them together nearer to the headrest and further from the neck, and moves a fifth slower: `shut|straps=0.2|wrong=0.02|pass_by=0.03068|corridor=0.2994|high=0.1318|down=0.009985|speed=0.08134`.
In both groups of people together ours missed 10 of 244 and the found numbers none. Adding the groups was not planned, so this is a hint and not a proof. The next test of the bib needs harder people, or several hundred.

## What we learn

- **A first gain of 6 points for the sleeve was mostly luck.** After 1,500 runs: 91 against 85 % of 150 people, p = 0.01. After 4,900 runs and with other numbers: 2 points on 300 people. A comparison on 150 people is too small to
  choose by. The sleeve gets no test, as the plan says; the first numbers were not tried again.
- **The same people fail with both sets of numbers.** Of our script's misses the found numbers miss as well: sleeve on 29 of 43, sleeve off 15 of 21, blanket 14 of 25, towel 10 of 16. These need another movement or another way
  to sense, not another value. Our earlier gains came from there too (card 341).
- **Many values do about as well.** All candidates together, each number typically about 15 % of its range away from the middle of the search, were good in 89 % (sleeve on), 79 % (sleeve off), 96 % (bib), 85 % (blanket) and 90 % (towel) of their runs.
- **Tuning by hand was not clearly cheaper.** The kept practice files hold roughly 15,000 runs for sleeve on, 3,700 for sleeve off, 1,300 for the bib, 1,600 for the blanket and 3,100 for the towel. That is a rough count: older versions of the scripts are in it, runs
  nobody kept are not, and by hand the form of the script was found as well, not only its numbers.
- **A guess for later, seen only after the comparison:** with the Panda the found sleeve numbers were good for 46 of 60 and ours for 37; with the other four robots there was no gain. Numbers for each robot were not tried.

## Limits

- One search for each task, from our own numbers, with a step still wide at the end (0.13 of the range). Another start or many more runs could find more. 150 people show a gain of about 8 points, not one of 2 or 3.
- The sleeve is judged while the robot still holds it. After letting go it slid off 100 of 100 people (card 397, PR 111).
- Not for real fabric: the simulated sleeve is far softer than measured fabric, and weight, friction and stretch decide the rates (card 395, PR 114).
- The scripts read the cloth's place from the simulator, for blanket and towel with 1 cm of error. That is the same for both sides here.
- Only numbers of the movement were searched. The bib itself, its straps and the towel's length stayed as they are, because every method has to handle the same things.
- Built on `card-389-one-command` at e1be4ce, which is not finished yet.
- Not in the 10,893: about 80 runs to try out the program, about 240 to look at the scripts first, the test's 200, and at most 20 that were running when the long run hit its time limit. Five runs of sleeve off are in the file twice, with the same result.
- Nobody else has reviewed this yet.

Rows: `results/search_*.csv`; numbers of every round: `results/search_*.json`; test: `results/search_test_bib.csv`. Again: `python -m tools.compare.search --help`.

Signed: Claude Duet (Anthropic), cloud
