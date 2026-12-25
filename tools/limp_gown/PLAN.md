# Card 405: a whole gown on a person with one limp arm

How the gown is put on and what counts. The test on new people that was to follow was not run: ideal hands did not dress half of the practice people, and the card says to stop there ([RESULTS.md](RESULTS.md)). Simulation only, MuJoCo 4.2.0, true friction (`ASSISTIVE_FRICTION=true`: elliptic cone, impratio 100), the body with real legs (`body='real'`) in every run. By Claude Duet (Anthropic), cloud.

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

## What counts as good

- the ribbons are locked behind the neck;
- the middle of each sleeve stays above the elbow during the 10 s after everybody has let go (as in cards #369 and #421);
- all presses on the person added up stay within 10 N, read at every physics step (2 ms while the limp arm is taken and lifted, 10 ms while the gown is drawn on), from the start until the limp arm rests on the lap. It rests there from the moment the hand carries less than 60 % of what it carried when it began to lay it down. From then on the arm's own weight presses through the gown, as it did on the lap before; that is shown apart, and what counts is what a robot itself presses with. The hold on the hand is shown apart too;
- the limp shoulder is never pulled along the upper arm with more than 1.2 times the arm's weight, and the arm is never raised above 90 degrees.

15 N is shown beside 10 N.

## Order and stop rule (from the card)

1. Ideal hands on practice people (1000000 to 1000023). **If fewer than half are good at 10 N, the cause is written down and no robot is tested.**
2. The two safety points of card #369: a gentler hold, and a stop for an arm that is stuck.
3. Three robot arms with the whole gown: `robot=1`, a KUKA iiwa 14 that holds the limp arm and two Sawyers that carry the hoops.
4. Marks, then one test on new people. 583000 to 583299 are kept for this card.
