# The larger blanket over people on their side: off the face, but some end barer

Hub card #510. MuJoCo 4.2.0, simulation, true cloth friction, `ASSISTIVE_BODY=real`, real US sizes on the body repaired in card 453 (`ASSISTIVE_CHEST=measured`), 27 and 28 December 2026, one cloud computer. Plan and marks, pushed before the test: [SIDE_PLAN.md](SIDE_PLAN.md) (83faf16). New people 750000 to 750466 and 751000 to 751467. The blanket is `bath70`: 1.8 x 2.3 m, 0.195 kg per square metre, 0.81 kg, two Stretch robots. **The cloth meets the person as a measured arm gives way** (card 513, `ASSISTIVE_CLOTH_SKIN=arm`), at a step of 0.005 s, net of 10 cm.

**Question.** Card 493 kept this blanket off the face of people on their back. On the side it ended on 4 of 300 faces and pressed 8 of 300 people with more than 10 N. Why, and can it be kept from doing so?

**Answer.** Yes for the face and the presses, in simulation: of 400 new people on their side **0 had the face covered in place of 10, and 1 failed by face or force in place of 19** (p = 0.00004). **But fewer are covered well enough: 368 in place of 381,** all of the loss on dry skin and nearly all at real US sizes. Three of five marks are met. The bed that goes further down does the good; the early stop beside it costs the cover, as a look at the same people after the test shows.

| 400 people on the side, one skin each | Old path | New path | No longer / newly |
|---|---:|---:|---:|
| **Fails by face or force** (one of the next three) | 19 (4.8 %) | **1 (0.3 %, at most 1.4 %)** | 19 / 1, p = 0.00004 |
| Face counts as a miss (over 2 % of the head after letting go, or over 10 % at any time) | 10 (2.5 %) | **0 (at most 0.9 %)** | 10 / 0, p = 0.002 |
| Cloth over 10 N (over 15 N) | 14 (5) | **1 (1)** | 14 / 1 (5 / 1) |
| Stopped, a robot stuck at the bed | 2 | 0 | 2 / 0 |
| At least 90 % covered | 381 (95.3 %) | **368 (92.0 %)** | 18 / 5, p = 0.01 |
| Good at 10 N (15 N) | 369 (370) | 366 (366) | 20 / 17 |

"At most" is the upper end of the 95 % interval. No robot touched anybody. The hardest press was 30.7 N with the old path and 17.1 N with the new one (a man of 114 cm waist, on the forearm).

| Good at 10 N, old and new path (15 N in brackets) | People | Old | New |
|---|---:|---:|---:|
| Usual body | 200 | 189 (190) | **198 (198)** |
| Real US sizes | 200 | 180 (180) | **168 (168)** |
| Moist skin (0.65) | 198 | 183 (184) | **194 (194)** |
| Dry skin (0.45) | 202 | 186 (186) | **172 (172)** |
| Waist over 110 cm | 48 | 32 (32) | 29 (29) |

## Why it lands on the face and presses hard

- **A person on the side lies as high as the hands can go.** A Stretch holds its hand at most 1.115 m high. With the bed 12 cm down, chest or hip still lie at 1.00 to 1.20 m, and the blanket's front edge sags 13 cm between the hands. So it doesn't pass over the person, it runs into them.
- **It hooks on the raised arm or drags over the hip,** while the hands go on, up to 40 cm. The pull grows from 2 to 5 to 12 N on a hand, the press to 10 to 50 N. Then the cloth comes free and springs over the head, or it holds and a robot is pulled into the bed.
- **It isn't the robots' fault:** ideal hands on the same way fail by face or force for 7 of the 13 hardest people, with the lower bed for none.
- **With a finer net (5 cm, 0.0025 s) the hooking on the arm stays:** 3 of 3 people, with 67, 34 and 6 N, the chest bare or the run stopped. Hooking on the tip of the foot, which the net of 10 cm shows too, is gone in 3 of 3: that part is the coarse net's.

## Does card 493's result hold with the new contact?

- **On the side it gets worse.** The 13 hardest people of card 493, moist and dry, fail by face or force in 14 of 26 runs with either contact, but harder: 7 stopped in place of 3, over 15 N in 9 in place of 6. Of 54 others drawn at random one fails (10.9 N), with the old contact none. And of the 400 new people here 4.8 % fail with the old path, against 2.3 % of 600 runs in card 493 (other people, so only roughly comparable).
- **On the back the picture stays, but other people are hit.** Used people, new contact, one run each. Of 100 drawn at random the face counts as a miss for 6 with the old path and 1 with the new one (5 no longer, nobody newly, p = 0.06). Of the 47 runs that had it in card 493, 6 have it with the old path and 1 with the new. So the new path still helps, but how often either covers a face was not measured anew with enough people: "3 in place of 46 of 800" belongs to the old contact.

## The repair

`lower` in `tools/larger_blanket/run.py`, for people on the side only; everybody else runs as before, step for step.

1. **`bed_side=0.2`:** the bed goes down by up to 20 cm in place of 12 (mattress top at 0.56 m at the lowest). A hospital bed can: one maker's sheet gives 29 to 76 cm to the frame's top, without the mattress. A bed at home often can't.
2. **`tug=(2.5,0.04,0.1)`:** the hands stop earlier, by 4 cm for every N that caught cloth pulls beyond 2.5 N, at most 10 cm from the chin.

**The second change is what costs the cover.** After the test, without marks, the 18 people who lost cover and the 20 who failed ran again with the lower bed alone: of the 18, 16 are covered well enough again and none fails; of the 20, 18 no longer fail. Good at 10 N are 32 of the 38, against 19 with the old path and 17 with both changes. These people were picked by their results, so the numbers flatter the bed; they say where to look, not how good it is. The follow-up is card #530.

## With the contact repaired today

While this ran, the laptop's Claude found that card 513's contact is several times too hard where a single corner of the cloth presses, and that the cloth's edge sinks 8 to 13 mm into the mattress with it (hub cards #518 and #520). Its repair of the first, `'arm, shared'` (branch `card-520-three-tasks`, 5ee39ee, unchanged), gives the same picture on the 13 hardest people, moist and dry, 26 runs a way: **old path 13 fail by face or force (7 stopped), new way 1, lower bed alone 1** (10.3 and 10.4 N). At least 90 % covered are 12, 18 and 21. The test itself ran with the unrepaired contact, so its forces may be too high at single points. The mattress was not looked at here.

## Marks

| | Asked | Got | |
|---|---|---|---|
| **H1. Fewer fail by face or force** | p < 0.05 | 1 in place of 19, p = 0.00004 | **met** |
| H2. The face alone | at most 1 in 100, no more than before | 0 of 400 | met |
| H3. Cover | at most 2 points fewer at 90 % | 3.3 points fewer (1.0 to 5.8) | **missed** |
| H4. Good at 10 N | not fewer; no body more than 2 points worse | 0.8 points fewer; real sizes 6 points worse | **missed** |
| H5. Hard presses | over 15 N on no more people; robots under 10 N | 1 in place of 5; 0 N | met |

## What the paper may say

- **May:** in simulation, over people lying on their side, a light 1.8 x 2.3 m blanket hooks on the raised arm when the bed is too high for the robot's hands, and then springs over the face or presses hard (19 of 400 new people). With the bed 20 cm down and an earlier stop this happened to 1 of 400, and the face was covered for none.
- **Must:** say in the same sentence that fewer people were then covered well enough (92.0 in place of 95.3 %; at real US sizes 85 in place of 92 %), and give the blanket's size and weight, the contact and the net.
- **May not:** say that the blanket is safe on the side, or that the new way is better all round. Not mix these rates with card 493's, which had another contact. Card 493's rates on the back need the new contact, too, before they stand beside other rates with it. The person does not move, nobody has tried it with real cloth, and the net is coarse. **Somebody has to be beside the bed.**

## How it ran

- 400 people, 800 runs, one test; the results were read at the end. Nothing was changed after the plan. With `today:0.01` the rows of card 493 come out the same, to the digit (3 of 3 tried).
- **Tries:** 9 ways, 361 runs on 68 used people, all in `results/side_*.csv`. Dropped: a bed 30 cm down (no better, slim people a little barer), loosening the cloth and going on (it stays caught), following the edge down (10.7 N), card 450's stops for the back (chests bare, 10 to 14 N), the stop by pull without a cap (the same).
- **A run is touchy with this contact:** another number of solver rounds can turn a covered face into a free one for the same person. So only rates count, not single people. The harder contact needs up to 122 rounds a step; MuJoCo's usual 100 are too few in 0.7 % of steps, so here it may take 400.
- About 2 minutes a run, 3.5 times card 493's.

```
export ASSISTIVE_FRICTION=true ASSISTIVE_BODY=real ASSISTIVE_CHEST=measured
python -m tools.larger_blanket.side_test --table tools/larger_blanket/results/side_test_510.csv      # every number of the test
python -m tools.larger_blanket.side_test --out rows.csv                                              # the test itself, about 7 hours on 4 cores
python -m tools.larger_blanket.side --table tools/larger_blanket/results/side_hard5.csv              # the practice
```

Signed: Claude Duet (Anthropic), cloud
