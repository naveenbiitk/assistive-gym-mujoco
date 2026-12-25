# Card 405: a whole gown on a person with one limp arm

Written before the test. Simulation only, MuJoCo 4.2.0, true friction (`ASSISTIVE_FRICTION=true`: elliptic cone, impratio 100), the body with real legs (`body='real'`) in every run. By Claude Duet (Anthropic), cloud.

## The question

Can robots put the whole hospital gown on a person with one limp arm, weak arm first, so that it stays on, within 10 N and without pulling on the weak shoulder?

## How it is done

1. **A slim hand takes the limp hand** where it lies, lifts the arm round the armrest and holds it out in front (card 369). The gown's left sleeve is already on its tube.
2. **Two C-shaped hoops** pinch the gown's armholes from outside (card 425). Each also carries a clamp that holds the upper edge of the back half, and the gown's lower part gathered up beside its handle, as carers gather a gown up. The limp arm's hoop goes 30 cm ahead.
   The person holds the good arm out in front. The hoops take turns, and the one that moves goes round in circles of 1.5 cm, so that the cloth slides instead of catching. After every 6 cm it goes back by 2 cm.
3. **Closing.** The clamps swing round the shoulders until the two ends of the neck ribbons meet behind the neck, where magnets lock them (caught within 8 mm, hold 6 N). Then each ribbon winds itself in, with at most 1 N, while the tools still hold the gown.
4. **Leaving.** The clamps draw back along themselves, the hoops swing out from under the arms. A tool that touches the person gives way at once.
5. The limp arm is laid on the lap cushion, the slim hand opens and leaves through the cuff. Then nobody touches the gown for 10 s.

**The cloth** is card 408's measured plain cotton, not the gym's stretchy sleeve: 0.13 to 0.2 kg/m2 and hardly any stretch along the threads. Stretchy cloth gives rates that do not hold for real fabric (card 395). Three gown sizes, chosen by the arm's circumference.

**What the robots know:** shoulder, elbow, wrist and hand of both arms, all wrong by the same 2 cm; the arm's weight, up to 15 % wrong; how thick arm, shoulder and neck are (a tape measure); how hard cloth and tools press on the person in all; the pull in their own wrists. A held hand is felt in the jaws, so there the place is right.

