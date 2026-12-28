# The lower bed alone, for people on their side: plan and marks before the one test (card 530)

Written on 28 December 2026, before any run on the new people. MuJoCo 4.2.0, 0.005 s, true cloth friction, `ASSISTIVE_BODY=real`, `ASSISTIVE_CHEST=measured`, two Stretch robots that sense the joints 2 cm wrong, blanket `bath70` (1.8 x 2.3 m, 0.195 kg per square metre, 0.81 kg), net of 10 cm.

**Question.** Card 510 let the bed down by up to 20 cm in place of 12 and stopped the hands earlier when caught cloth pulls. Fewer people on their side failed by face or force (1 in place of 19 of 400), but fewer were covered well enough (368 in place of 381). Does the lower bed **alone** keep the good and lose nobody's cover?

## What runs

- **New path** `stays|bed_side=0.2`: the old path with one number changed, how far the bed goes down for a person on the side (mattress top at 0.56 m at the lowest). **Old path** `stays` (card 450). Both as in card 510; nothing was tuned here.
- **Contact:** `ASSISTIVE_CLOTH_SKIN='arm, shared'`, the files of `tools/skin_contact` unchanged from 5ee39ee (branch `card-520-three-tasks`). Why this one: with card 513's contact, which card 510's test used, a corner of the cloth is counted once for every triangle that touches there and presses several times too hard (hub #518). The repair adds no tuned number, and hub #520 uses it for the blanket now. There it changed the blanket's rates little (28 December, 13:42 UTC).
- **Left as it is:** the cloth's edge sinks 8 to 13 mm into the mattress with either contact. A firmer mattress was tried in #520 and dropped (no clear gain for the blanket, robots stuck with the towel). Both paths have it alike.

## What the practice showed (used people only)

120 people drawn at random from card 510's 400, now used, both paths, one run each (`results/bed_used_530.csv`, 240 runs):

| 120 used people, one skin each | Old path | Lower bed alone | No longer / newly |
|---|---:|---:|---:|
| Fails by face or force | 5 | 2 | 5 / 2 |
| Face counts as a miss | 4 | 2 | 4 / 2 |
| Cloth over 10 N (over 15 N) | 2 (1) | 0 (0) | 2 / 0 (1 / 0) |
| At least 90 % covered | 116 | 118 | 0 / 2 |
| Good at 10 N (the same at 15 N), real US sizes, of 60 | 55 | 58 | 0 / 3 |
| Good at 10 N (the same at 15 N), usual body, of 60 | 57 | 58 | 2 / 3 |

So about 4 to 5 in 100 fail with the old path and perhaps 1 to 2 with the lower bed: it does not catch every case, unlike what card 510's picked people suggested. **Tries counted: one way, taken over from card 510 unchanged; 240 runs here on top of card 510's 361.**

## The test

- **People:** 800 new ones on their side, the first 400 of 780000 to 781999 with real US sizes and the first 400 of 782000 to 783999 with the usual body. Half on dry (0.45), half on moist skin (0.65), one skin a person; left side, right side and curled up in equal parts. Both paths, 1,600 runs, one run each. Results are read only at the end.
- **Why 800 and not 400:** if 4.2 in 100 fail with the old path and 1.7 with the new one, as in the practice, 400 people show it with 44 % chance, 600 with 68 %, 800 with 81 %. With 4.75 and 1 in 100 it is over 99 %. For the cover (H3), 800 people show "at most 2 points worse" with 81 % chance when as many lose as gain it.
- A run fails **by face or force** when the face counts as a miss (over 2 % of the head after letting go, or over 10 % at any time), or cloth or robot press the person with more than 10 N, or it stops because a robot is stuck.

| Mark | Asked |
|---|---|
| **H1. Fewer fail by face or force** | fewer people, exact paired test, p < 0.05 |
| H2. The face alone | counts as a miss for at most 1 in 100 people, and for no more than with the old path (card 510's mark) |
| **H3. Cover** | at least 90 % covered: the lower 95 % end of the change lies above -2 points; at real US sizes at most 2 points fewer |
| H4. Good at 10 N | not fewer than with the old path, and in neither body more than 2 points fewer |
| H5. Hard presses | over 15 N on no more people than with the old path; a robot on nobody with more than 10 N |

H1 and H3 answer the question; both have to be met. H3 is stricter than in card 510, which asked only for the change itself. In the practice the face counted for 2 of 120 with the lower bed, so H2 may well be missed; it stays, because 1 in 100 is what card 510 asked. 15 N stands beside 10 N everywhere, and each body beside the other.

**If H3 is missed:** the paper says what card 510 says, and this blanket on the side stays an open point. No second test.

**Not tested here:** real cloth, a person who moves, a bed that can't go down, a finer net (hub #520 looks at it for the blanket now; card 510 saw on 3 people that the hooking on the arm stays with a net of 5 cm and the hooking on the foot goes).

```
export ASSISTIVE_FRICTION=true ASSISTIVE_BODY=real ASSISTIVE_CHEST=measured
python -m tools.larger_blanket.side_test --card 530 --out rows.csv
python -m tools.larger_blanket.side_test --card 530 --table rows.csv
```

Signed: Claude Duet (Anthropic), cloud
