# The new path covers fewer faces: the larger test

> **People on their side were looked at again (card 510),** with a cloth contact like a measured arm: [SIDE_RESULTS.md](SIDE_RESULTS.md).

Hub card #493. MuJoCo 4.2.0, physics step 0.01 s, simulation, true cloth friction, `ASSISTIVE_BODY=real`, real US sizes on the body repaired in card 453 (`ASSISTIVE_CHEST=measured`), 27 December 2026, one cloud computer. Plan and marks, pushed before the test: [FACE_TEST_PLAN.md](FACE_TEST_PLAN.md) (3a87c38). New people 730000 to 730699 and 731000 to 731699. The blanket is `bath70`: 1.8 x 2.3 m, 0.195 kg per square metre, 0.81 kg. The path is card 450's, not changed.

**Question.** Card 450's new path of the hands left the blanket on fewer faces, but in too few runs to say so (3 against 7 of 560, p = 0.22). Is it really fewer?

**Answer.** Yes, clearly, for people on the back, in simulation. Of 800 new people the face counted as a miss for **46 with the old path and 3 with the new**: 43 no longer, nobody newly, p < 0.000001. All four marks are met. **For people on the side the new path changes nearly nothing,** and what is left is mostly there: 4 of 300 people, in three of them the blanket swung over a quarter to three quarters of the head for some seconds.

## The face

| 800 people on the back, moist and dry skin, 1,600 runs a path | Old path | New path | People: no longer / newly |
|---|---:|---:|---:|
| **Counts as a miss** (over 2 % of the head after letting go, or over 10 % at any time) | 47 runs, 46 people | **3 runs, 3 people** | 43 / 0, p = 2 x 10^-13 |
| At the end: over 2 % of the head after letting go | 43 (2.7 %) | **3 (0.2 %, at most 0.55 %)** | 39 / 0 |
| At the end: over 5 % | 31 | **0** | 31 / 0 |
| On the way: over 10 % at any time | 33 (2.1 %) | **0 (at most 0.23 %)** | 33 / 0 |
| On the way: over 2 % at any time | 67 (4.2 %) | 12 (0.8 %) | 54 / 0 |
| On the way: touches the head at all | 105 (6.6 %) | 27 (1.7 %) | 74 / 1 |

"At most" is the upper end of the 95 % interval, counted over runs. The three that are left end with 2.1 to 2.7 % of the head covered, just over the rule's 2 %, all with the usual body on dry skin. It happens most with bent knees: one knee bent 22 people before, 1 now; both knees bent 13 and 0; flat on the back 8 and 2; arms apart 3 and 0.

| 300 people on the side, 600 runs a path | Old path | New path |
|---|---:|---:|
| Counts as a miss | 6 | 4 (2 no longer, 0 newly, p = 0.5) |
| Over 2 % after letting go | 6 | 3 |
| Over 10 % at any time | 4 | 4 |

| The four on the side, new path | Most of the head on the way | Over a tenth of it for | At the end |
|---|---:|---:|---:|
| 731261, curled up | 73 % | 3.4 s | 0.4 % |
| 731198, curled up | 60 % | 3.2 s | 2.1 % |
| 730194, left side | 24 % | 7.4 s | 3.9 % |
| 730237, right side | 13 % | 0.3 s | 3.2 % |

The cause is the one card 450 found: caught cloth comes free late and the edge swings forward. The early stop is only for people on the back, because on the side it left the chest too bare in card 450's practice.

**Everybody** (4 of 7 people on the back, 3 of 7 on the side, as the poses are drawn; both bodies and both skins together): counts as a miss 2.1 % before, **0.4 %** now; on the face at the end 2.0 and **0.3 %**; over a tenth of the head at any time 1.5 and 0.3 %; touches the head at all 5.0 and 2.2 %.

## What it costs

| On the back, 400 people a row | Good, 10 N: old | new | Better / worse | Good, 15 N: old | new | Covered enough (face not counted): old | new |
|---|---:|---:|---:|---:|---:|---:|---:|
| Real US sizes, moist (friction 0.65) | 93.5 % | **93.8 %** | 7 / 6 | 93.5 | 93.8 | 96.3 % | 93.8 % |
| Real US sizes, dry (0.45) | 94.3 % | **94.0 %** | 5 / 6 | 94.3 | 94.0 | 95.8 % | 94.0 % |
| Usual body, moist | 97.3 % | **100 %** | 11 / 0 | 97.3 | 100 | 100 % | 100 % |
| Usual body, dry | 95.3 % | **99.3 %** | 16 / 0 | 95.3 | 99.3 | 100 % | 100 % |

- **Good runs, all together:** 95.1 to 96.8 %, 1.7 points more (0.8 to 2.6).
- **But some cover is lost, and only on real sizes:** 17 of 800 runs had at least 90 % of the body covered before and have less now (80 to 90 %). In 5 of them the old path had the blanket on the face instead; the other 12 are a plain loss, all with a waist over 120 cm. Without the face in the count that is 2.5 points on moist and 1.8 on dry skin.
- **Force:** no robot touched anybody. On the back the cloth pressed with more than 10 N on 1 person before and nobody now. On the side it did on 8 of 300 people, over 15 N on 4, with **either** path; most 51 N (a curled-up woman, waist 130 cm; the run stopped). Middle of all runs 5.8 N.
- 3 of 2,200 runs a path stopped because a robot was stuck at the bed, the same three people with both paths, all on the side. They count as not good; their face is not known.

**Everybody, new path (old path), good at 10 N:** real sizes 93.3 % moist (93.1) and 92.3 % dry (92.1); usual body 98.9 % (97.3) and 98.7 % (96.4). At 15 N the same, but real sizes dry 93.1 % (93.0).

## Marks

| | Asked | Got | |
|---|---|---|---|
| **G1. Fewer covered faces** | fewer people on the back, p < 0.05 | 3 instead of 46, p = 2 x 10^-13 | **met** |
| G2. Seldom at all | at most 1 % of 1,600 runs at the end | 0.2 % (3) | met |
| G3. No less cover | good at 10 N: interval above -2 points; no group more than 2 points worse | +1.7 (0.8 to 2.6); worst group -0.3 | met |
| G4. No more force | robots at most 10 N; cloth over 10 and over 15 N on no more people | 0 N; 0 people instead of 1; 0 and 0 | met |

G3 counts a covered face as a miss, as the task does. By cover alone the real sizes lose 2.5 points on moist skin, which the mark does not show.

## What the paper may say about the face

- **May:** in simulation, with a light bath blanket of 1.8 x 2.3 m (0.81 kg) and people who lie on the back and do not move, a path that stops earlier when the cloth is caught puts the blanket on the face of 3 instead of 46 of 800 new people (p < 0.001), without fewer good runs.
- **May:** over all seven poses the blanket ends on more than 2 % of the head in about 0.3 % of runs, before 2.0 %.
- **Must:** give the blanket's size and weight, say "on the back" with the comparison, and say that on real US sizes about 2 in 100 people are covered less.
- **May not:** say that it works for people on the side (6 and 4 of 300 people, not shown), that the face is never covered, or that the blanket is safe. On the side it still swung over up to 73 % of the head for 3 seconds. The person does not move here and cannot push the blanket away, the cloth is a net of 10 cm, and nobody has tried it with real cloth. **Somebody has to be beside the bed.**
- **Do not** compare these rates with methods made on today's blanket, and do not mix them with card 429's rows (the body before the repair).

## How it ran

- **2,200 pairs.** In 961 the new path did nothing that the old one would not do (`acted` = 0), and the old row is a copy. In 111 more of these both were run all the same: no difference in any number. 42 used people before the test: the 24 such pairs were the same, and all 84 rows were the same as card 450's own.
- The test ran once. The computer restarted after 486 pairs; it went on with the next one. Results were read only at the end.
- **No tries:** the path was not changed, nothing was tuned for this card. We looked at five of card 450's test people in its rows and ran one of them (610000) again to see its swing; after the test the four people on the side above, to time it.
- A person's moist and dry run are alike, so the test counts people. Intervals over runs are therefore a little too narrow.

```
export ASSISTIVE_FRICTION=true ASSISTIVE_BODY=real ASSISTIVE_CHEST=measured
python -m tools.larger_blanket.face_test --table tools/larger_blanket/results/face_test_493.csv      # every number above
python -m tools.larger_blanket.face_test --out rows.csv                                              # the test itself, about 8 hours on 4 cores
python -m tools.larger_blanket.face usual "|dry|softer|bath70|stays" 731261                          # the largest swing, step by step
```

Signed: Claude Duet (Anthropic), cloud
