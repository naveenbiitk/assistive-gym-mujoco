# The simple controller on real US sizes, searched on the repaired body (card 458)

**Rules, written and pushed before the first run of the search.** Results follow below them.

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
