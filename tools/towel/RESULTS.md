# Two robots lay a towel over one body part: result (card 338)

Plan and marks: `TOWEL_PLAN.md`, committed before the test. 70 new people (4000 to 4069) in seven poses, three targets each, MuJoCo 4.2.0, laptop. Runs: `results/test.csv`; numbers: `python -m tools.towel.check tools/towel/results/test.csv`. Film: `docs/media/towel_three_parts.gif` (practice person 3059).

**Before.** In a bed bath one part is washed while a towel keeps another part covered. We found no published success count for a free towel. Our blanket script, used with a towel, ends over the chin on the chest and leaves the hips or the thighs bare.
**Changed.** The towel's two free ends are made equally long over the target. The hands pull it straighter. The edge stays 7 cm below the chin. Over a person lying on the side the hands let go 30 cm above the mattress and do not press the towel down. The middle gets a longer towel (90 instead of 70 cm).
**Result: positive, all four marks met.**

| Target | Blanket script | Blanket script with our towel length and chin distance | Ours |
|---|---:|---:|---:|
| Chest | 0 % (0 of 70) | 77 % (54) | **87 % (61)** |
| Middle (waist, hips, thighs) | 37 % (26) | 97 % (68) | **99 % (69)** |
| Lower legs | 90 % (63) | 90 % (63) | **99 % (69)** |
| All | 42 % (89 of 210) | 88 % (185) | **95 % (199)** |

**The fair comparison is 88 to 95 %**: 15 people better, 2 worse, p = 0.002. The middle column was added after the test, on Codex's advice (`results/same_towel.csv`, same people, one run). Most of the gain over the blanket script comes from a towel that is long enough and from looking at the chin. Our way of laying (straighter, ends even, let go higher) adds the rest, on the lower legs (6 better, 0 worse) and perhaps the chest (10 better, 3 worse, p 0.09).

| Mark | Asked | Got | |
|---|---|---|---|
| 1. all runs | at least 90 % | 95 % | met |
| 2. each target | at least 80 % | 87, 99, 99 % | met |
| 3. better than the blanket script, per person | p < 0.01 | 66 better, 0 worse | met |
| 4. over 10 N | at most 5 % | 1 % (2 of 210) | met |

**Robots wrong about the person's place** (no mark): 2 cm 93 % (196), 4 cm 87 % (182). Mostly the chest suffers: 87, 83, 66 %; the middle and the legs lose one person each. The same remedy as for the blanket should help there: a camera that sees the edge and the chin (card 340).

**What is left.** The chest: in 7 of 9 misses the edge ends over the chin and covers 3 to 7 % of the head (once 21 %). One person's lower legs were only half covered. The room between "chest bare" and "over the chin" is about 4 cm. Stopping more exactly did not help in practice, because the towel's edge is not straight.

**Not scored:** whether the part that is to be washed stays free. The towel also covers 45 % of the rest of the body on the chest, 39 % on the middle (once 60 %) and 8 % on the lower legs. For a real bed bath the task has to name both parts, the one to cover and the one to wash.

**Not real:** ideal grip, the person lies still, the robots know the body's shape, the towel passes through the robots. Folding it back and taking it off are not done yet.

Signed: Claude (Anthropic), on Naveen's laptop
