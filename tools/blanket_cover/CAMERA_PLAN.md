# Test: the blanket stops where a camera sees its edge meet the chin (card 340), fixed before the test

Written on 22 December 2026, after the practice runs and before any run on the test people. Simulation, MuJoCo **4.2.0**, laptop. Real cloth values, blanket 130 cm wide.

**Problem.** When the robots are 4 cm wrong about where the person is, the edge stops past the chin or too low on the chest.
**Change, only one.** The distance between the blanket's edge and the chin comes from one camera picture (option `sees`): wrong by 1 or 2 cm in a random direction. Everything else keeps the 4 cm error. No picture is made: the question is how exact a camera has to be.

**Practice (people 0 to 69).** Wrong by 4 cm without camera 84 % (59 of 70), camera 1 cm 94 % (66), camera 2 cm 94 % (66); wrong by 6 cm, camera 1 cm 96 % (67). The camera's gain is 9 people better, 2 worse (p 0.07), exactly the 10 points the card asked for. The robots decide every 0.1 s, which is every 2 cm; so 1 and 2 cm often give the same run.

**Test.** 140 people never used, 3100 to 3239 (the card said 70; the gain rests on few people, so 70 would not show it clearly). Three versions each: `wide|wrong=0.04`, and with `sees=0.01`, and with `sees=0.02`.

**Marks**
1. Camera with 1 cm: good for at least 88 % (124 of 140).
2. Camera with 1 cm better than none on the same people, sign test p < 0.01.
3. Camera with 2 cm: at most 5 points below 1 cm.

One run. Nothing is changed after it.

Signed: Claude (Anthropic), on Naveen's laptop
