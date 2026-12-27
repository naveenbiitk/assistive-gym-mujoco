# Card 442: a gown that needs less push, and what 10 N should mean for clothes

Hub card #442, on card #405's branch. MuJoCo 4.2.0, simulation only, true friction (elliptic cone, impratio 100), the usual body with real legs, measured plain cotton, physics step 5 ms while the gown is drawn (card #405: 10 ms). Ideal hands: grippers without an arm behind them, told the joints 2 cm wrong. By Claude Duet (Anthropic), cloud.

## In short

With a gown that presses less and gentler tools, ideal hands get the whole gown on, closed and still up 10 s later for **20 of 24 practice people** (card #405's way on the same people and at the same physics step: 9). How many of them are good at 10 N depends on what the 10 N count:

| good at 10 N (15 N), of 24 | card #405's way | new way, best for this count |
|---|---:|---:|
| all presses added up (the present rule) | 5 (9) | 7 (16) |
| what the robot adds | 8 (9) | 18 (19) |
| the robot's push **and** the hardest pressed part of the body (**chosen for the gown**) | 8 (9) | 16 (19) |

**With three robot arms, on 60 new people, tested once: 30 good at 10 N, 37 at 15 N** by the count that Naveen chose, 15 (28) by the present rule with tools set for it; two of four marks met ([what came out](#what-came-out)).

The card goes on to robot arms and a test only if at least 12 are good. By the present rule that is not reached at 10 N, though six more people miss it by less than 1 N; by the two others it is. 

**Naveen chose the last one on Dec 26, for the gown only:** the robot's push and the hardest pressed part of the body, each within the limit, at 10 N and 15 N, with the present rule beside it. He chose after these practice numbers were seen, and before any mark was set or any new person was run. The other cloth tasks keep the present rule, so a table that shows the gown beside them has to say that it is counted differently.

![Two hoops and a slim hand put a gown on a person with one limp arm](../../docs/images/cloth/gown-less-push.gif)

*Practice person 1000004 (spasms), ideal hands, eight times as fast.*

The table above is for practice people on whom the way was tuned, so it is no rate for the paper; the test's numbers are.

## The same runs, counted three ways

| good, of 24, at 10 N (15 N) | card #405's way | new way, tools go by the wrists' force | new way, tools go by all presses (`g_by=0\|g_haul_hard=8.8`) |
|---|---:|---:|---:|
| all presses added up (the present rule) | 5 (9) | **1 (9)** | **7 (16)** |
| what the robot adds | 8 (9) | **18 (19)** | 14 (17) |
| hardest pressed part of the body | 8 (9) | **16 (19)** | 14 (17) |
| the robot's push and the hardest part (**chosen**) | 8 (9) | **16 (19)** | 12 (16) |
| on, closed and up after 10 s, whatever the force | 9 | **20** | 19 |

The new way was run twice, because tools have to stop by something. The first of the two columns is the script as it stands: they stop by what a force sensor in their wrists feels, which a real robot can do. In the second they stop by the sum of all presses, which only a simulation knows; that is the fair one for the present rule.

Good means as in card #405 ([PLAN.md](PLAN.md)): locked behind the neck, both sleeves' middles above the elbow for 10 s after everybody has let go, the limp shoulder never pulled with more than 1.2 times the arm's weight, that arm never above 90 degrees, and the force. Card #405 found 7 (10) for its way at 10 ms steps; at 5 ms it is 5 (9).

By group, new way, robot's push and hardest part at 10 N: elbow stays bent 4 of 5, usual 4 of 5 (the fifth's limp arm was raised to 91 degrees), stiff shoulder 3 of 5, thick arms 3 of 5 (card #405's way: 0), spasms 2 of 4.

The four that miss altogether: one arm does not come free from behind the armrest (1000013, as before), and on three the sleeves do not get up the arms (two with thick arms, one with spasms). **Largest force** of the new way: 14.5 N of push, 14.2 N on one part, 22.3 N all added up, each on a person whose sleeves did not go up. The old way pressed the lap cushion with 646 N once.

The rows are in [results/card442](results/card442).

## What should 10 N mean for clothes that rest on the person?

Our rule adds up every press on the person, wherever it is and whatever its direction. For a robot arm that touches one spot this is the push of the robot. For a gown it is not: a gown that hangs on the shoulders, tied at the neck, with nobody touching it, counts 5 to 11 N on 20 practice people (median 7.8 N; 6.8 N where the tools stop by all presses and draw the gown up less far), though it weighs only 2.3 to 3.1 N and no part of the body feels more than 2.8 N. A ribbon that pulls with 1 N at each end counts twice, folds that lean against the chest and the arm count both, and cloth that lies round a shoulder presses from all sides. **The better the gown sits, the more it counts:** the old way's resting gown counts 6.1 N, the new way's, which sits higher, 7.8 N.

Three ways to count, on the same runs ([counts.py](counts.py)):

| count | what it is | can a robot feel it? |
|---|---|---|
| **all added up** (the rule until now) | sizes of all presses on the body, the neck ribbon at twice its pull | no, only a simulation knows it |
| **what the robot adds** | the pull and push of the three tools on the gown, less what only carries its weight, and whatever a tool touches directly | yes: a force sensor in each wrist, set to zero with the gown hanging from it |
| **hardest part of the body** | all presses on one part (upper arm, chest, neck, ...) added up | no, but it is what the limits for people are given for |

What others do and measure:

- **The published 10 N rule for robot dressing** is the second count. Erickson and others 2018 ([arXiv 1709.09735](https://arxiv.org/abs/1709.09735)) stop the robot when the force at its end effector passes 10 N, with the sensor set to zero for the garment's weight. Sun and others 2023 ([arXiv 2311.04390](https://arxiv.org/abs/2311.04390)) read the force on the person from the wrist sensor too and stop at 15 N.
- **Pain** begins per spot, not over the whole body: 33 to 66 N on neck, shoulder, chest and arm of adults (Han and others 2022, [10.3390/s22082996](https://doi.org/10.3390/s22082996)); ISO/TS 15066 gives 140 to 220 N per region for healthy workers. Both are for healthy adults and short presses. Frail skin has no number: Gefen and others ([10.1111/iwj.13667](https://doi.org/10.1111/iwj.13667)) find no pressure that is safe for everybody.
- **Clothes that rest:** straps with up to 3.2 kPa were accepted, more than 4 kPa may not be (Yick and others 2022, [10.3390/ijerph192315765](https://doi.org/10.3390/ijerph192315765)).

No source that we found adds up every contact on the body. So the rule until now is stricter than all of them.

**The count for this gown** (Naveen's choice, our proposal): at most 10 N of what the robot adds **and** at most 10 N on any one part of the body, the present count always beside it. The push alone misses a hand that is squeezed in a sleeve: 12 N on the good hand while the tools added 7 N (person 1000003). With both counts goes whatever a robot itself presses with at any time, also before the gown, while the limp arm is taken, and when the jaws let go. The shared rule of the other cards is unchanged. The paper has to say which count the gown uses, why, and show the present one beside it. It may not compare a rate by one count with a rate by another.

## What was changed

| change | why |
|---|---|
| the hook that carries the gathered lower part sits 8 cm below the hoop and on the shoulder's side (`hook_low`, `hook_y`) | the gathered cloth had looped up under the arm, and the hoop took it along when it left |
| the hoops let go of the armholes as soon as the neck begins to close, only the clamps go on (`unhoop`, as card #425) | the clamp over the shoulder lifts the hoop, and the armhole pressed the arm from below: the median while closing falls from 8 N to about 5 |
| then the hoop's lower four tenths wind back into the box on its stem, as the tape of a tape measure (`wind_in`) | moved to the shoulder, the lower end jammed the arm or dug into the trunk (28 to 39 N) |
| once the magnets have caught, the clamps draw the gown up onto the shoulders (`haul`) | before, the sleeves often ended at the elbow and slid down |
| the hoops leave upward and away from the chin, then aside (`exit`) | card #405's hoops turned out from under the arm and lifted the gown (11 to 17 N) |
| the sleeves have a slippery lining, friction 0.2 on skin in place of 0.39 (`lining`) | a value sold for people with frail skin (Parafricta, NICE MTG20) |
| a hand that is caught in the folds of its sleeve is let free again, at most three times (`again`) | it was pushed on until the run failed |
| the tools slow down and stop by what a force sensor in their wrists feels (`by`) | nothing on a robot can feel the sum of all presses |

**A fault of card #405, repaired:** after "everybody has let go" the lower end of a hoop still held the gown during the whole 10 s (seen on person 1000005). So "still on after 10 s" was too kind there. The column `snag` now shows what the gown still hangs on.

**The slim hand on the lap cushion** (27 N, once 844 N in card #405): while the gown is drawn, the hand is held as a ball in its socket, and the bars then went through the cushion without feeling it. Now they feel it (`soft_open`), and the hand rises as soon as they press with 1 N.

## What did not help

- **A wide cuff, a sleeve that is open along the top as an IV gown's, and the lining, all three together,** changed the push by about 1 N: the sleeve is not what presses most. IV gowns have a snap opening along the whole sleeve with 3 or 4 snaps.
- **A front that is narrower or wider, a lower neckline:** more press, or the cloth hangs in the other hand's way.
- **A cuff round the forearm for the slim hand** (8 and 12 cm long, taking and lifting only, 10 people): the hold stays about as hard (82 and 70 N against 76), 1 and 2 hands are lost, and the forearm or the cushion is pressed with over 10 N on 5 of 10. Bars that reach further round the hand hold with 58 N, but lose 1 hand of 10. The old hold stays.
- **Leaning the hoops over the shoulder while the neck closes:** the neck stays open.

## Three robot arms on the practice people

A KUKA iiwa 14 holds the limp arm, two Sawyers carry the hoops (`robot=1`). On the same 24 practice people, by the count that Naveen chose: **14 good at 10 N (14 at 15 N)**; by the robot's push alone 15 (15); by the present rule 2 (7), with tools that go by their wrists' force. Rows: [results/card442/robots_practice.csv](results/card442/robots_practice.csv).

The ten misses: the limp arm was not taken or lifted (2), no place from which the right robot reaches (2), the sleeves did not get up the arms (2) or slid back to the elbow (2), the slim hand's open jaws pressed the lap cushion with 48 N while they reached for the hand (1, not repaired: a softer reach did not help), and the gown pressed one thigh with 15 N (1).

What had to change for robot arms, each found on practice people:

- A Sawyer's stand had been placed 15 mm inside the iiwa's elbow, which pulled the limp shoulder with 4 times the arm's weight for a moment. Stands now keep clear of that arm and its track.
- The good hand lay 5 to 8 cm off the middle of its hoop, because the hoop followed the gown's pull and came in beside the middle on purpose (card #425), and it knocked against the steel (23 to 27 N). Now it goes through the middle, slower, and stops earlier (`follow_good`, `entry`, `gentle`).

**Taking and lifting the limp arm is the weak link on people it was not tuned on:** of 21 further practice people (1000024 to 1000044) the iiwa did not get the arm up for 6 (3 hands not caught, 3 arms behind the armrest), against 2 of the first 24. So the test should come out below the practice.

## The one test: plan and marks, set before it

60 new people, 583000 to 583059, never used before, each with the three robot arms and the way as it stands in this commit (`--ways 'robot=1'`). Run once. Count: the robot's push and the hardest pressed part of the body, each within 10 N; whatever a robot itself presses with at any time counts too.

| | mark |
|---|---|
| 1. good (on, closed, both sleeves up 10 s after letting go, force, shoulder, height of the arm) | at least 30 of 60 |
| 2. good, of those whose limp arm was taken and lifted | at least 60 % (somebody for whom a robot finds no place counts here as a miss) |
| 3. people whom a robot itself pressed with more than 10 N at any time | at most 3 of 60 |
| 4. limp shoulder pulled with more than 1.2 times the arm's weight | nobody |

Shown without a mark: the same at 15 N, each group, the largest press, the robot's push alone, and the present rule. For the present rule the same 60 people are run a second time with tools that go by it (`robot=1|g_by=0|g_haul_hard=8.8`), so that it gets its fairest number. A run that breaks off counts as a miss.

### What came out

Run once, on Dec 26, from the commit with the marks (6185727f), no person left out: **30 of 60 good at 10 N, 37 at 15 N.** Two of the four marks are met, the first one with nobody to spare. Rows: [results/card442/test.csv](results/card442/test.csv).

| | mark | result |
|---|---|---|
| 1. good at 10 N | at least 30 of 60 | **30 of 60, met** (95 % range 38 to 62 %) |
| 2. good, of those whose limp arm was lifted | at least 60 % | 30 of 59, 51 %, **missed** |
| 3. a robot itself pressed with more than 10 N | at most 3 | 6, **missed** |
| 4. limp shoulder pulled with more than 1.2 times the arm's weight | nobody | nobody (most 1.07), **met** |

The same 60 people, counted in each way:

| good at 10 N (15 N), of 60 | tools go by their wrists' force | tools go by all presses |
|---|---:|---:|
| the robot's push and the hardest part (**chosen for the gown**) | **30 (37)** | 25 (29) |
| the robot's push alone | 31 (38) | 26 (29) |
| all presses added up (the present rule) | 0 (17) | 15 (28) |
| on, closed and up 10 s later, whatever the force | 44 | 34 |

The second column is a second run of the same 60 people ([results/card442/test_present_rule.csv](results/card442/test_present_rule.csv)), only so that the present rule gets its fairest number. A gown that rests on the person, up and with nobody touching it, counts 5.9 to 13.8 N by the present rule in the first column, while no part of the body feels more than 3.8 N.

By group at 10 N (15 N), of 12 each: stiff shoulder 8 (9), elbow stays bent 7 (10), usual 7 (8), spasms 6 (8), **thick arms 2 (2)**.

Why the other 30 are not good:

| people | what happened |
|---:|---|
| 7 | no place from which the right robot reaches, so nothing was begun (6), or it did not start where planned (1) |
| 5 | the sleeves did not get up the arms |
| 3 | on and closed, but a sleeve slid back to the elbow; all thick arms |
| 1 | the limp hand was not caught |
| 12 | on, closed and up, but over 10 N: the gown's pull or one pressed part (8, 10.4 to 19 N), or the slim hand or the chair (4) |
| 2 | on, closed and within 10 N, but the limp arm was raised to 95 and 96 degrees |

**Largest forces:** the slim hand's bars pressed the lap cushion with 100 N once, while the limp arm was lifted, and with 19 and 24 N on two others, while its jaws opened or reached for the hand; the armrest pressed the upper arm with 23 N once as the hand let go; the hoops' tools touched two people with 12 and 14 N. The gown itself pressed one part with at most 19 N where it went on (a thigh) and 23 N on a forearm where the sleeves did not go up; the tools pushed with at most 13 N.

**So the gown is no longer what fails most.** In 14 of the 30 the robots did not reach, did not catch the hand, raised the arm too high, or pressed the cushion or the arm against the chair: that is the next work, not the cloth (hub card #469).

## What this does not show

- **Not for thick arms** (2 of 12), and not for real US body sizes: this is the usual body, whose arms are thinner than most adults'.
- One gown, one chair, one way for the arm to be limp; nobody moves except in the group with spasms.
- Not simulated: the cloth against itself and against the robots' links (only the tools touch it), loading the gown onto the tools, fingers, skin, pain, a camera.
- How much was tried before the test: 86 single runs with the gown while the way was found, about 15 more that were stopped, about 190 of only taking and lifting the arm, 45 with robots.
- The winding hoop and the slippery lining are assumed, not measured: how the steel slides on the cloth while it winds in is not simulated.
- The hands go by the wrists' force. The count "hardest part of the body" is known only in the simulation.

## Run it again

```
python -m tools.limp_gown.run --ways '' --people 1000000-1000023 --out new_gown.csv
python -m tools.limp_gown.run --ways 'g_by=0|g_haul_hard=8.8' --people 1000000-1000023 --out new_gown_present_rule.csv
python -m tools.limp_gown.run --ways 'card405=1' --people 1000000-1000023 --out old_way.csv        # card #405's own rows: also |dress_step=0.01
python -m tools.limp_gown.run --table new_gown.csv                                                  # by every count
```

With `TRACES=folder` before it, the force over time of each run is kept, so that another way to count needs no new run. A run takes 7 to 12 minutes on one core.
