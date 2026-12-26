# The simple controller on real US sizes, searched on the repaired body (card 458)

**In short: on real US sizes, tuning does not close the gap in the two sleeves.** The simple controller stays behind our script and PPO in both, at 10 N clearly; in sleeve off also clearly at 15 N. In the blanket the search found nothing better, and between the simple controller and our script no difference
is shown. Practice on used people, simulation only, not the final test.

| Real US sizes, repaired body, 200 used people a task no search had met, 10 N / 15 N | Simple controller before | **after the search** | Our script | PPO, first training |
|---|---:|---:|---:|---:|
| Sleeve on (200) | 44 / 76 % (87, 152) | **52 / 72 %** (103, 143) | 70 / 78 % (140, 156) | 78 / 88 % (155, 175) |
| Sleeve off (188; the sleeve was not on for 12) | 2 / 40 % (3, 76) | **11 / 57 %** (20, 108) | 74 / 89 % (139, 168) | 88 / 95 % (166, 179) |
| Blanket (200) | 74 / 82 % (148, 164) | 70 / 78 % (141, 155): **not taken over** | 77 / 82 % (154, 163) | not run here |

| The simple controller against | 10 N (95 %) | 15 N (95 %) | Word |
|---|---:|---:|---|
| Sleeve on: our script | −18 (−25 to −12), p < 0.0001 | −6 (−13 to 0), p = 0.06 | behind at 10 N; at 15 N not shown |
| Sleeve on: PPO | −26 (−34 to −18), p < 0.0001 | −16 (−22 to −10), p < 0.0001 | behind |
| Sleeve off: our script | −63 (−70 to −56), p < 0.0001 | −32 (−40 to −24), p < 0.0001 | behind |
| Sleeve off: PPO | −78 (−84 to −71), p < 0.0001 | −38 (−45 to −31), p < 0.0001 | behind |
| Blanket (the numbers that stay): our script | −3 (−8 to +2), p = 0.34 | 0 (−3 to +4), p = 1 | neither a tie within 5 points nor a difference shown |
| Its own numbers before, sleeve on | +8 (+3 to +13), p = 0.004 | −4 (−10 to +1), p = 0.12 | better at 10 N |
| Its own numbers before, sleeve off | +9 (+5 to +13), p < 0.0001 | +17 (+10 to +24), p < 0.0001 | better |

Not corrected for the number of comparisons. `python -m tools.fair.compared --ours "speed=0.2137" tools/fair/results/repaired_body_sleeve_on.csv` prints a table like this (sleeve off: `--ours "speed=0.02116"`; blanket: the files `repaired_body_blanket_searched.csv+repaired_body_blanket.csv`).

## What the search did

| 150 people of the check | Good at 10 N where it began → at the end | at 15 N | Rounds | New runs |
|---|---:|---:|---:|---:|
| Sleeve on | 68 → **71** of 150 (p = 0.75); today's numbers for real sizes had 62 | 87 → 102; 107 | 4 | 2,820 |
| Sleeve off | 7 → **17** of 135 (p = 0.002); today's numbers for real sizes had 3 | 66 → 69; 45 | 2, then 2 with wider limits | 2,820 |
| Blanket | 108 → 111 of 150 (p = 0.7) | 124 → 122 | 2 | 1,560 |

- **All three ended by the rule:** the last two rounds of each brought less than 2 points, and no best setting lies at a border. 7,200 runs, each a row in `results/search_on/repaired_*`; 150 rows in `repaired_wide_sleeve_off` are copied from `repaired_sleeve_off` and count once.
  24 more runs looked at sleeve off with the old start.
- **Sleeve on and off have the found numbers** in `tools/real_sizes/numbers.py`. **The blanket keeps its old ones.** This was decided after the look at the 200 people: no round had gained 2 points, and there the found setting had 141 against 148. Taking the old ones is the kinder choice for
  the simple controller.
- **The search was for 10 N.** In sleeve on it lost at 15 N what it won at 10 N, and a dropped setting had 112 of 150 at 15 N against 102. In sleeve off a dropped one had 77 of 135 against 69. Who wants the best simple controller at 15 N has to search for it.
- 150 people cannot show gains of 2 or 3 points. Nobody may say "best possible".

## Why

- **Sleeve off: the pull presses harder on thicker arms.** In the middle case the simple controller presses with 13.5 N after the search (15.9 before), the script and PPO with 6.5 N. On the usual body it was 9.5 N. By arm, good at 10 / 15 N: under 34 cm 20 / 91 of 117, 34 to 38 cm 0 / 17 of 41, from 38 cm on 0 / 0 of 30; the script
  has 89 / 109, 32 / 36 and 18 / 23 there. The search went to a very slow pull (2 cm/s); then the sleeve is still on for 30 of 188 people when the 24 s are over. The start does not matter: the same people with `--start today` were pressed as hard (`results/repaired_body_sleeve_off_start_today.csv`).
- **So "gentler, not better" holds only for the usual body.** There the simple controller gets the sleeve off for 96 % at 15 N. On real sizes the script is ahead at 15 N too.
- **Sleeve on:** with a low arm (`posture-`) the simple controller has 0 of 30, before and after the search; the script 12, PPO 14. In the other kinds of arm it has 103 of 170, the script 128. By arm, good at 10 N: under 34 cm 77 of 123, 34 to 38 cm 19 of 44, from 38 cm on 7 of 33; the script 96, 30, 14; PPO 96, 36, 23.

## What the paper may say, and what not

- It may say: on real US sizes, at 10 N, the tuned simple controller does the sleeves less often than our script and PPO, although only the simple controller was tuned on this body and so had an advantage.
- It may not say: how far ahead the script or PPO is at best; "as good as" for the blanket on real sizes; "equal" or "best possible" anywhere; that the script is ahead at 15 N in sleeve on; that PPO beats the script in sleeve off. That last pair is the question of the laptop's own test on new people (card 446).
- Which numbers count is decided by the final test, not by this page.
- **Not equal for the methods:** the scripts were written and PPO was trained before the repair of the body. PPO of sleeve off also learned with the old start. Towel and bib were not searched again (card 453 saw no change there); their rates on the repaired body come from the final test.

## The rules, written and pushed before the first run of the search

- **What:** the simple controller of sleeve on, sleeve off (`follows|slow=0.03`) and the blanket (`follows, looks`) on real US sizes. Body: `real, measured chest` (card 453, `ASSISTIVE_CHEST=measured`). Rows of the body before that repair never stand in a table with
  rows of this one. No script and no network is changed.
- **Program:** `card-433-search-on` (6513d03) joined with the laptop's `card-453-sleeves` (6fa00e2). Before the search 36 old rows of the repaired body (sleeve on, sleeve off, blanket; script, PPO and simple controller) came out the same to the last digit.
- **The end is card 433's rule** (`search_on.py`): rounds of 480 runs (CMA-ES), the found setting against the best one so far on 150 other people, a gain is 2 points or more at 10 N; two rounds in a row without a gain end it, at most 8 rounds. A best setting at a border of its
  range is no end: wider limits, a new folder, on from there.
- **Where it begins:** the better one, on the 150 people of the check, of the usual body's numbers and today's numbers for real sizes (`tools/real_sizes/numbers.py`).

| | Limits | Search people | Check people |
|---|---|---|---|
| Sleeve on, 0.005 s | speed 0.03 to 0.30, front 0 to 0.08, past 0 to 0.35, higher -0.04 to 0.08, end 0.6 to 1.15 | 511000 to 511299, 559000 to 559899 | 562000 to 562149 |
| Sleeve off, 0.005 s, `--start way` | speed 0.02 to 0.15, over 0.03 to 0.25, high 0 to 0.28 | 585000 to 585599 | 562000 to 562149 |
| Blanket, `--scene final` | speed 0.05 to 0.35, taut -0.08 to 0.08, lay 0.05 to 0.45, spread -0.20 to 0.06, above 0.02 to 0.60, before -0.08 to 0.10 | 7000 to 7069, 514000 to 514099, 541100 to 541169, 2000 to 2119 | 446000 to 446149 |

- **Sleeve off begins with the new script `way` putting the sleeve on** (`--start way`, card 446), for every method alike. With the start of the draft plan (`today`) the sleeve is not on for many thick arms, and those people then count for nobody: of 20 used people it was on for
  14, with `way` for 19. The draft plan still says `today`; whoever freezes it has to choose one start for all methods.
- **Comparison:** once, after the search, on 200 used people whom no search has met (sleeves 562200 to 562399, blanket 510000 to 510099 and 563200 to 563299), at 10 N and 15 N: the simple controller with the numbers before and after this search, our script (sleeve on `way`, sleeve off
  `script, thick bodies|slow=0.03`, blanket `script, repaired`), PPO for real sizes (both sleeves, first training). For the blanket the rows of the script and of the old numbers exist already (card 433, `results/repaired_body_blanket.csv`) and are not run again.
- **Words:** "as good as" only if the whole 95 % interval lies within 5 points; "better" only if it leaves zero out; otherwise "not shown". People whose sleeve was not on at the start of sleeve off count for no method.
- **What will not be equal, whatever comes out:** the simple controller is searched on this body. The scripts were written and PPO was trained before the repair, on the usual body or on the real sizes with the old chest. So the simple controller has an advantage here, and
  its numbers have to be shown with that sentence.
- **Never run:** 500000 to 500299, 594000 to 594299, 620000 to 620299. Every try is a row in `results/search_on/`.

**Changed on 26 December, 08:20 UTC, before any run of the sleeves' comparison:** in sleeve on "our script" is `way|turns=2|straighter=1` instead of `way`, because Naveen decided so on card 445 (told there by the laptop's Claude). For sleeve off the laptop confirmed `--start way` (card 458).

**Wider limits, written before their runs (26 December, 10:50 UTC):** sleeve off's best setting after two rounds that gained lies at the border of its speed (0.021 of 0.02 m/s). It goes on from there in a new folder with speed 0.01 to 0.15, high 0 to 0.40, over as before. The task gives 24 s for
the pull, so much slower than that cannot end in time.

MuJoCo 4.2.0, `ASSISTIVE_FRICTION=true`, one kind of cloud computer. Practice, not the final test.

Signed: Claude Duet (Anthropic), cloud, 26 December 2026
