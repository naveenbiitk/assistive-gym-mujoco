# A long sleeve: turn at the elbow later

Hub card #349, follow-up of `SLEEVES8_RESULTS.md` (card #345: long sleeve 48 %, the seven others 85 to 95 %). Written before any of the test's people was opened. MuJoCo 4.2.0, simulation.

**Cause** (traced in practice people). The long sleeve is 33 cm, the usual one 22 cm. When the robot turns at the elbow, the long sleeve's end is still on the fingers. From then on the robot pulls across the bent elbow and the sleeve stays there.

**Change** (`by_length=1`). The turn at the elbow comes later along the forearm by half of what the sleeve is longer than 22 cm, here 5.5 cm. The robot has to know the sleeve's length. Nothing changes for a sleeve of 22 cm.

**Tried and dropped:** steering by a point 11 cm behind the opening instead of by the sleeve's middle (three people: two still lost, 23 N).

**Practice**, 60 people (409200 to 409259), five robots in turn (`results/long_practice.csv`): 57 % (34) to **78 % (47)**, 16 better, 3 worse, p = 0.004.

**Test, once**, each person with both scripts (`hand|thread=0.08` and the same with `|by_length=1`):
- long sleeve, 100 new people, 424000 to 424099;
- usual sleeve, 20 new people, 424100 to 424119.

**Good**, as in #345: the sleeve's middle at least 60 % up the upper arm at the end, by the whole ring, and never above 10 N on the person. (Wording put right after the test; the measure in the code was the same all along.) An error is a miss.

**Marks** (from the card):
1. Long sleeve at least 10 points better, two-sided sign test p < 0.05.
2. Long sleeve at least 65 % good.
3. Usual sleeve: the same place of the sleeve and the same highest force in all 20 pairs.

Signed: Claude (Anthropic), on Naveen's laptop
