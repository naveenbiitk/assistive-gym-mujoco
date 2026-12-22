# Lowering the edge before letting go: helps on the first scenes, not on new ones (negative, card 290)

MuJoCo simulation, task `BlanketUncover`, right forearm with the hand, two ideal grips (card 264, `RESULTS.md`; card 287, `RELEASE_RESULTS.md`).

**Verdict: negative.** The best way down (`low3`: each grip goes down to 3 cm above the blanket straight below it) met the whole goal in 15 of 30 development scenes, against 9 for the present ending (`two`). On 30 new development scenes (9082-9111) it met it in 7, against 6. My rule, committed before that run, asked for at least 6 more. So I wrote no test plan and opened no test scene. Seeds 9300-9359 are still unused.

All numbers below come from `lower_summary.py`, which reads `results/lower-dev-9000-9029.csv`, `results/lower-check-9082-9111.csv` and `results/lower-shape-dev.csv`.

## The problem before
On the slope of the chest the grips never went down. The height for letting go was 3 cm above the *highest* blanket within 10 cm of the end points, and that was already above the carry. So the edge was let go about 27 cm above the forearm (median 0.268 m), in a standing loop. When let go, the loop fell down the slope onto the arm, mostly within one second. The edge moved outward at 11.6 cm/s (median) in the first second.

## What changed
Only the heights and the way down (`ENDINGS` in `two_grips.py`; `two` is unchanged and still gives the committed row of test scene 9200). The grips now take the start position of the blanket straight below their own end point (highest point within 4.5 cm, or the three nearest points weighted by 1/distance if none is that close).

| Variant | What it does | Why it should work (written before the 30-scene runs) |
|---|---|---|
| `low3` (a) | each grip goes down to 3 cm above the blanket straight below it | the edge is let go a few cm above the surface, so the loop has little height to fall |
| `low15` (b) | the same with 1.5 cm | even less fall, more risk of pressing the blanket into the body |
| `arc6` (c) | as `low3`, and the edge moves 6 cm inward while it sinks (a quarter ellipse: first mostly down, at the bottom mostly inward); no point of the way goes below 3 cm above the blanket under it | pulling inward while sinking stretches rows 1 and 2, which hang outward of the edge, and lays them flat |
| `arc6_a5` | as `arc6`, and the elbow-side grip holds 5 cm further toward the hand (`a` 0.059 to 0.109 m) | `arc6` failed on the rest limit, mostly by one point; the right upper arm starts 2.6 cm above the elbow, so holding further from it should lift less blanket off it |
| (d) not run | carry past the top of the chest and lower there | under the wrist-side grip the top of the blanket lies well beyond the present end of the carry (I looked at scenes 9000-9009 and kept no file, so no numbers here). Carrying further, as `far8` of card 287 did, already broke the rest limit |

## How it works now
- **The edge goes down only 4 cm.** With `low3` it is let go 0.228 m above the forearm (median), against 0.268 m. Most of the height is the chest itself: the blanket under the grips is already high. `low15` gains only 1 cm more (0.218 m).
- **The loop falls back more slowly and less far.** The edge moves outward at 5.9 cm/s in the first second (11.6 for `two`). At the end it lies 6.4 cm inward of the forearm (2.2 for `two`).
- **`arc6` lays the loop flat.** The edge is let go 22 cm inward of the forearm (16.9 for `two`) and stays 12.8 cm inward at the end. The forearm stays bare: 0.97 at 1 s, 0.96 at 3 s, 0.89 at the end (mean). But it bares more of the rest: it broke the 10 % limit in 10 of 30 scenes (`two`: 4). In 6 of these 10 it was 10.2 to 10.4 %, one point too many, from the left upper arm, the right thigh or the chest. Holding further from the elbow (`arc6_a5`) did not help: the right upper arm still lost 4 points (median), and it met the goal in 1 of 8 scenes, against 2 for `two`, so I stopped it.

## Development scenes 9000-9029 (the same for all)

| Variant | Target >= 80 % | Rest <= 10 % | Whole goal | Better / worse than `two` | Blanket force on the person, peak N, median (highest) | Forearm bare when held / 1 s / 3 s / end (mean) |
|---|---:|---:|---:|---:|---:|---:|
| `two` | 11 | 26 | **9** | | 10.5 (14.9) | 0.98 / 0.70 / 0.67 / 0.52 |
| `low3` | 19 | 26 | **15** | 7 / 1 | 10.4 (14.9) | 0.97 / 0.81 / 0.78 / 0.72 |
| `low15` | 15 | 24 | **9** | 4 / 4 | 10.7 (16.6) | 0.96 / 0.86 / 0.78 / 0.66 |
| `arc6` | 24 | 20 | **15** | 10 / 4 | 10.2 (14.9) | 1.00 / 0.97 / 0.96 / 0.89 |
| `arc6_a5` (8 scenes, stopped) | 5 | 4 | **1** | 0 / 1 | 10.9 (14.9) | 1.00 / 0.94 / 0.92 / 0.83 |

`low3` and `arc6` tie. I chose `low3` for the check because it keeps the rest as well as `two` does (26 of 30), and `arc6` does not (20 of 30).

**Safety.** No variant raised the median of the blanket's peak force on the person by more than 0.2 N (limit +5 N). The highest in any scene was 16.6 N (`low15`; limit 25 N). No variant was dropped for force.

## Check on new development scenes 9082-9111 (once, rule: at least 6 more scenes than `two`)

| Method | Target >= 80 % | Rest <= 10 % | Whole goal | Blanket force on the person, peak N, median (highest) | On the forearm and hand, peak N, median (highest) | Forearm bare when held / 1 s / 3 s / end (mean) |
|---|---:|---:|---:|---:|---:|---:|
| `two` | 14 | 21 | **6** | 10.6 (15.9) | 0.7 (4.5) | 1.00 / 0.71 / 0.67 / 0.61 |
| `low3` | 16 | 20 | **7** | 11.0 (15.0) | 0.7 (2.4) | 0.99 / 0.75 / 0.69 / 0.65 |

Better in 4 scenes, worse in 3. **Rule missed.** On these scenes the forearm is covered again almost as often as with `two`. Over all 60 development scenes: 22 against 15, better in 11, worse in 4 (sign test p = 0.12). Force: median +0.5 N, highest 15.0 N.

## The two marks for the test
Not set and not tested, because no variant passed the check. No `LOWER_PLAN.md`. Test seeds 9300-9359 are unused.

## What limits this result
- **Points instead of grippers.** The grips have no body, no arm and no limit on their pull. They know exactly where the elbow, the wrist and the blanket are.
- **The height below the grip** comes from the blanket's start position, not the blanket at the moment of lowering, and from a grid with 9 cm between points.
- **The blanket does not touch itself.** It has 9 cm between its points. With self-contact the flap might stay on top of the lower layer, and the result might change.
- **Little room to go down.** On the chest the blanket under the grips is almost as high as the old height for letting go, so straight down gains only about 4 cm. Laying the loop flat (`arc6`) keeps the forearm bare, but the extra pull bares other parts. Since card 264 the right upper arm has lost 3 of its 5 points in the median, so the rest limit has a margin of one or two points. I did not find a way to keep both.
- **Few scenes.** `two` met the goal in 9 of 30 on the first set and 6 of 30 on the second. Differences of 1 to 6 scenes out of 30 can be chance.
- `arc6` was not tried on the check scenes, because the rule allowed one check.
- The `low3` runs on scenes 9000-9007 were made before the commit with the reasons was pushed; the reasons were not changed after them.

## Files
- `two_grips.py`: `ENDINGS` `low3`, `low15`, `arc6`, `arc6_a5`; `Fold.floor`, `Fold.way_down`; key `da` moves where the elbow-side grip holds.
- `release_diagnose.py`: rows now also hold `arm_n`, `grip_n`, `lost_parts`, `error`.
- `lower_summary.py`: prints every number in this file.
- `results/lower-dev-9000-9029.csv`, `results/lower-check-9082-9111.csv`: one row per scene (exposure when held, 0.2, 0.5, 1, 3 s after letting go and at the end).
- `results/lower-shape-dev.csv`: where the held edge and the next rows lie (`release_shape.py`), development scenes.

Signed: Claude (Anthropic), cloud session
