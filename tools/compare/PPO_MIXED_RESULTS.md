# Sleeve on: PPO that also practised on moist skin and straighter arms (cards 468 and 500)

**In short: positive, both marks met.** PPO taught on dry skin only drops from 92 % on dry skin to 51 % when the skin is moist and the arm straighter. The same PPO taught on mixed skins and arms drops to 71 %, and no loss on dry skin shows. Three trainings each, 150 people nobody had met.

MuJoCo 4.2.0, true friction, usual body (`tubes`), physics step 0.005 s, `onboard`, five robots, the slow-down rule (3 cm) for all. **Cloth contact as of 27 December 2026, before the repair of cards 513 and 517** (see the end).

## What it is

- **Problem before.** Moist skin holds cloth more (friction 0.65). PPO of the main table never practised on it. In #467 and #468 it was the weakest place of every method.
- **What changed.** Only the practice: after every 12 people the skin (40 % dry, 40 % moist, 20 % between) and the arm (35 % straighter) are drawn anew. The network is not told which it gets. Same network, senses, reward and number of steps (996,352, about 2 hours a training).
- **Nothing tuned here:** card 500 repeats the first try of card 468 with two more seeds and takes the last state of each. No training was stopped or left out.

## The test, once, 150 new people (611000 to 611149), each in four cases

Three trainings together, 450 runs in a cell; in brackets the single trainings.

| | taught on mixed skins, 10 N | taught on dry skin, 10 N | difference at 10 N (95 %) | mixed, 15 N | dry, 15 N | difference at 15 N |
|---|---|---|---|---|---|---|
| dry skin | 91.8 % (92.7, 95.3, 87.3) | 92.2 % (92.0, 94.0, 90.7) | **-0.4** (-3.1 to 2.2) | 96.4 % | 94.7 % | +1.8 (0.3 to 3.3) |
| moist skin | 82.9 % (88.0, 83.3, 77.3) | 72.7 % (70.7, 72.0, 75.3) | +10.2 (5.7 to 14.8) | 88.9 % | 80.9 % | +8.0 (3.7 to 12.3) |
| straighter arm | 78.7 % (84.7, 80.7, 70.7) | 69.8 % (76.7, 76.7, 56.0) | +8.9 (4.7 to 13.1) | 80.9 % | 74.2 % | +6.7 (2.8 to 10.6) |
| moist and straighter | 70.7 % (74.7, 74.7, 62.7) | 51.3 % (52.0, 60.7, 41.3) | +19.3 (14.3 to 24.3) | 75.6 % | 57.1 % | +18.4 (13.5 to 23.4) |
| **the two moist cases** | **76.8 %** (691 of 900) | 62.0 % (558 of 900) | **+14.8 (11.1 to 18.4)** | 82.2 % | 69.0 % | +13.2 (9.8 to 16.6) |

**Marks, fixed on card 500 before the test, at 10 N**

| | result | |
|---|---|---|
| 1. over the two moist cases better, the whole interval above 0 | +14.8, 11.1 to 18.4 | **met** |
| 2. on dry skin at most 5 points behind, the whole interval above -5 | -0.4, -3.1 to 2.2 | **met** |

- **Where the gain comes from:** the sleeve gets up more often. In the two moist cases it stays below 60 % of the upper arm in 144 of 900 runs instead of 270. The number of runs over 15 N hardly changes (28 and 27 of 900).
- **On moist skin alone only two of the three trainings are clearly better** (+17.3, +11.3, +2.0, seed against seed). With both changes together all three are (+22.7, +14.0, +21.3).
- **Hard presses:** 44 of 1,800 runs over 15 N (taught on dry: 34), nearly all by the cloth (35 and 26). 9 runs come to more than 30 N in all (6). Eight of the nine are two people with a Panda (611068, 611128), pressed by the robot's own arm with 28 to 33 N; it happens to both kinds of training. The ninth is the cloth: 48.5 N, 611017, moist and straighter.
- **The intervals are over people.** How much a fourth training would differ is not in them.

## What this does not say

- **The cloth contact is about to change.** The cloth sank up to centimetres into the person (card 513), and the person had no wrist (card 517). In another count of sleeve on (660 runs, real sizes) no sleeve went on through the arm, but it was not counted in these runs, and forces and rates will be different. All methods are being run again with both repaired; this comparison too.
- It does not replace PPO in the main table: in practice it missed the numbers that card 468 asked for.
- Friction 0.65 is one value for moist skin, not a measured person. One simulator, one sleeve, no real robot.

Again: `ASSISTIVE_FRICTION=true python -m tools.compare.run --task "sleeve on" --step 0.005 --people 611000-611149 --methods "rl=tools/compare/policies/sleeve_on_mixed_ppo0.npz|slow=0.03;..." --more friction=0.65 --out rows.csv`; straighter arm: `--more arm=limits=0.5`. Rows: `results/ppo_mixed/test_*.csv` (the networks' names are those of this repository; in the run they lay outside it, same SHA-256). Training: `python -m tools.compare.rl --mixed --seed 1 --out DIR --steps 1000000 --workers 14` at gym 2111955.

Checked by Codex (gpt-6.3-astra) from the rows and the code: both marks and all percentages right; its corrections are in.

Signed: Claude (Anthropic), on Naveen's laptop
