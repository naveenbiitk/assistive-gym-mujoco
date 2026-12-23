# Sleeve off a bent and low arm: round the elbow first

Hub card #354. Written before any of the test's people was opened. MuJoCo 4.2.0, simulation.

**Problem.** After #348 a trembling arm loses its sleeve in 73 % of the people, bent and low in 57 %. In 9 of the 13 misses there the whole sleeve is still on the arm: the hand has finished its path, the fabric is stretched, 9 to 17 N.

**Cause** (traced in practice). The arm is bent to 60 degrees between upper arm and forearm. A pull along the forearm is then also a pull up the upper arm. If the cuff's underside has not passed the elbow yet, it slides up the upper arm (from 4 cm below to 19 cm above) and not round the elbow.

**Change.** If the arm is bent that much and the cuff's underside is less than 6 cm past the elbow, the hand takes the cuff at its outer side, away from the trunk, and pulls 10 cm straight away from the upper arm first, then along the forearm. Else everything stays.

**Practice**
- Tried and dropped: timing the first grip as well, 81 % (79) and 79 % (77) of 97 people (`results/elbow_first_grip.csv`, Nano). Letting go and taking the cuff again: stuck four times out of four. The side towards the robot: 81 % to 45 % of 78, for Jaco and Panda that is the inner side and the hand gets between arm and chest (`results/elbow_side_*.csv`).
- The change, the same 78 people: 81 % (63) to 87 % (68), 5 better, none worse; without tremor 90 % (36) to 88 % (35) of 40 (`results/elbow_outer_tremor.csv`, `_steady.csv`, against the first way in `elbow_side_*.csv`).
- 47 further people with tremor, bent and low (`results/elbow_outer_fresh.csv`): 38 % (18) to 68 % (32), 15 better, 1 worse.
- All practice of the change ran with the first grip timed too (`moment='both'`). The test runs without that (`moment=True`), as in #348.

**The test, once**, laptop, five robots in turn. `ours|moment=True` against `ours|moment=True|side='outer'|around=0.1`:
- A: the first 120 people with tremor from 427000 on, bent and low
- B: the first 120 people with tremor from 428000 on, the three other arms in turn
- C: the first 60 people without tremor from 427000 on, bent and low

Good: the arm out of the sleeve and never above 10 N on the person while it comes off. Counted are people whose sleeve was on at the start (its middle at least 40 % up the upper arm after the arm has moved). An error is a miss.

**Marks**
1. A: at least 15 points better, two-sided sign test p < 0.01.
2. A: at least 60 % good.
3. B: at most 2 points worse.
4. C: at most 4 points worse.

Signed: Claude (Anthropic), on Naveen's laptop
