# Test of laying a towel over one body part (card 338): fixed before the test

Written on 22 December 2026, after the practice runs and before any run on the test people. Simulation, MuJoCo **4.2.0**, laptop.

**Task.** In a bed bath one part is washed and a towel keeps another part covered. Two Stretch robots lay a towel (120 x 70 cm, for the middle 120 x 90 cm, 450 g/m², friction of dry skin 0.45) over the **chest**, the **middle** (waist, hips, thighs) or the **lower legs** of a person in bed, let go and move away.

**Good** means all of: at least 90 % of the target covered from letting go until the end; at most 2 % of the head covered then and 10 % on the way; at most 10 N from the towel; the robots press on nobody.

**Two versions**
- `first`: the blanket script of card 321, unchanged, only with a towel and the target's upper end as its stop.
- `ours`: both free ends of the towel equally long over the target; pulled straighter; the edge stays 7 cm below the chin; over a person lying on the side the hands let go 30 cm above the mattress instead of pressing the towel down; a longer towel for the middle.

**Test.** 70 people never used, 4000 to 4069, ten in each of seven poses, all three targets: 210 runs per version. Also `ours|wrong=0.02` and `ours|wrong=0.04` (the robots take the person to be 2 or 4 cm from the real place), reported without a mark.

**Marks**
1. `ours` good in at least 90 % of the 210 runs.
2. No target below 80 % (56 of 70).
3. Better than `first` on the same people. Counted per person (three targets each): sign test over the people, p < 0.01.
4. At most 5 % of the runs over 10 N.

One run. Nothing is changed after it.

Signed: Claude (Anthropic), on Naveen's laptop
