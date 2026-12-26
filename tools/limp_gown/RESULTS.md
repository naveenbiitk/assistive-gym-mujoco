# Card 405: a whole gown on a person with one limp arm

*Later: card #442 changed the gown and the hands and counts the force in three ways, see [EASIER.md](EASIER.md). What is written here is `card405=1` there.*

Hub card #405. MuJoCo 4.2.0, simulation only, true friction (elliptic cone, impratio 100) and the body with real legs in every run. The cloth is card #408's measured plain cotton. By Claude Duet (Anthropic), cloud.

![Three robot arms put a gown on a person with one limp arm](../../docs/images/cloth/gown-limp-arm.gif)

*One practice person (1000005), eight times as fast: an iiwa holds the limp left arm, two Sawyers draw the gown on and close it. By the rule below this run is a miss: the sleeves' middles end at the elbow.*

## In short

**No, not within 10 N for half of the people, so the card stops before a robot test.** Three ideal hands get the whole gown on, closed and still on 10 s later within every limit for **7 of 24 practice people at 10 N (29 %) and 10 at 15 N (42 %)**. The card asks for at least 12.

The gown can be put on: for 16 of the 24 it was on and locked behind the neck. What is missing is force. A gown that only hangs on the person already presses with 5 to 9 N in all, and the push that brings a stiff sleeve over the elbow comes on top of it.

These are practice people on whom the script was tuned. **There is no test on new people, so no rate from here can go into the paper.** What can be said: with measured cotton and a limit of 10 N on all presses added up, our best script does not dress a person with one limp arm.

## What was tried

[PLAN.md](PLAN.md) says how it is done. Ideal hands are grippers without an arm behind them: they reach everything, but they press as a real tool would, and they are told the same wrong place (2 cm) and the same wrong arm weight (up to 15 %) as a robot.

A run is **good** when all of these hold:

- the ribbons are locked behind the neck;
- the middle of each sleeve is above the elbow during the whole 10 s after everybody has let go;
- the person is never pressed with more than 10 N: all presses on the whole body added up, 100 times a second, from the start until the limp arm lies on the lap again. From then on its own weight presses through the gown, as it did on the lap before; that is shown apart, and only what a robot itself presses with still counts;
- the limp shoulder is never pulled with more than 1.2 times the arm's weight, and that arm is never raised above 90 degrees.

The card also asks that each sleeve's middle reaches 60 % of the upper arm while the gown is held. That cannot be met with this cut: the sleeve is 22 cm long, so its middle hangs 11 cm below the armhole. It is reported, not counted.

## Ideal hands on the 24 practice people

| | 10 N | 15 N |
|---|---:|---:|
| **good, all limits in one run** | **7 of 24** | **10 of 24** |
| the same, but the armhole (not the sleeve's middle) above the elbow | 9 | 15 |

On and locked behind the neck: 16. Both sleeves' middles still above the elbow after 10 s: 11.

| group | people | locked | good at 10 N | good at 15 N |
|---|---:|---:|---:|---:|
| stiff shoulder | 5 | 4 | 3 | 4 |
| usual | 5 | 5 | 2 | 3 |
| elbow stays bent | 5 | 4 | 2 | 3 |
| spasms | 4 | 2 | 0 | 0 |
| thick arms | 5 | 1 | 0 | 0 |

The second row was added after some practice runs had been seen, so it does not decide. The first row reads "above the elbow" as cards #369 and #421 do. A whole gown is cut differently: in the film the seam of the armhole lies a third up the upper arm and the cuff on the forearm, so it covers the whole upper arm. Both readings stay below 12 at 10 N.

- **Worst press by cloth or a tool while the gown went on:** 19 N, a hoop on a thick upper arm that got stuck. **By the slim hand:** 27 N on the lap cushion, as the jaws opened. Nobody else was pressed with more than 15.4 N.
- **How long:** of the 16 whose gown was closed, 10 stayed within 10 N, 5 went up to 0.9 N over it for 0.01 to 0.2 s, and one reached 14.5 N and was over it for 3.3 s.
- **The limp shoulder:** 0.6 to 1.0 times the arm's weight in those 16 runs, never over 1.2.
- **After the hand had laid the arm down**, the arm's own weight pressed through the gown with 6 to 43 N, all contacts added up. That is the arm lying on the lap; no robot does it.
- **A run takes** about 95 s.

The rows are in [results/practice_final.csv](results/practice_final.csv), one per person. The hands' script is the same in all of them; what differs between the versions they were run with is how the arm's own weight on the lap is counted and how long the jaws take to open, and rows that this could change were run again. [results/more_push.csv](results/more_push.csv) and [results/earlier_practice](results/earlier_practice) hold the other batches.

## Why it fails

**The limit leaves almost no room for a sleeve.** The gown that only hangs on the person, closed and with nobody touching it, already presses with 5 to 9 N when all its contacts are added up: its own weight on two shoulders, two arms and the lap, and the ribbon round the neck. The push that brings a sleeve over the elbow and up comes on top of that. The hoops stop at 8.5 N and wait, so on many people the sleeves stop as soon as their middles are at the elbow. A stiff cotton sleeve also gives way in snaps: from a steady 9 N the press can jump to 14 N for a hundredth of a second.

**More push helps.** Eight people who had missed were run once more with hoops that push up to 13 N instead of 8.5 N (`g_soft=8|g_hard=13`). One of these runs did not finish: a tool stayed behind and the script waited for ever, which now has a time limit. Of the other seven, 6 got the gown on and closed (5 before), 5 kept both sleeves' middles above the elbow (1 before), and 4 were good at 15 N (1 before), nobody at 10 N. One of the seven then had 844 N on the lap cushion from the slim hand, see the safety points.

**Two sleeves pull against each other.** Both hang on one gown. When one goes up, the back is pulled tight and the other comes down a little. The hoops therefore take turns and go back 2 cm after every step.

**Thick arms do not fit.** The largest of the three sizes jams on arms above 33 cm round (1000001 and 1000021 with 38 and 39 cm, 1000011 and 1000016 with 33 cm).

**The limp arm itself.** It could not be freed from behind the armrest once (1000013), an open jaw touched the lap cushion with 11.9 N once (1000009), and once the arm was raised to 91 degrees (1000020).

## Real robots

The card says to stop before any robot when ideal hands dress less than half of the practice people. So there is **no test on new people**, and 583000 to 583299 are still unused. Two things had been tried before that was clear:

- **Taking and lifting the limp arm** without a gown, with the place told 2 cm wrong: the iiwa lifted it for 22 of the 24 practice people, 21 of them within all limits. The misses: a hand that slipped out, an arm wedged behind the armrest, and an open jaw that pressed the lap cushion with 48 N. Ideal hands: 23 lifted.
- **One whole run with all three arms** (1000005, the film above): the gown was on and closed, at most 9.3 N, the shoulder pulled with 0.67 times the arm's weight. The sleeves' middles ended exactly at the elbow, so by the rule above it is a miss, as with ideal hands on the same person. The seam of the armhole lay a third up the upper arm and the cuff on the forearm.

So a third hand is needed all the time: one arm holds the limp arm from the first moment to the last, and two are needed for the two sleeves and the closing. Whether one arm could do both sleeves in turn was not tried.

## The two safety points of card 369

**A gentler hold on the hand: only half solved.** The jaws had pressed hardest at the very end, when they opened before they had room: about 330 to 1,030 N for a moment. Now the lap carries the arm first and the jaws open all the way before the hand is let go: 0.4 to 29 N, once 113 N. While the arm is lifted nothing is better: a middle value of 115 N with the iiwa (59 to 182 N, once 368 N) and 80 N with ideal hands (49 to 131 N). Squeezing with 0.6 instead of 1.5 Nm changes that only from 89 to 85 N, because it is the arm's own weight that wedges the hand between the bars. It takes another shape, for example a wide cuff round the forearm.

**A stop for a stuck arm: it stops, but too seldom seen to be proven.** After three ways round the armrest the hand stops pulling ("the arm did not come free"). That happened with one practice person of 24, with the iiwa and with ideal hands; the shoulder was not pulled and the armrest pressed the arm with 17 to 18 N. The 344 N of card #369 did not come back in these 24, but 24 people are too few to say it cannot.

**A new fault, not repaired:** after the jaws have opened, their bars can press on the lap cushion. An ideal hand has no limit on its strength, and it pressed with 27 N once and with 844 N once in the extra runs with more push. A hand that lets go must rise as soon as it feels the cushion. This has to be solved before a robot does it near a person.

## What was found and repaired on the way

Our own mistakes first:

- **The hand let the arm fall from 27 cm above the lap.** A rule of mine stopped the laying down when the gown pressed. The fall pulled the shoulder with 1.2 to 1.5 times the arm's weight. Now the arm is laid down all the way: 0.6 to 1.0.
- **A fault in card #369's script:** after a missed grip the next try began with the jaws still closed. Opened first, the iiwa lifts the arm for 22 of 24. Card #369's file is unchanged; the repair is in `tools/limp_gown/dress.py`.
- **The arm's own weight was counted as a press** while it came to rest on the gown on the lap. In a run looked at closely the hand's lift falls from 15 to 3 N while the presses grow from 5 to 35 N.

What made the gown go on at all:

- The hoops go in circles of 1.5 cm while they move up. Before, both sleeves stalled at the hand or the elbow.
- The clamps go round the shoulders on an arc. On a straight line they pushed the hoops back down the arms.
- The neck ribbons wind themselves in after the lock has caught, and each tool's lower hook lets the gown's lower part go halfway through. Before, the tools lifted the gown when they left (11 to 15 N), and the sleeves slid below the elbow.
- The left clamp no longer runs along the forearm when it leaves (17 N).

Tried and dropped: folding the back on the clamps, closing with a softer push (the lock stayed open for 4 of 9), more force at once with both hoops, a hoop that also feels the cloth it squeezes, softer jaws, a limit of 7.5 N on the way up.

## What this does not show

- **No rate for new people.** All numbers come from 24 practice people on whom the script was tuned, with about 185 single runs and 90 batch runs with the gown, and 120 runs of only taking and lifting the arm, before the final table. New people would do worse, not better.
- **Two things about the rule were settled after seeing practice runs:** from when on the limp arm's own weight is shown apart, and the second way to read "above the elbow". Both are given above.
- Assumed: magnets that hold 6 N, ribbons on small reels that wind in with 1 N and stop when the gown presses, hoops of 1 cm rods, a person who holds the good arm out. Nobody has built them.
- Not simulated: loading the gown onto the tools and the slim hand (it starts there), fingers, skin, pain, a camera. The robots' links do not touch the gown, only the tools do.
- Physics step 10 ms while the gown goes on. Card #423 found lower rates for a sleeve at a finer step, so this rate may be too high as well.
