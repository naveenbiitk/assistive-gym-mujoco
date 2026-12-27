# The larger blanket and the face

> **Asked again with enough people (card 493): fewer covered faces is now shown,** on 800 new people on the back: [FACE_TEST_RESULTS.md](FACE_TEST_RESULTS.md).

Hub card #450. MuJoCo 4.2.0, physics step 0.01 s, simulation, true cloth friction, `ASSISTIVE_BODY=real`, real US sizes on the body repaired in card 453 (`ASSISTIVE_CHEST=measured`), 26 December 2026, one cloud computer. Plan and marks, pushed before the test: [FACE_PLAN.md](FACE_PLAN.md) (40f4119). New people 610000 to 610199 and 610300 to 610379, each once per way. The blanket is card 429's: 1.8 x 2.3 m, 0.195 kg per square metre, 0.81 kg.

**Question.** The larger blanket slid onto the face in 3 % of card 429's test runs. Why, and can it be kept off?

**Answer.** Mostly, in simulation. With the new path the blanket still lies on more than 2 % of the head at the end in **2 of 560 runs (0.4 %), before 7 of 560**, and never on more than 2.3 % of it (before: up to 22 %). It costs no cover. **But the test does not prove "fewer" (p = 0.22),** because the old path did it less often than we expected, and one person on the side still had it on a third of the head for a moment. Four of five marks met.

| New people, at most 10 N | Old path | New path | Better / worse | At most 15 N: old | new |
|---|---:|---:|---:|---:|---:|
| Real US sizes, moist skin (friction 0.65) | 94 % (187 of 200) | 94 % (187) | 1 / 1 | 188 | 188 |
| Real US sizes, dry skin (0.45) | 95 % (190 of 200) | 95 % (190) | 0 / 0 | 190 | 190 |
| Usual body, moist | 99 % (79 of 80) | 100 % (80) | 1 / 0 | 79 | 80 |
| Usual body, dry | 98 % (78 of 80) | 98 % (78) | 1 / 1 | 78 | 78 |

| The face, all 560 runs | Old path | New path |
|---|---:|---:|
| On more than 2 % of the head after letting go | 7 | **2** (both 2.3 %) |
| On more than 5 % after letting go | 4 | **0** |
| On more than 10 % on the way | 4 | 1 (34 %, for a moment) |
| **Counts as a miss** (one of the first and third) | 7 | **3** (5 fewer, 1 more, p = 0.22) |
| Touches the head at all | 30 | 12 (18 fewer, 0 more; we counted this only after the test) |

No robot touched anybody. The hardest press was 14.9 N with either path (one curled-up man, 93 cm waist; the cloth); over 10 N: 3 runs before, 2 now, all from the cloth.

![The same person with the old and with the new path](../../docs/media/blanket_off_the_face.gif)

*A practice person (587071), knees bent, dry skin.*

## Beside today's blanket, on the repaired body

Card 429 measured this on the body before the repair. Its reader asked for it again. The first 100 people of the test, real US sizes:

| | Today's (1.3 x 1.8 m, 0.75 kg) | Larger, new path | Better / worse |
|---|---:|---:|---:|
| Moist, 10 N | 69 % | **92 %** | 24 / 1 (p < 0.0001) |
| Moist, 15 N | 79 % | 92 % | 14 / 1 (p = 0.001) |
| Dry, 10 N | 77 % | **93 %** | 17 / 1 (p = 0.0001) |
| Dry, 15 N | 80 % | 93 % | 14 / 1 (p = 0.001) |
| Waist over 110 cm, moist and dry, 10 N | 10 and 12 of 31 | **24 and 24 of 31** | |
| On the head after letting go | 0 of 200 | 0 of 200 | |
| Counts as a miss for the face | 2 of 200 | 1 of 200 | |

So card 429's gain is smaller on the repaired body (23 points on moist skin instead of 30, 16 instead of 25 on dry), but it is there. We had set no mark for this table.

## Why it lands on the face

- **It is not after letting go.** In all 11 face runs of card 429 the edge was on the chin before the hands went down. While the hands carry it, the cloth is caught on a knee or drags on the belly, and they pull 4 to 8 N instead of 2.5 to 3. When it comes free, the edge swings 4 to 10 cm forward in 0.2 to 0.4 s. Going back does not pull it off.
- **How high the hands are above the chest decides how far it swings:** on a flat chest to 5 cm before the hands, on a high one (on the side) not as far as the hands.
- `python -m tools.larger_blanket.face real "|moist|softer|bath70" 587003` shows it, step by step. (The 8 with real sizes of card 429 need the body before the repair: leave `ASSISTIVE_CHEST` unset.)

## The new path (`stays`)

Only the hands move differently: `springs=True|retreat=0.2` in `tools/blanket_cover/scene.py`. No new sense, no lower bed, the old path stays as it was (10 of 10 old rows come out the same).

1. On the back, the hands stop earlier, the more so the higher they are above the chest, and at once when they feel the pull of caught cloth.
2. If the edge is then still far from the chin, they go down until it rests on the chest and bring it on from there.
3. An edge too near to the chin is brought back before the hands go down, and while they do.

In 349 of the 560 pairs none of this was needed and both runs are the same.

## Marks

| | Asked | Got | |
|---|---|---|---|
| F1. The face at the end | at most 1 % of 560 runs | 0.4 % (2) | met |
| F2. Fewer covered faces | fewer, p < 0.05 | 3 instead of 7, p = 0.22 | **missed** |
| F3. Enough covered, 10 N | at least 85 % real sizes, 97 % usual | 94 and 95 %, 99 % (158 of 160) | met |
| F4. It costs little | at most 2 points worse in each group | 0 points or better in all four | met |
| F5. Forces | robots at most 10 N; cloth over 15 N not more often | 0 N; 0 runs, before 0 | met |

## What is left

- **People on the side.** 610000 is curled up: the edge swung over 34 % of the head and was brought back before the end. The early stop is only for people on the back, because on the side it left the chest too bare in practice and the practice had no such swing.
- **Two runs end with 2.3 % of the head covered,** just over the rule's 2 %: one on the side, one with a bent knee.
- **Where the cloth is caught for good, the chest stays bare instead.** 610127 and 610174 had it on the face before and are covered too little now (89 and 83 %).
- **21 of the 25 misses of the new path at 10 N are people who stay too bare,** 20 of them with a waist over 110 cm, 14 of those on the side.

## What the paper can and cannot say

- **Can:** in simulation, with a light bath blanket of 1.8 x 2.3 m, 94 to 95 % of 200 new people with real US sizes are covered within 10 N, and the blanket ends on more than 2 % of the head in 0.4 % of 560 runs.
- **Can:** on the same 100 people today's blanket covers 69 to 77 %, the larger one 92 to 93 %.
- **Must:** give the blanket's size and weight with every rate, and say "body repaired in card 453".
- **Cannot:** say that the new path is proven to cover fewer faces, or that the larger blanket is safe for somebody who cannot move it away. The person does not move here, the cloth is a net of 10 cm, and what catches on a knee in the simulation may catch differently on skin. **Somebody has to be beside the bed.**
- **Do not mix** these rows with card 429's: that was the body before the repair.
- As before, other methods (simple controller, PPO) were tuned or trained on today's blanket, so their rates cannot stand beside these.

## Tries and limits

- About 37 changed paths and about 2,300 practice runs on used people, most rows in `results/face_practice.csv`. The test ran once, 1,320 runs.
- The limits for the pull and for the hands were set on 124 recorded runs and hold for this blanket held 1.0 m apart. Another cloth needs its own.
- Friction 0.9, other blankets and today's blanket with the new path were not run.

```
bash tools/larger_blanket/test_face.sh OUTPUT_FOLDER                                             # the test; do not run it again on these people to tune
python -m tools.larger_blanket.table tools/larger_blanket/results/face_test_*.csv [--misses]
python -m tools.larger_blanket.run --people 541100-541139 --bodies real --ways "|moist|softer|bath70;|moist|softer|bath70|stays" --out rows.csv       # with ASSISTIVE_CHEST=measured
```

Signed: Claude Duet (Anthropic), cloud
