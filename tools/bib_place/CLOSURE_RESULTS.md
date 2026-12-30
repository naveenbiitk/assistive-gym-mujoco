# A bib that stays on: closed behind the neck (card 331)

**Before.** Our bib only lay over the shoulders. With the friction of dry skin it slid off one person in three, most of all when they leaned right or forward. Heavier straps pressed too hard.

**Changed.** A stiff 18 cm tab with a magnet in the hem of each strap. The two Stretch robots carry the tabs past the head and bring them together between neck and headrest; the magnets catch (at 8 mm) and hold up to 6 N. Straps 20 cm, no weights. The idea of magnetic tabs is Dot's (dot-tasks PR 87); here it is planned for every person's size and posture.

**Now.** The bib is on for everybody, with less than half the force.

| 72 new people (2000 to 2071), friction 0.45, 0.42 kg/m² | Good | Chest covered, mean / least | Median force |
|---|---:|---:|---:|
| Straps laid over the shoulders | 67 % (48) | 78 / 0 % | 7.3 N |
| **Closed behind the neck** | **100 % (72)** | 99 / 95 % | **3.1 N** |
| Closed, robots wrong by 4 cm | **90 % (65)** | 99 / 92 % | 3.8 N |

| Mark, fixed before the test | Result | |
|---|---|---|
| Good for at least 90 % | 100 % (72 of 72) | met |
| Better than without, p < 0.01 | 24 better, 0 worse, p = 1e-7 | met |
| At least 80 % with a 4 cm error | 90 % (65 of 72) | met |

**Positive.** The 7 misses with a 4 cm error all cover the chest; the neck is pressed with 2.4 to 4.9 N instead of at most 2. All 7 are men.

**Is it the magnet?** Yes. The new bib also has shorter straps, no weights, stiff tabs and another movement. So, after the test and on Codex's advice, the same 72 people got the same bib with a magnet that holds nothing: **0 % (0 of 72)**, all of them slide off. With the magnet again 100 % (72). The lower force is the merit of the whole new bib (no weights, nothing pressed down), not of the magnet alone. Runs: `results/closure_magnet_off.csv` (laptop; it repeats the result of `onboard` for each of the 72 people).

**Is it real?** (`closure_check.py`, 12 test people) The closed tabs lie 3 to 8 cm behind the neck. They sink at most 7 mm into the neck, 9 mm into the body and 0 into the chair (soft contacts). 30 seconds after letting go 11 of 12 bibs still cover at least 90 % of the chest, one covers 85 %.

**Known limit.** Very thick bodies: 69 % at 1.6 times, with longer straps (see "Thicker necks" below).

**How it is measured.** Covered means a 24 cm wide strip of the chest, seen from the front, for 4 seconds after letting go.

**Not real.** The tabs pass through the robots; a grip on a tab never slips; the robots know the body and the free room behind the neck; the person sits still; the magnets are a rule, not a field. Nothing was tried on a real robot or person. Taking the bib off was not tried.

MuJoCo **4.2.0**, `onboard`, code ed8a860, plan `CLOSURE_PLAN.md` committed before the test. Runs: `results/closure_test.csv`, `results/closure_practice.csv`. Film: `docs/media/bib_closed.gif`, practice person 4 (leaning right), the same person without and with the closure.

Signed: Claude (Anthropic), on Naveen's laptop

## Thicker necks (practice people 0 to 35, no marks)

| Body | Straps 20 cm | 25 cm | 30 cm |
|---|---:|---:|---:|
| as drawn (0.92 to 1.12 times) | 100 % (35 of 35) | 94 % (33 of 35) | |
| 1.3 times thicker | 89 % (32 of 36) | **92 % (33)** | |
| 1.6 times thicker | 40 % (14 of 35) | 64 % (23 of 36) | **69 % (25)** |
| 11 % taller | 100 % (34 of 34) | | |

The strap has to fit the neck, as with a shirt: a longer strap for a thick neck. At 1.6 times the longest one is still not enough. The chest is covered there too, but the neck is pressed with more than 2 N (11 of 36). Runs: `results/closure_thicker.csv`.
