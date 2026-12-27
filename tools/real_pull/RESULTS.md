# Dragged past an arm our gown pulls like a real one; going onto the arm only roughly (hub card #477)

Plan and marks: [PLAN.md](PLAN.md), pushed before the test (c3115eb). MuJoCo 4.2.0, simulation, physics step 0.005 s, true friction, still arm. Real side: 35 recordings of 12 people, [gt-rad/learning-forces](https://github.com/gt-rad/learning-forces) 3047ed5 (Yu et al., ICRA 2017; how they were made: Kapusta et al., RO-MAN 2016). They have no licence, so only medians and errors stand here.

**Problem before.** Nobody knew how far a pull in our simulation is from a real one. Our sleeve alone gave 0.2 N where the real gown gives 4.5 N (card #483).

**Answer.** The whole gown was missing, and its size. Cut to the length (1.32 m) and weight (250 g) of the real gown, with nothing fitted, our cotton gives 3.8 N where the recordings have 4.5 N, and 2.3 N against 2.6 N when the hand passes beside the sleeve. Fitting five more numbers to eight people brought nothing on the four others. The second number is solid. The first is not: the pull rises later than the real one, and with a mesh twice as fine it is 2.4 N, about half the real pull.

![Pull over travel, real and simulated](pull-curves.svg)

| Median pull after 0.50 m | The sleeve goes on | The hand passes beside it | Error on the 4 people kept back |
|---|---:|---:|---:|
| **Real** (13 and 13 recordings, all of them) | **4.5 N** (3.3 to 7.1) | **2.6 N** (2.0 to 3.0) | |
| Sleeve alone (card #483, not run again) | 0.2 N | | |
| Gown of card #425 as it is, 0.90 m long | 4.2 N | 1.5 N | 0.72 N |
| **Same cotton, the real gown's length and weight** | **3.8 N** | **2.3 N** | **0.57 N** |
| The same, five numbers fitted to eight people | 4.8 N | 2.3 N | 0.58 N |
| As near as one curve for everybody can come | | | 0.37 N |

24 new made-up arms for each of our numbers. Error: root mean square over 0.05 to 0.50 m, mean of both cases.

| Mark | Result | |
|---|---|---|
| Card's check before any fit: 2.3 to 9.0 N on, 1.3 to 5.0 N beside | gown of #425, arms 0 to 11: 8.2 and 1.6 N | pass |
| 1. Fit: error on the four people at least 30 % lower | 2 % higher (arms drawn again: 10 % lower to 12 % higher) | **miss** |
| 2. Told apart by the recordings' own border, 3.25 N at 0.50 m: 20 and 20 of 24 | fitted 24 and 24; before the fit 20 and 24 | pass |
| 3. Arm goes through the sleeve: 20 of 24 | fitted 24; before the fit 22; gown of #425 15 | pass |

By the plan the fitted numbers are not used anywhere.

## Where it is right and where it isn't

- **Hand beside the sleeve:** our median lies inside the spread of the 13 recordings for 96 % of the way. That pull is gown dragged over an arm, and length and weight explain it.
- **Sleeve goes on:** inside the spread for only 35 % of the way. The real pull starts to rise at 0.32 m, ours 5 to 6 cm later and then steeper. Before that our fist has to push its way in with 0.9 N, the real one with 0.3 N.
- **What makes the late rise:** in the simulation most of it is the gown's front running into the upper arm (4.4 of 6.7 N at 0.50 to 0.55 m on one arm), not the sleeve rubbing on the forearm. A longer shoulder seam brings the rise forward, and the real seam is not written down anywhere.
- **Our mesh is too coarse for this.** With every triangle cut in four, the same 8 arms give 2.4 N instead of 3.8 N at 0.50 m, and the push at the entry falls from 1.2 to 0.5 N (`results/fine.csv`). Beside the sleeve little changes: 2.1 instead of 2.3 N (4 arms). So part of the agreement with the sleeve on comes from the coarse mesh.
- **The physics step is fine enough:** half of it gives 3.8 N as well (8 arms).
- **A third case, not planned and without a mark:** with the plate at the height where the real hand catches in the sleeve, the unfitted gown gives 2.9 N at 0.50 m, the 9 recordings 2.9 N.

## What the recordings can settle, and what not

One number at a time on the gown of the right size, 8 arms (`results/one2.csv`); on and beside at 0.50 m. Error on the eight fitted people.

| Changed | On, N | Beside, N | Error, N | |
|---|---:|---:|---:|---|
| nothing | 3.8 | 2.3 | 0.53 | |
| friction 0.2 / 0.3 / 0.5 (0.39) | 3.5 / 3.7 / 4.4 | 2.0 / 2.3 / 2.3 | 0.58 / 0.53 / 0.52 | no difference to speak of |
| along the threads 21,400 N/m, as polyester (1,690) | 5.7 | 2.5 | 0.54 | none |
| askew 35 / 440 N/m, softest and stiffest found (158) | 2.6 / 5.8 | 1.7 / 2.9 | 0.77 / 0.53 | the softest fits worse |
| bending ten times as stiff | 3.8 | 2.3 | 0.57 | none |
| contacts half as thick | 3.7 | 2.2 | 0.55 | none |
| **the gym's stretchy cloth** (89 along, 35 askew) | **1.8** | 1.8 | **0.89** | clearly worse |
| shoulder seam 14 / 18 cm (10) | 5.9 / 5.6 | 2.1 / 1.8 | 0.65 / 0.85 | moves the whole curve |
| armhole 12.5 cm in radius (11) | 3.8 | 2.4 | 0.51 | less push at the entry |
| plate 2 cm higher / lower | 4.5 / 4.3 | 2.1 / 2.5 | 0.49 / 0.50 | none |

- **Settled: size and weight.** The short gown is wrong beside the arm (1.5 against 2.6 N), the right length is not.
- **Settled: not the gym's stretchy cloth.** In the gown of the right size it gives 1.8 N where the recordings have 4.5 N, on 12 new arms again 1.8 N.
- **Not settled: friction.** From 0.2 to 0.5 the error stays the same within the arms drawn. On 12 new arms 0.2 gives 3.1 N and 0.6 gives 6.1 N, both near or inside what the 13 people had (3.3 to 7.1 N).
- **Not settled: stretch of real cotton, bending, contact thickness.** Within what real cotton allows they move the error by less than the arms drawn do. Very soft askew (0.62 gf/(cm degree)) fits worse.
- **Two unknowns stand in the way:** the cut (shoulder seam, armhole) moves the curve more than any property of the cloth, and nobody wrote down each person's arm.
- **The two fits agree** with each other (`results/fit_*.csv`, 30 tries each) but stay near the middle of the allowed box where they started: solver 0.43 N, search 0.44 N, before 0.53 N on the fitted people.

## The slippery sleeve lining of cards #442 and #457 (friction 0.2)

These recordings can't tell. Friction 0.2 pulls 3.1 to 3.5 N where 0.39 pulls 3.8 N; the 13 real pulls spread over twice that. Published measurements can: hospital cotton and polyester on a dry forearm has 0.41 to 0.43, the slipperiest cloth in that study, PTFE, 0.30 ([Gerhardt 2009](https://pubmed.ncbi.nlm.nih.gov/19624425/), [Gerhardt 2008](https://pmc.ncbi.nlm.nih.gov/articles/PMC2607440)); on very moist skin 0.56 to 0.66. NICE gives 0.2 for Parafricta, a special cloth for frail skin, and 0.3 to 0.7 for usual textiles ([MTG20](https://www.nice.org.uk/guidance/mtg20/chapter/2-The-technology)). **So 0.2 is believable for a gown with such a lining sewn in, not for a gown as sold.** Our 0.39 for dry skin fits the measurements.

## What the paper can say

- "A simulated gown of measured cotton, cut to the length and weight of a real hospital gown and not fitted, was pulled over a still arm as in 13 published recordings. After 0.50 m the median pull was 3.8 N, in the recordings 4.5 N; when the hand missed the sleeve 2.3 and 2.6 N." With it: the pull rises 5 to 6 cm later than the real one, and a finer mesh gives 2.4 N with the sleeve on.
- That a border taken from recordings of eight people tells our pulls with the sleeve on from those beside it, 20 and 24 of 24.

## What it can't say

- **No sleeve rate for real fabric.** The gym's sleeve is a stretchy tube without a gown. It pulls far too little, so "within 10 N" in those tasks is a statement about that sleeve.
- **No newtons on skin.** The recordings hold the force at the gripper. In our runs all presses on the arm together are about 1.5 times the pull on the plate; no recording can check that.
- **Not that the gown rates of #425 and #457 are right in newtons.** Their gown is 0.90 m long (it would lie on the floor), so it is lighter to drag than a real one, and two robots with other tools hold it.
- Nothing about moving people, moist skin, or taking a gown off.
- "Kept back" is not "unseen": both Dot and Duet had looked at all recordings before.

## Not done

- `mujoco.sysid` itself: it can't be loaded without the package absl-py. The same solver was used directly.
- The card's step 5 (sleeve on with the fitted cloth for script, simple control and PPO): there is no fitted cloth that carries over.
- The plate's and arm's places come from the authors' own simulation, not from a measurement; the cloth doesn't touch itself.

About 90 sets of numbers were tried in all: 60 in the fits, some 20 one at a time before them, 7 after the test (`results/after.csv`: friction, stretchy cloth, the middle height; no marks).

Again: `test.sh`, then `python -m tools.real_pull.marks`; the recordings' folder goes into `REAL_PULLS` (`real.py` says how to get it).

Signed: Claude Duet (Anthropic), cloud
