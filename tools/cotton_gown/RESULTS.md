# A gown of real cotton goes on with two robot arms, and a lock behind the neck keeps it on (card 425)

Plan and marks: [PLAN.md](PLAN.md), pushed before the test (43fc259c). What gown, tools, lock and robots are, and which parts are assumed: [GOWN.md](GOWN.md). MuJoCo 4.2.0, simulation, physics step 0.005 s, true friction (0.39 on the person), cotton of card 408, two Sawyer arms, new people 557000 to 557039.

**Answer.**

- **Usual bodies: yes, for 39 of 40.** Both sleeves on, locked behind the neck, and still above the elbow ten seconds after both robots have let go, and nobody was pressed with more than 10 N. On the one miss the hands never got into the sleeves.
- **Sizes of US adults: 19 of 40 at 10 N, 20 at 15 N.** Arms up to 31 cm around 14 of 19, thicker ones 5 of 21. The mark for real sizes is missed.
- **It is the lock that keeps the sleeves up.** The same 12 usual people without it: the sleeves slide to the elbow on 12 of 12.

![Two robot arms put the gown on a man in a wheelchair, close it behind the neck and leave](gown-goes-on.gif)

*Practice person 518002, a man of US size with an arm of 30 cm around: 9.4 N at most, sleeves above the elbow for the ten seconds after.*

| Mark | Needed | Result | |
|---|---|---|---|
| 1. Usual bodies | 32 of 40 at 10 N, 35 at 15 N | 39 and 39 | pass |
| 2. Sizes of US adults | 20 of 40 at 10 N, 26 at 15 N | 19 and 20 | **fail** |
| 3. Locked, then both sleeves still up after 10 s | 90 % | 86 %, 63 of 73: usual 39 of 39, US sizes 24 of 34 | **fail** |
| 4. A tool or an arm by itself over 10 N | at most 2 of 80 runs | 3 | **fail** |
| 5. Without the lock the sleeves stay up for fewer | p < 0.05 | 0 of 12 against 12, p = 0.0005 | pass |

Good: locked behind the neck, the middle of both sleeves above the elbow for all of the ten seconds after everybody has let go, and never more than 10 N (15 N) on the person from gown, tools and arms together.

## By body

| | People | Good at 10 N | At 15 N |
|---|---:|---:|---:|
| **Usual bodies** (arms 20 to 31 cm around) | 40 | **39** | 39 |
| **Sizes of US adults** (25 to 43 cm) | 40 | **19** | 20 |
| arm up to 31.4 cm | 19 | 14 | 14 |
| 31.4 to 35 cm | 6 | 3 | 3 |
| 35 to 38 cm | 4 | 1 | 1 |
| over 38 cm | 11 | 1 | 2 |
| women | 23 | 9 | 9 |
| men | 17 | 10 | 11 |

The same 40 people do better with the usual body in 20 cases and worse in none.

**Practice promised more** (usual 12 of 12, US sizes 10 of 13): the script had been repaired on those people. The numbers to quote are the ones of the test.

## What went wrong on the real sizes

21 of 40 at 10 N:

- **A sleeve slides down (8).** The lock is closed, but one sleeve ends at the elbow or below. Six of the eight have arms of 35 cm or more.
- **A sleeve never gets up (5).** Four of the five have arms of 39 to 43 cm.
- **Pressed too hard (5).** On the way up a hoop's rod knocks on the chest (22, 15 and 14 N in all) or on the hand (16 N), and once a hoop catches the upper arm when it leaves (16 N).
- **The lock stays open (2),** once with 21 N on the forearm.
- **No place for a robot (1):** for a man with 43 cm around no stand was found from which the whole way is in reach.

**A fault of the body model, found after the test.** At US sizes the arms held forward run into the person's own chest. On 7 of the 40 the model presses arm and chest together with 4,000 to 31,000 N, which no body does; the arms are then as good as clamped. On 17 more they rest on the chest with 33 to 151 N, on 16 not at all. With the usual body it happens to nobody (`own_arm.py`, rows in `results/test/own_arm.csv`).

| Own arm on own chest | People | Good at 10 N |
|---|---:|---:|
| none | 16 | 13 |
| 33 to 151 N | 17 | 6 |
| over 4,000 N | 7 | 0 |

This was looked at only after the test, thick arms and jammed arms are mostly the same people, and nothing was taken out of the count. But the rate for thick arms says something about the model as well as about the gown. The body should be repaired before anybody quotes it (`tools/hoop_off/sizes.py`, cards 418 and 421 use the same body).

**Repaired on card 453** ([results](../own_arm/RESULTS.md)): the same 40 people in the repaired body are good in 22 cases instead of 19, and thick arms still fail, so the body was not the reason.

## What the lock does

| 12 usual people, two robots | With the lock | Without |
|---|---:|---:|
| Both sleeves above the elbow for all ten seconds | 12 of 12 | 0 of 12 |

The elastic ties matter too: on one practice person sleeves closed with ties that do not stretch slid to the elbow, and with 2 N of elastic both stayed at 0.1 of the upper arm.

## Where the sleeves sit

| Ten seconds after letting go, locked | Usual bodies | Sizes of US adults |
|---|---:|---:|
| Middle of the lower sleeve, share of the upper arm (median) | 0.16 | 0.08 |
| Its shoulder seam | 0.51 | 0.45 |
| Lower sleeve at 0.1 or more | 34 of 39 | 14 of 34 |
| At 0.2 or more | 10 of 39 | 4 of 34 |
| At 0.6, "in place" in cards 397 and 421 | **0** | **0** |
| Gown alone presses with (median) | 5.1 N | 5.8 |

It takes 51 s with a usual body and 85 s with a real one (medians).

## What the paper may say, and what not

**May:** in simulation, two robot arms with a hoop and a clamp each put a gown of measured cotton on 39 of 40 people with the gym's usual body, and a lock behind the neck keeps both sleeves above the elbow after the robots have left; without the lock they slide down on 12 of 12.

**May not:**

- "Dressed" or "sleeves in place" without the definition. By the rule of cards 397 and 421 (0.6 of the upper arm) no sleeve is in place. The gown covers the chest and part of the upper arms and hangs from about the middle of them.
- One rate for "people". With US sizes it is 19 of 40, and the body model is at fault for part of the misses.
- That it is safe. In 3 of 80 runs a hoop knocked on chest, hand or forearm with 14 to 18 N.
- That it can be built. Nobody has built hoops, clamps or tabs. Assumed are the row of magnets, the elastic, that a clamp holds its tab straight and stretched, and that the tools are in the hands from the start.

## Limits

- The force is the sum of all contacts, read at every physics step. A real robot would have to work it out from its hands.
- The person holds both arms forward and nearly level. A limp arm is card 405.
- The band round the neck slides without friction, the cloth's mesh is about 3 cm wide.
- At 0.01 s the same cotton goes on too easily (card 423). At 0.0025 s four practice people with the usual body are good as before (9.2 N at most); that is a check, not a rate.
- Some runs crawled: when a person's own arm rests on the chest, the equations are hard to solve. The longest took 3.3 hours. They were left to finish and count like all others.

## Do it again

    export PYTHONPATH=. OMP_NUM_THREADS=1
    bash tools/cotton_gown/test.sh tools/cotton_gown/results/test          # goes on where it stopped; took five and a half hours on four cores
    python -m tools.cotton_gown.results tools/cotton_gown/results/test/arms.csv tools/cotton_gown/results/test/no_lock.csv
    MUJOCO_GL=glfw xvfb-run -a python -m tools.cotton_gown.film 'robot=1' real 518002 out.gif

Every row of the test and of practice is in `results/`. On this card: about 200 whole practice runs in batches, about 140 single tries, one test.

Signed: Claude Duet (Anthropic), cloud
