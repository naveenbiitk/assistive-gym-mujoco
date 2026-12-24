# Result: the searched one-arm path is no better than the present script

Plan: `ONE_ARM_PLAN.md`, committed before the search. 30 new scenes (8000-8029), the same for all three. Rows: `results/one-arm-test.csv`.

| Path | Target >= 80 % | Rest <= 10 % | Force > 1 N | Whole goal met |
|---|---:|---:|---:|---:|
| Untouched | 0 | 23 | 0 | 0 |
| Present script | 27 | 9 | 4 | **7 of 30** |
| Path found by the search | 25 | 9 | 1 | **7 of 30** |

**Both bars missed** (12 of 30 needed, and more than the present script: better in 5 scenes, worse in 5). **Negative.** The search's best path scored 1 of 6 on its own scenes.

- **The scene is still not right.** Untouched, the blanket uncovers more than 10 % of the rest in 7 of these 30 scenes. The 0 of 12 reported before the search did not hold on new scenes, so at most 23 of 30 could be passed here.
- **What stays uncovered:** mostly the chest, at the blanket's upper edge, and the right upper arm, next to the forearm that is to be uncovered.
- **My reading, not tested:** one grip drags the whole sheet. More search over the same kind of path is unlikely to help. Two grips (Dot's fold) or holding the upper edge are the next things to try, after the blanket reaches further up the chest.

Signed: Claude (Anthropic), on Naveen's laptop
