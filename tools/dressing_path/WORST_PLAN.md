# The starting posture: not the worst case, but the part of the path the robot really goes

Hub card #363. Written before any of the test's people was opened. The card's own idea, the worst case, did not hold in practice and is dropped. What is tested is another change that came out of the same practice people.

**Problem.** With the way of card #357 the Panda puts on the long sleeve for 89 % of new people. In 12 of the 17 misses its own arm presses, and in all 6 people who got worse. The robot chooses its starting posture by looking along its path with the person at one guessed place, 2 cm off the true one.

**Is there room for a gain?** 200 practice people (438000 to 438199), long sleeve, Panda, Nano: 91 % good (182), own arm over 10 N on 14. Each of these 14 with every one of the 13 starting postures: for 11 at least one works. So there is room, at most 11 people or 5.5 points.

**The idea of the card: the worst case. Dropped.** The look ahead also looks with the person 2 cm to each of six sides of the believed place and takes the smallest room of the seven.

| Practice | One guessed place (#357) | Worst of seven places | Better / worse |
|---|---:|---:|---:|
| Panda, long sleeve, 200 people | 91 % (182) | 96 % (191) | 9 / 0, p = 0.004 |
| the same, and also the extended pull at the end | 91 % (182) | 82 % (163) | 1 / 20 |
| Panda and Jaco, usual sleeve, six arms, 120 people | 96 % (115) | 91 % (109) | 0 / 6, p = 0.03 |

It helps the long sleeve and hurts the usual one: all 6 are with the Panda, 4 with the arm raised more, 2 with an elbow that bends during the pull. The extended pull hurts clearly.

**Why, as far as it was looked at.** All 13 postures were run for 120 practice scenes with the Panda (60 long sleeve, 60 usual sleeve, half of these with the arm raised more) and compared with what the look ahead sees. Some posture works in 97 and 98 % of them. 24 rules for choosing were compared on these runs; the ones that matter:

| Rule | Long sleeve, of 60 | Usual sleeve, of 60 |
|---|---:|---:|
| one guessed place, to step 175 (#357) | 53 | 55 |
| worst of seven, to step 175 | 56 | 48 |
| the true place, to step 175 | 56 | 57 |
| one guessed place, to step 160 | 56 | 53 |
| **one guessed place, to step 160, hand within 4 cm of its path first** | **56** | **55** |

The robot stops when the sleeve is up, for the long sleeve at step 162 in the middle case. The look ahead has no cloth, does not know this and always went on to step 175.

**What changes.** `until=160|lag=0.04`, two settings of one look ahead: it ends at step 160 (later by as many steps as bringing the opening over the hand took longer than planned), and postures whose hand falls 4 cm or more behind its path come last. The robot's path and the one guessed place stay as they are. This rule was picked from 24 on the 120 scenes above, so its result there is too good.

**Practice with real runs of this rule**

| | #357 | New | Better / worse | Own arm over 10 N |
|---|---:|---:|---:|---:|
| Panda, long sleeve, 200 people | 91 % (182) | 94.5 % (189) | 7 / 0, p = 0.02 | 14, then 9 |
| of these, the 60 the rule was picked on | 87 % (52) | 93 % (56) | 4 / 0 | 6, then 4 |
| of these, the other 140 | 93 % (130) | 95 % (133) | 3 / 0 | 8, then 5 |
| Panda and Jaco, usual sleeve, six arms, 120 people | 96 % (115) | 96 % (115) | 0 / 0 | 1, then 1 |

The fair part is the 140: about 2 points. If the true gain is as large as over all 200 people, a test of 224 passes mark 1 with a chance of about 65 %; if it is as in the 140, only about 25 %. So a miss of mark 1 would not show that the change does nothing.

**One test**, once, Nano, MuJoCo 4.2.0, nothing tuned afterwards. Each person with the way of #357 (`hand|thread=0.08|look=12|by_length=2|whole=1|go_on=0.01|share=0.3`) and with the same plus `|until=160|lag=0.04`.
- A: Panda, long sleeve, 224 new people (439000 to 439223).
- B: Panda and Jaco in turn, usual sleeve, six arms, 96 new people (439224 to 439319, 8 per robot and arm), to see that nothing gets worse there.

**Marks**
1. A: more people get better than worse, two-sided sign test p < 0.05.
2. A: at least 2 points better.
3. A: own arm over 10 N on at most three quarters as many people.
4. B: at most 2 more people get worse than get better.

The change is kept only if all four pass.

Signed: Claude (Anthropic), on Naveen's laptop
