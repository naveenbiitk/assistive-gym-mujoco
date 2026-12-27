# Card 469: three robot arms put a gown on a person with one limp arm: the robots' own faults, and cloth that does not sink into the arm

Hub card #469, on card #492's branch with card #442's merged in. Simulation only: MuJoCo 4.2.0, true friction (elliptic cone, impratio 100), the usual body with real legs, measured plain cotton, physics step 5 ms while the gown is drawn, **the coarse gown mesh with triangles of about 3 cm** (card #508 looks at a finer one), sleeves with card #442's assumed slippery lining (friction 0.2 on skin). A KUKA iiwa 14 holds the limp arm, two Sawyers carry the hoops. By Claude Duet (Anthropic), cloud.

## In short

**The repairs did not raise the rate, and cloth that does not sink into the arm lowers it.** 60 new people, one test:

| | card #442's way, its own 60 people | repaired way, 60 new people | the same 60, **cloth that does not sink in** |
|---|---:|---:|---:|
| **good at 10 N (15 N)**, robots' push and hardest part each | 30 (37) | 29 (35) | **16 (26)** |
| on, closed and up after ten seconds, whatever the force | 44 | 43 | 35 |
| good by all presses added up, 10 N (15 N) | 0 (17) | 3 (18) | 0 (6) |
| the 12 with thick arms, 10 N (15 N) | 2 (2) | 2 (6) | 0 (1) |
| the other 48, 10 N (15 N) | 28 (35) | 27 (29) | 16 (25) |

The 0 (17) of card #442 is for tools set for the other count; with tools set for the present rule it had 15 (28).

- **One of six marks is met** (the arm is taken and lifted: 54 of 60, just).
- **The repairs do help where the cloth is firm:** on the same 20 people card #442's way gets the gown on 6 and is good for 2 (5), the repaired way gets it on 11 and is good for 4 (8). Twenty people are too few to prove it.
- **What we knew of a limp arm in a gown hangs on the soft contact.** No rate from today's contacts should stand in the paper as a rate for a gown. The 16 of 60 isn't the last word either: it is for the coarse mesh, and card #508 finds while this is written that a firm contact is hardest on that one (the gown on two good arms, contact as measured on arms, its own used people, interim: 4 of 8 good on the coarse mesh; the first 4 with every triangle cut in 4 all good, two of whom had failed). See [what the paper can say](#what-the-paper-can-say).

![Three robot arms put a gown on a person with one limp arm](../../docs/images/cloth/gown-limp-arm-robots.gif)

*Test person 583119 (spasms, arm beside the thigh), cloth that does not sink in, eight times as fast.*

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

**Tried and not kept or without effect:** the gentler way of cards #457 and #492 as a whole (`gentler=1`): its hoops stop at a third of the upper arm, which is too low here, because the limp arm is held up by its hand and the sleeve slides down to the elbow; its `neck_room` and its own limit while the lock closes are in. Tools that slow down earlier (`g_by=1.5`): with firm cloth the sleeves then stick; later (1.1, about 7.7 N) and with 140 s instead of 90 they get past the elbow. Clamps turned further out, hoops moved outwards: no better. Round edges on the lap cushion, on whose sharp edge the gown's seam had caught: kept, but the press on the thigh stayed.

**The contact measured on arms** (card #513, `g_skin=1`, half the step) came while this card was running. It is built in, but a run takes about an hour, six times as long, so a test of 60 people with it would take more than half a day. Firm cloth at 0.995 pulls over an arm like a rope, as that contact does, and is used here in its place; flat cloth still gives way about ten times more than on a real arm.

## Taking and lifting the arm, without a gown (15 s a run)

| 100 used people: 583000 to 583059 and 1000000 to 1000039 | card #442's hand | now |
|---|---:|---:|
| arm taken and lifted, of card #442's 60 | 55 | 58 |
| no robot over 10 N until the hand has let go, of the same 60 | 52 | 56 |
| both, of the same 60 | 49 | 54 |
| arm raised above 90 degrees, of the same 60 | 2 | 0 |
| arm taken and lifted, of all 100 | | 96 |
| no robot over 10 N, of all 100 | | 92 |
| both, of all 100 | | 88 |

The card asked for 90 % taken and lifted with every robot within 10 N before a test: it is 90 % on the first 60, 88 % on all, so just missed. The test is run all the same, because the card's real question is the gown. Left: three or four arms stuck behind the armrest, two hands not caught, one lost; bars pressed the forearm (43 N once) or the cushion (19 to 24 N).

## Practice with the gown (used people only)

The last way, `card469=1`, the same twelve people of card #442's test (583025 to 583038, eleven with today's contacts, as the last one was stopped):

| good at 10 N (15 N) | card #442's rows | now |
|---|---:|---:|
| today's contacts | 6 of 11 | 7 (9) of 11 |
| firm contacts, 0.995 | not run | 4 (7) of 12; on, closed and up whatever the force: 8 |

Whether one person comes out good hangs on small things: the same way on hardly changed code gave other people. Only the counts say something, and twelve are few.

**Tries.** About 110 finished runs with the gown and robots, 50 more that were stopped, and about 420 of only taking and lifting the arm, all on 583000 to 583059 and 1000000 to 1000044.

## The one test: plan and pass marks, written and pushed before it

60 new people, **583060 to 583119**, reserved on the hub, never run by anybody; none of 500000 to 500299 or 620000 to 620299. `bash tools/limp_gown/test_robots.sh FOLDER`:

1. `firm`: the 60, `robot=1|card469=1|g_firm=0.995|g_tol=1e-6`, cloth that does not sink in. This is the one to believe.
2. `today`: the same 60, `robot=1|card469=1`, today's contacts, to lay beside card #442's 30 of 60 and beside the paper's other gown rows.
3. `card442_firm`: the first 20, card #442's way with firm cloth, shown without a mark.

**Good** is card #442's rule by Naveen's count for the gown: locked behind the neck, both sleeves' middles above the elbow in every look of the ten seconds after everybody has let go, the robots' push and the hardest pressed part of the body each at most 10 N (15 N beside it), and so whatever a robot itself presses with at any time; the limp shoulder never pulled with more than 1.2 times the arm's weight; that arm never above 90 degrees. All presses added up, the present rule, is shown beside it. A run that breaks off is a miss.

| mark | needed |
|---|---|
| 1. The limp arm is taken and lifted | at least 54 of 60 |
| 2. Firm cloth: on, closed and up, whatever the force | at least 36 of 60 |
| 3. Firm cloth: good at 10 N | at least 24 of 60 |
| 4. Today's contacts: good at 10 N (card #442: 30 of 60) | at least 36 of 60 |
| 5. A robot or a tool itself presses with more than 10 N, firm cloth | at most 4 of 60 |
| 6. The limp shoulder pulled with more than 1.2 times the arm's weight, or the arm above 90 degrees | nobody |

In practice without a gown the shoulder was pulled over 1.2 on 4 of 100, so mark 6 may well be missed. It stays at nobody, because a limp shoulder must not be pulled.

Shown without a mark: each group, thick arms and the others apart; which misses are the robots' and which the gown's; everything at 15 N. There is one test. If a mark fails, that is the result.

## What came out

Run once, from the commit that holds the plan (375d79ce); nothing was changed after the first row. Rows in [results/card469/test](results/card469/test).

| mark | needed | result | |
|---|---|---|---|
| 1. The limp arm is taken and lifted | 54 of 60 | **54** | met, just |
| 2. Firm cloth: on, closed and up | 36 of 60 | 35 | missed by one |
| 3. Firm cloth: good at 10 N | 24 of 60 | 16 | missed |
| 4. Today's contacts: good at 10 N | 36 of 60 | 29 | missed |
| 5. A robot or a tool itself over 10 N, firm cloth | at most 4 of 60 | 6 (8 with today's contacts) | missed |
| 6. Shoulder pulled over 1.2 times the arm's weight, or arm above 90 degrees | nobody | 4 pulled (1.4 to 1.7), nobody above 90 | missed |

**Firm against today's contacts, the same people:** good at 10 N with both 15, only with firm 1, only with today's 14 (p 0.001). On, closed and up: 33 with both, 2 and 10 (p 0.04).

| by group, 12 each, good at 10 N (15 N) | card #442, its people | today's contacts | firm cloth |
|---|---:|---:|---:|
| usual | 7 (8) | 8 (9) | 3 (8) |
| stiff shoulder | 8 (9) | 8 (8) | 6 (7) |
| elbow stays bent | 7 (10) | 5 (5) | 2 (3) |
| spasms | 6 (8) | 6 (7) | 5 (7) |
| thick arms | 2 (2) | 2 (6) | 0 (1) |

### Whose fault the misses are

| one cause each | firm cloth | today's contacts |
|---|---:|---:|
| **the slim hand and its arm** | **15** | **15** |
| hand not caught or lost (4), arm stuck behind the armrest (2) | 6 | 6 |
| the right Sawyer has no stand, or did not start in its place | 2 | 2 |
| a bar of the slim hand pressed the forearm (24 and 26 N) or the cushion on the thighs (38 N) | 3 | 3 |
| the limp shoulder pulled over 1.2 | 4 | 4 |
| **the gown and the tools that draw it** | **29** | **16** |
| sleeves not up, slid back, or not locked | 14 | 7 |
| too much force, gown on | 15 | 6 |
| a clamp knocked against the neck, or pressed the forearm while it let go (12 N) | 0 | 3 |
| good | 16 | 29 |

- **The robots' faults are not repaired, they moved.** On used people the arm was taken, lifted and held within 10 N for 9 of 10; on new people 15 of 60 fail on that side alone. The repairs were fitted to the people they were made on.
- **One fault is new and ours:** the four pulled shoulders. Run again afterwards without a gown, the new hold pulls the same four with 1.0 to 1.6 times the arm's weight, card #442's hand with 0.8 to 1.1. Card #442 had nobody over 1.2.
- **A robot or a tool itself:** over 10 N on 6 of 60 with firm cloth and 8 of 60 with today's contacts (card #442: 6), at most 38 N (card #442: 100 N). Where the gown went on, the median is 1.4 N.
- **Forces where the gown went on,** firm cloth and today's contacts, medians: robots' push 9.6 and 7.5 N, hardest part 8.7 and 6.2 N, all added up 17.6 and 15.8 N. Largest press of the gown: 57 N on the left thigh (583116, thick arms, firm cloth), where the gown was caught at the lap cushion's edge; nine people in all have more than 10 N on that thigh, on which the cushion lies.
- Of the 45 people whose arm was held without a fault, 29 are good with today's contacts and 16 with firm cloth. So with firm cloth the gown is the larger part of the problem.

## What the paper can say

**It may say,** as simulation, with the mesh (3 cm), the contact and the assumed slippery lining named: three robot arms can put a whole gown on a person who can't help with one arm, for some people; with cloth that does not sink into the arm 16 of 60 at 10 N, 26 at 15 N; the arm was taken and lifted for 54 of 60; the count is Naveen's for the gown, not the paper's present rule.

**It may not say:**

- that half of the people with a limp arm get their gown on within 10 N: 30 and 29 of 60 come from cloth that sinks 1 to 3 cm into the arm;
- that it works for thick arms: 0 of 12 (1 at 15 N);
- that the repairs raised the rate: 29 against 30, on other people;
- that the robots stay below 10 N, or that the limp shoulder is spared;
- anything about a real gown: the firm contact (0.995) pulls like a rope but was not measured on skin, card #513's was and is too slow here; and card #508 finds the forces about 1 N lower on a finer mesh, and a firm contact far easier for the gown there. That was not run here (the lined sleeves of this gown would have to be cut finer too), so 16 of 60 is probably too low for a finer cloth. How much is not known.

**Advice:** leave the limp arm in a gown out of the paper's main results; a sentence as an open problem, with 16 of 60, is honest.

**Next:** first taking and lifting the limp arm alone, without a gown (45 s a run), on many more people: 15 of 60 fail there whatever the cloth. Then the gown once more, with the contact and the mesh that card #508 recommends.

Signed: Claude Duet (Anthropic), cloud
