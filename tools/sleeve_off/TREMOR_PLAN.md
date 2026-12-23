# Taking a sleeve off a trembling arm: close the hand at the right moment

Hub card #348, follow-up of `RESULTS.md` (card #339). Written before any of the test's people was opened. MuJoCo 4.2.0, simulation.

**Problem.** The script of #339 works for 93 % (172 of 185) of the people without tremor and for 58 % (29 of 50) with it. All misses with tremor go over 10 N.

**Cause** (contacts read in practice, not as the card first said). Pulling slower or giving way does not lower the highest force. It comes when the hand closes on the cuff: at a random moment of the swing, and if the arm is just away from the hand it swings back into the held cloth. In one case the robot also missed the tremor, because the elbow swung and the wrist did not.

**Change** (`moment=True`). When elbow or wrist swings, the robot watches arm and cuff for six steps, takes the moment at which the held edge stays clear of all places the arm was seen at, and closes the hand when the arm is there again. Without a swing nothing is different.

**Practice**, 60 people with tremor (from 422000 on), each once, 59 with the sleeve on at the start (`results/tremor_practice.csv`):

| Script | Good |
|---|---:|
| #339 | 66 % (39 of 59) |
| **with the right moment** | **81 % (48)**, 9 better, 0 worse |
| the same and pulling more gently | 81 % (48): no further gain, dropped |

These were the two practice rounds the card allows.

**Test, once.** Five robots and four arm positions in turn, scripts `ours` and `ours|moment=True`, both on the same people:
- the first 120 people with tremor from 423000 on;
- the first 60 people without tremor from 423000 on.

**Good:** the whole sleeve off and never above 10 N on the person, counted as in #339. A person counts if the sleeve's middle is at least 40 % up the upper arm after the arm has moved. An error is a miss. Each person is one pair.

**Marks** (from the card):
1. With tremor at least 10 points better, two-sided sign test p < 0.05.
2. With tremor at least 70 % good.
3. Without tremor nothing changes: the same rings left and the same highest force in every pair.

**Known limit.** The rule reads the exact places of arm and cuff ten times a second. A real robot would have to measure them with a camera; that is not tested here.

Signed: Claude (Anthropic), on Naveen's laptop
