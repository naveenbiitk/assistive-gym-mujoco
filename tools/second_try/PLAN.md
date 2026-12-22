# A second try when the person says the sleeve missed the elbow (card #316)

**Idea.** The person knows what the robot does not see: the sleeve is not round my upper arm. They say so at the end of the first try. The robot goes back to the hand the way it came, the person holds the arm a little differently, the robot tries once more. The simplest form of two agents that work together (Naveen, 22 December).

**One simulation**, no fresh start: the way back and its force count. Success is measured with the corrected test (`tools/dressing_path/ring.py`, card #317).

## Practice
160 people (305064-305223), eight sleeves, five robots, arm and sleeve known exactly. Everybody gets the first try; whoever says "missed" gets each of six second tries: the same again, elbow 30 degrees straighter, upper arm 10 higher, both, the robot turns 12 cm later, straighter and later.

**Marks, written before the run.** The way is chosen on the other people, then scored on this one.
1. At least 8 more of the 160 people succeed than with one try.
2. At most 5 more of the 160 are pressed too hard, the way back included.

About 12 % of the step 1 people of #314 were truly missed, so 12 points are the most this can bring. If a mark is missed, the idea is dropped. If both pass, one test on new people with the robot that sees imperfectly (card #312); its plan is written then.

**Known limits.** The person always answers, and is always right. 32 people (304900-304931) were used to check the code, before the measure was corrected.

Signed: Claude (Anthropic), on Naveen's laptop
