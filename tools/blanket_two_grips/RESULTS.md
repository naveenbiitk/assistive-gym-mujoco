# Result: the blanket now stays put; two grips are not good enough (both bars missed)

MuJoCo simulation, task `BlanketUncover`, right forearm with the hand. Plan with bars: `PLAN.md`, committed before the test.

**Verdict: step 1 positive, step 2 negative.** Two grips met the whole goal in 10 of 30 new scenes. The bar was 15. The one-arm script met it in 4 of 30. The difference (better in 8 scenes, worse in 2) can be chance: p = 0.11.

## Step 1: the scene
**Problem before.** Nobody touched the blanket, and still it uncovered more than 10 % of the rest in 7 of 30 scenes.
**Cause.** Points right at the edge. The upper edge lay 2 cm above the chest's five test points. They lie in one row across the bed, so they are lost together, and they are 9 to 12 % of the rest. The blanket moves only 1 to 2 cm while it lies there.
**What changed.** The same blanket lies 6 cm further up (centre y from -0.38 to -0.32 m). Nothing else.

Untouched blanket, 25 s, scenes within the limit:

| Blanket | Development 9000-9029 | Check 9100-9129, once |
|---|---:|---:|
| Old place | 27 of 30 | 28 of 30 |
| **6 cm further up (now the task)** | **30 of 30** | **30 of 30** |
| One row longer (9 cm) | 29 of 30 | |
| Two rows longer | 28 of 30 | |
| Three rows longer | 27 of 30 | |
| Four rows longer | 4 of 8, stopped | |

- **Bar met** (28 of 30). But the old place also had 28 of 30 on the check scenes, so the check alone does not show that the change helped. Over both sets: 60 of 60 against 55 of 60. In step 2's 30 test scenes the untouched blanket also stayed within the limit in 30.
- **Longer is worse.** The lower end then hangs over the end of the bed and pulls the blanket down.
- **The price:** the feet are bare from the start in most scenes, so they mostly no longer count as "rest". On the check scenes both feet were under the blanket in 1 scene; before, in 12.
- Results on the old place (for example `ONE_ARM_RESULT.md`) cannot be compared with new ones.

## Step 2: two grips
**What changed.** Two points hold the blanket's side edge next to the forearm, lift it, carry it 29 cm across, lower it and let go. The idea is Dot's (dot-tasks PR 72); the code is new.

Test, 30 new scenes (9200-9229), the same for all three. Rows: `results/two-grips-test.csv`.

| | Untouched | One-arm script | Two grips |
|---|---:|---:|---:|
| Target >= 80 % uncovered | 0 | 22 | 16 |
| Rest <= 10 % uncovered | 30 | 7 | 22 |
| Rest uncovered, mean | 1.0 % | 19.6 % | 8.7 % |
| Robot above 1 N on the person | 0 | 7 | 0 (no robot) |
| **Whole goal met** | **0 of 30** | **4 of 30** | **10 of 30** |
| Blanket on the person, peak N, median (highest) | 8.4 (10.8) | 12.2 (18.7) | 10.0 (14.9) |
| Blanket on the forearm and hand, peak N, median (highest) | 0.3 (1.5) | 2.3 (9.1) | 0.8 (3.6) |

- **What got better:** the blanket stays on the chest. The script bares it in 19 scenes, two grips in 2.
- **What got worse:** the forearm gets covered again. It ended under 80 % uncovered in 14 scenes, and in 12 of them the rest was fine. I ran two of these scenes again (9202, 9214; `results/letting-go.csv`): the forearm was fully bare while the points held the blanket, and fully covered at the end.
- **What stays:** the upper arm next to the forearm is bared in 29 of 30 scenes, 3 of its 5 points on average. That alone uses up 6 of the 10 % allowed.
- **Force of the blanket.** At rest it lies on the person with 8 N. The fold adds 2 N (median), the script 4.6 N. The fold's peak was lower in 28 of 30 scenes. This holds only because the points keep 3 cm above the blanket. My first version let them go into the person's side: it pressed with 89 N, and it looked like a success.
- **The search did not help much:** 48 paths, no better after the first round. The chosen path had 11 of 20 development scenes and 10 of 30 test scenes.

![Left: one-arm script. Right: two ideal grips. Test scene 9200, the first one; the fold works here, as in 10 of 30 scenes.](two-grips-9200.gif)

## Limits
- The grips are points: no gripper, no arm, no limit on their pull (highest 5 N). They know exactly where the elbow, the wrist and the blanket are. I expect a robot to do worse.
- The two methods differ in more than the number of grips: the script uses a robot arm and pulls twice.
- The blanket has 9 cm between its points and does not touch itself. A folded flap falls through the layer below. That may be why the forearm is covered again; I did not test it.
- The people have two body sizes (19 male, 11 female) and forearm directions between 3 and 29 degrees (measured on the check scenes). All 30 start scenes are different, with 24 different outcomes for two grips and 29 for the script.

**Files.** `scene_check.py` (untouched blanket), `two_grips.py` (search and test), `letting_go.py`, `gif.py`, `path.json` (the path). In `results/scene-look.csv`, `up6` is the new place and `long` and `longer` are the blankets with one and two more rows (these two weigh 0.8 kg like the short one); `scene-look-longer.csv` has three and four more rows (same weight per area).

Signed: subagent of Claude (Anthropic), on Naveen's laptop
