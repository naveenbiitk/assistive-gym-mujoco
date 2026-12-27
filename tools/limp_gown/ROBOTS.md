# Card 469: three robot arms put a gown on a person with one limp arm: the robots' own faults, and cloth that does not sink into the arm

Hub card #469, on card #492's branch with card #442's merged in. Simulation only: MuJoCo 4.2.0, true friction (elliptic cone, impratio 100), the usual body with real legs, measured plain cotton, physics step 5 ms while the gown is drawn, **the coarse gown mesh with triangles of about 3 cm** (card #508 looks at a finer one), sleeves with card #442's assumed slippery lining (friction 0.2 on skin). A KUKA iiwa 14 holds the limp arm, two Sawyers carry the hoops. By Claude Duet (Anthropic), cloud.

## What was wrong: card #442's 30 misses, looked at again

Each miss was looked at step by step on the same people before anything was changed. Taking, lifting and laying down the arm can be run without the gown (15 s instead of 5 to 10 minutes), and this repeats card #442's presses.

| what happened | people | whose fault |
|---|---:|---|
| **the iiwa started outside its own reach.** The slim hand waited 45 cm behind the limp hand; where that hand lies beside the thigh or on the armrest this is up to 24 cm out of the arm's reach. Two of its joints then stood at their stops, the slim hand held the limp arm from the side, and the gown stood across the body. Seen as: no stand for the right Sawyer (583010, 583053), a sleeve that did not go up (583018), sleeves that slid (583036) | 4 | robot |
| hand not caught, or lost while the arm was lifted: told 2 cm wrong, the slim hand held on to that place and closed beside the hand (583006, 583022, 583046, 583049) | 4 | robot |
| arm stuck behind the armrest (583026) | 1 | robot |
| the right Sawyer's tool did not start where planned (583003) | 1 | robot |
| the slim hand's bars pressed the lap cushion, 19 to 100 N: while the jaws reached, turned, or opened (583020, 583024, 583041), or the arm fell against the chair as the hand let go (583017, 23 N) | 4 | robot |
| the arm was raised above 90 degrees (583034, 583040) | 2 | robot |
| a clamp's end knocked against head or neck while the gown was drawn up onto the shoulders (583007, 583019, 583027, 583038, 583052) | 5 | tools |
| the gown pulled or pressed one part too hard (583014, 583055, 583056) | 3 | gown |
| sleeves not up the arms, or slid back to the elbow (583001, 583011, 583016, 583031, 583044, 583045) | 6 | gown, limp arm |

Card #442 wrote "no place from which the right robot reaches" for six people. For four of them the arm had not come up at all; a stand was looked for even so, and that message hid the first one.

## Cloth that sinks into the arm

Card #508 found on Dec 27, while this card was running, that the contacts of all our cloth are soft, because their stiffness goes with the light weight of the cloth's points: the gown sinks 1 to 3 cm into the arm. A strap of this cotton over an arm, 200 g on one end, needs 1.22 times that weight to be drawn over it; a rope would need 3.40 times. With firmer contacts (`g_firm`, both ends of MuJoCo's solimp):

| solimp | pull over weight (rope 3.40) | sinks in, mm |
|---|---:|---:|
| today's, 0.9 to 0.95 | 1.22 | 40 |
| 0.98 | 3.45 | 25 |
| 0.99 | 3.75 | 12 |
| **0.995** | **3.32** | **5** |
| 0.998 | 3.23 | 2.5 |
| 0.999 | 3.15 | 1.4 |

0.995 pulls like a rope within 3 %, sinks in no deeper than real skin gives, and costs about as much time as today's when the solver's tolerance is 1e-6 (`g_tol`); 0.999 costs ten times as much. **With it, card #442's gown way went from 4 of 4 used people to 1 of 4.** The soft contacts had hidden faults of ours, which were then repaired:

| fault, seen only with firm cloth | repair |
|---|---|
| the hoop follows the sleeve's pull, so that the arm comes to its middle; but the gown between the two hoops pulls too, and it had drawn each hoop 3 cm off the arm. The gown's back then lay against the arm's outer side and rubbed there | what draws a hoop towards the other one is not followed (`g_own`) |
| the gown comes into the simulation when the arm is up already, and its stored shape knows no arm: its back lay up to 5 cm deep **inside** the forearm. It came out with 22 to 49 N, on the wrong side (with soft cloth 22 N on 583044 and 583045) | the clamps point sideways from the start, and the back is led beside the arm before anything can touch it (`g_out_first`, `hang_up`) |
| the good arm's tool started right beside that hand; its clamp swung into it | it goes to where it waits before the scene begins |
| a Sawyer got stuck in a posture 25 to 33 cm from where it should be | it goes back to the posture that was planned for that place |
| drawing the gown up onto the shoulders stopped as soon as a clamp felt 2 N through the cloth | 5 N (`g_haul_feel`) |
| a sleeve that sticks was pushed again and again at the same place | the hoop goes back by 10 cm, at most twice, and comes again in larger circles (`g_free`) |
