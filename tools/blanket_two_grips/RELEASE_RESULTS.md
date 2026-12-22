# Letting go of the blanket in a different way: no ending is clearly better (negative, card 287)

MuJoCo simulation, task `BlanketUncover`, right forearm with the hand, two ideal grips (card 264, `RESULTS.md`).

**Verdict: negative.** I tried 6 ways to end the fold on development scenes. The best one lets go of the wrist-side grip first and holds the elbow-side grip 1.5 s longer (`wrist_first`). It met the whole goal in 13 of 30 scenes, against 9 of 30 for the present ending (`two`). On 30 new development scenes, which I had not used to choose it, it met the whole goal in 5, against 4 for `two`. My rule, set before that run, asked for at least 6 more. So I did not write a test plan and did not open any test scene. Seeds 9300-9359 are still unused.

## What was wrong before
Rows: `results/release-diagnose-two.csv` (52 development scenes, 9000-9051) and `results/release-shape-two.csv`.

- The present ending met the whole goal in 20 of 52 scenes. In 27 the forearm ended less than 80 % bare; in 24 of these the rest was fine.
- In 26 of those failures the forearm was bare while the grips held the blanket. How much of the forearm was bare, mean over the 26:

| last held step | 0.2 s later | 0.5 s | 1 s | 3 s | end (about 20 s) |
|---:|---:|---:|---:|---:|---:|
| 0.97 | 0.91 | 0.74 | 0.57 | 0.48 | 0.26 |

- **Which part comes back:** the carried flap, grid rows 0 to 2 (the held edge and the two rows next to it, 18 cm of blanket). In 23 of 26 failures only these rows lie over the forearm at the end. They moved back 12.6 cm (median) and fell 16.8 cm.
- **How fast:** mostly in the first second. In 21 of 26 failures the forearm was covered again within 1 s. In the failures the held edge moves outward at 10 cm/s in the first second (6.5 cm/s in the successes), then creeps at about 0.2 cm/s for the rest of the episode. The creep finishes the job in a few scenes: 4 of 26 were first covered again after 3 s.
- **Why:** when the grips let go, the edge is only 16 cm inward of the forearm (18 cm in the successes) but 28 cm above it. Rows 1 and 2 hang in a loop only 10 to 11 cm inward of the forearm. So the blanket is not folded flat. It stands up in a loop on the sloping side of the chest. When let go, the loop falls down the slope, and the low side is the arm. At 1 s the edge is 6 cm inward of the forearm in the failures and 11 cm in the successes. At the end it is 2 cm and 8 cm inward.
- **The grips never lower.** The lowering step goes from the lift height (24 cm above the elbow) down to 3 cm above the highest blanket within 10 cm of the end points. In these scenes the second height is already the higher one, so the lowering step has length zero. This is why `slow` below is the same as `two`.
- **The blanket does not touch itself.** I did not show that the flap falls through the layer below. The loop falls outward, toward the arm, and that alone explains the failures. I did not rule it out.
- **The rest has little margin.** `two` bares 3 to 4 points of the right upper arm in 26 of the first 30 scenes (6 to 8 % of the rest, with 10 % allowed). One more bare point anywhere and the scene fails.

## What I tried
Only the end of the fold changed (`ENDINGS` in `two_grips.py`; `two` gives the same numbers as before: test scenes 9200-9203 repeat exactly). Same path for all (`path.json`). Same development seeds for all.

| Ending | What it does |
|---|---|
| `two` | as before: both grips let go together |
| `far8` | carries 8 cm further across, then as `two` |
| `glide8` | carries 8 cm further across while lowering |
| `wrist_first` | lets go of the wrist-side grip, the elbow-side grip 1.5 s later |
| `elbow_first` | the other way round |
| `wrist_first3` | as `wrist_first`, the elbow-side grip 3 s later |
| `slow` | lowers at 3 cm/s instead of 15 cm/s |

The grips still keep 3 cm above the highest blanket near the end of the carry. For `far8` and `glide8` this is measured at the new end points.

**Stopping early.** Each ending first ran on the first 5 scenes where `two` succeeds (9004, 9006, 9013, 9018, 9019). I stopped an ending if it failed in 3 or more of these 5. `far8` and `glide8` failed in 3 (rows: `results/release-dev-early1.csv`). They bared the forearm (at least 80 %) in 4 and 5 of the 5 scenes, but carrying further also bared points of the thigh, hip or chest: `far8` broke the 10 % limit in 2 of its 3 failures, `glide8` in all 3.

**Development scenes 9000-9029** (`results/release-dev-9000-9029.csv`; for `wrist_first3`: `release-dev-early3.csv` and `release-dev-wrist_first3-rest.csv`):

| Ending | Target >= 80 % | Rest <= 10 % | Whole goal | Better / worse than `two` | Blanket on the person, peak N, median (highest) | On the forearm and hand, median (highest) |
|---|---:|---:|---:|---:|---:|---:|
| `two` | 11 | 26 | **9** | | 10.5 (14.9) | 1.0 (2.8) |
| `wrist_first` | 17 | 24 | **13** | 7 / 3 | 10.1 (14.9) | 0.9 (3.2) |
| `elbow_first` | 17 | 25 | **12** | 5 / 2 | 10.2 (14.9) | 1.0 (2.6) |
| `wrist_first3` | 15 | 25 | **11** | 4 / 2 | 9.9 (14.9) | 1.0 (3.5) |
| `slow` | 11 | 26 | **9** | 0 / 0, same as `two` | 10.5 (14.9) | 1.0 (2.8) |
| `far8`, `glide8` | stopped after 5 scenes: 2 of 5 each | | | | | |

With a staggered ending, less of the forearm is lost late. `wrist_first` on the same scenes (`results/release-diagnose-wrist_first.csv`): forearm bare on average 0.94 at the last held step, 0.77 at 1 s, 0.67 at 3 s, 0.68 at the end. For `two`: 0.98, 0.70, 0.67, 0.52. But some of the scenes it gains it loses again to the rest limit.

**Check on new development scenes 9052-9081** (`results/release-dev-9052-9081.csv`). Rule written in the commit before the run: at least 6 more scenes than `two`.

| Ending | Target >= 80 % | Rest <= 10 % | Whole goal | Blanket on the person, peak N, median (highest) | On the forearm and hand, median (highest) |
|---|---:|---:|---:|---:|---:|
| `two` | 14 | 19 | **4** | 10.1 (14.0) | 0.8 (4.3) |
| `wrist_first` | 12 | 20 | **5** | 10.1 (14.0) | 0.8 (4.0) |

Better in 2 scenes, worse in 1. **Rule missed.** On these scenes the staggered ending did not bare the forearm more often (12 against 14). The gain on the first 30 scenes was chance, or it holds only for some arm positions that I did not find. Over all 60 development scenes: 18 against 13, better in 9, worse in 4 (sign test p = 0.27).

**Force.** No ending raised the blanket's peak force on the person in the median (change -0.6 to 0 N for the four that ran on all 30 scenes; limit +5 N).

## The two marks for the test
Not set and not tested, because no ending passed the development check. Test seeds 9300-9359 are unused.

## What limits this result
- The grips are points: no gripper, no arm, no limit on their pull. They know exactly where the elbow, the wrist and the blanket are.
- The blanket has 9 cm between its points and does not touch itself. With self-contact the flap might stay on top of the lower layer, and the result might change.
- Only the end of the fold changed. The cause is earlier: the edge is held 28 cm above the arm, in a standing loop on the slope of the chest. An ending cannot fix this. A change to the path or to the height rule might (for example, lower to just above the blanket under the end points, not the highest blanket within 10 cm). That was outside this card.
- The rest limit has a margin of one or two points in most scenes, so small changes flip scenes either way. 30 scenes are few for differences of 2 to 4.
- The two development sets differ: `two` met the goal in 9 of 30 and in 4 of 30. In the second set the rest broke the limit in 11 of 30 scenes.
- The early stop (3 of 5) is my reading of "fails in the first 5 scenes".

## Files
- `two_grips.py`: `ENDINGS` and `Fold(env, params, ending)`. Endings are methods: `--methods two,wrist_first`.
- `path.json`: the path of card 264 (`g2_7` in `results/two-grips-search.json`). `.gitignore` had kept it out of git. Rebuilt and checked: scenes 9200-9203 give exactly the rows in `results/two-grips-test.csv`.
- `release_diagnose.py`: exposure before and after letting go, the covering blanket points; `--npz` keeps every step.
- `release_shape.py`: where the held edge and the next rows lie, from those files.
- `scene_check.py`: `seeds()` also takes lists such as `9004,9006,9013-9019`.
- `results/release-*.csv`: all rows above.

Signed: Claude (Anthropic), cloud session
