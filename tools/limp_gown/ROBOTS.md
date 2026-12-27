# Card 469: the three robot arms' own faults, and the gentler gown on a limp arm

Hub card #469, on card #492's branch with card #442's merged in. Simulation only: MuJoCo 4.2.0, true friction (elliptic cone, impratio 100), the usual body with real legs, measured plain cotton, physics step 5 ms while the gown is drawn, **the coarse gown mesh with triangles of about 3 cm** (card #508 looks at a finer one). A KUKA iiwa 14 holds the limp arm, two Sawyers carry the hoops. By Claude Duet (Anthropic), cloud.

## What was wrong: card #442's 30 misses, looked at again

Each miss was run again step by step on the same people before anything was changed. Taking, lifting and laying down the arm can be run without the gown (15 s instead of 5 to 8 minutes), and this repeats card #442's presses.

| what happened | people | whose fault |
|---|---:|---|
| **the iiwa started outside its own reach.** The slim hand waited 45 cm behind the limp hand; where that hand lies beside the thigh or on the armrest this is up to 24 cm out of the arm's reach. Two of its joints then stood at their stops, the slim hand held the limp arm from the side, and the gown stood across the body. Seen as: no stand for the right Sawyer (583010, 583053), a sleeve that did not go up (583018), sleeves that slid (583036) | 4 | robot |
| hand not caught, or lost while the arm was lifted: told 2 cm wrong, the slim hand held on to that place and closed beside the hand (583006, 583022, 583046, 583049) | 4 | robot |
| arm stuck behind the armrest (583026) | 1 | robot |
| the right Sawyer's tool did not start where planned (583003) | 1 | robot |
| the slim hand's bars pressed the lap cushion, 14 to 100 N: while the jaws reached, turned, or opened (583020, 583024, 583041), or the arm fell against the chair as the hand let go (583017, 23 N) | 4 | robot |
| the arm was raised above 90 degrees (583034, 583040) | 2 | robot |
| a clamp's end knocked against head or neck while the gown was drawn up onto the shoulders, 9 to 13 N (583007, 583019, 583027, 583038, 583052) | 5 | tools |
| the gown pressed one part or pulled too hard (583014, 583055, 583056) | 3 | gown |
| sleeves not up the arms, or slid back to the elbow (583001, 583011, 583016, 583031, 583044, 583045) | 6 | gown, limp arm |

Card #442 wrote "no place from which the right robot reaches" for six people. For four of them the arm had not come up at all; the stand was looked for even so, and that message hid the first one.
