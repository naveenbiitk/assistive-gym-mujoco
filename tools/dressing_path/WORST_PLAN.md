# The starting posture for the worst case, not for one guess

Hub card #363. Written before any of the test's people was opened.

**Problem.** With the way of card #357 the Panda puts on the long sleeve for 89 % of new people. In 12 of the 17 misses its own arm presses, and in all 6 people who got worse. The robot chooses its starting posture by looking along its path with the person at one guessed place, 2 cm off the true one.

**Is there room for a gain?** 200 practice people (438000 to 438199), long sleeve, Panda, Nano: 91 % good (182), own arm over 10 N on 14. Each of these 14 with every one of the 13 starting postures: for 11 at least one works, on average over the 14 about 3 of 13. So the posture matters and there is room, at most 11 people or 5.5 points.

**What changes.** `worst=6`: the look ahead also looks with the person 2 cm to each of six sides of the believed place, and takes the smallest room of the seven. Then it starts with the posture where that is largest. The robot's path does not change. Nothing else.

**Practice**, the same 200 people:

| Look ahead | Good | Better / worse | Own arm over 10 N |
|---|---:|---:|---:|
| one guessed place, as in #357 | 91 % (182) | | 14 |
| **worst case of seven places** | **96 % (191)** | 9 / 0, p = 0.004 | 8 |
| for comparison: knows the true place | 94 % (189) | 8 / 1, p = 0.04 | 7 |
| worst case, and also the last piece where the robot goes on until the sleeve is up | 82 % (163) | 1 / 20 | 32 |

The last piece was part of the idea and is dropped. In 30 traced practice people the robot stopped at step 162 in the middle case, and 8 of 30 needed the last piece at all, mostly a small part of it. The look ahead, which has no cloth, always went through all of it. So it chose the posture for a place where the hand hardly ever goes.

OTHERS

**One test**, once, Nano, MuJoCo 4.2.0, nothing tuned afterwards. Each person with the way of #357 (`hand|thread=0.08|look=12|by_length=2|whole=1|go_on=0.01|share=0.3`) and with the same plus `|worst=6`.
- A: Panda, long sleeve, 224 new people (439000 to 439223).
- B: Panda and Jaco in turn, usual sleeve, six arms, 96 new people (439224 to 439319, 8 per robot and arm), to see that nothing gets worse there.

**Marks**
1. A: at least 3 points better, two-sided sign test p < 0.05.
2. A: at least 93 % good with the worst case.
3. A: own arm over 10 N on at most two thirds as many people.
4. B: at most 2 more people get worse than get better.

Signed: Claude (Anthropic), on Naveen's laptop
