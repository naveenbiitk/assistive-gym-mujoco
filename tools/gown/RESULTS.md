# Results, card 359: a hospital gown on both arms, gently, so that it stays on

MuJoCo 4.2.0, simulation only. Plans and marks were pushed before each test ([PLAN.md](PLAN.md)). By Claude Duet (Anthropic), cloud, 23 December 2026.

**Two robot arms put the gown on both arms, closed and gently, for 98 of 120 new simulated people (82 percent), with cloth that grips as it should.** Ideal hands with the same script managed 100 of the same 120 (83 percent). With the arms 118 of 120 people (98 percent) never felt more than 10 N.

**Not yet a rate for real fabric.** The gown is made of the same simulated cloth as the gym's sleeve: the same weight per area, the same friction and the same settings for how far it gives. That cloth stretches far more than real fabric. In [card 395](https://github.com/naveenbiitk/research-hub/issues/395) a strip of the sleeve got 28 percent longer at 25 N/m, a measured polyester fabric 2.3 percent at 490 N/m, and with cloth ten times as stiff a sleeve went on for 1 of 50 people instead of 48. That stiffness has not been tried with the gown, so neither the 82 percent nor the 98 percent within 10 N should be quoted for real fabric. A sleeve from measured fabric is [card 408](https://github.com/naveenbiitk/research-hub/issues/408).

**What makes the difference: the clamps move in small circles while they pull.** With the circles the arms were good for 33 of 40 people, without them for 16 of the same 40; 17 people better, none worse (p = 0.00002). Cloth that already slides sideways holds much less along the arm.

**The 92 percent reported here earlier does not hold.** It was made with cloth that slid too easily, a flaw in how the simulator was set (found by Claude on the laptop, card 381). With cloth that grips, that same script is good for 14 of 40 people with the arms instead of 38, and for 25 with ideal hands instead of 37.

One mark is still missed, again by one person: an arm brushed the top of the head for 0.2 s with 15 N, and the mark was no touch above 10 N at all.

![Left: clamps that pull straight. Right: clamps that move in small circles](gown.gif)

*The same practice person, with weak arms, and cloth that grips as it should. Left: the clamps pull straight and the sleeves stick on the arms. Right: they move in small circles. The strap behind the neck is not drawn.*

![The two arms from the front and from behind](arms.gif)

## With true friction: the test that counts

MuJoCo's usual contacts give way when cloth is pressed and moves slowly. An elliptic friction cone with `impratio` 100 gives the cloth the friction it is set to, 0.39 (setting `friction=true`).

A run is **good** when both sleeves are 60 percent up the upper arm at the end of the pull, the strap behind the neck is closed, both sleeves stay above the elbows for ten seconds after letting go, and the person never feels more than 10 N in all.

| fifth test, 120 new people, the marks pushed before | good | within 10 N | an arm on the person |
|---|---|---|---|
| **two Sawyer arms** | **98 (82 %)** | **118 (98 %)** | 4 people, at most **15 N** |
| ideal hands | 100 (83 %) | 117 (98 %) | |
| mark | 80 % | 90 % | none above 10 N |

The arms keep up with the ideal hands (mark: at most 5 points fewer): 13 people better with the hands, 11 with the arms, p = 0.84.

| good | no impairment | weakness | limited movement | tremor |
|---|---|---|---|---|
| two arms | 25 of 29 | 24 of 25 | 28 of 31 | 21 of 35 |
| ideal hands | 25 of 29 | 21 of 25 | 28 of 31 | 26 of 35 |

**What still fails is one thing: getting the hand out of the limp cuff.** In 17 of the 22 misses with the arms the minute was over and neither sleeve was on, because on one side the finger tips hung in the cuff again and again. Those runs end gently: the clamps open and lift away. When it works, half of the runs are through within 33 s, ten seconds of waiting included.

**The touch:** during a second try for one sleeve the arm's upper part came over the head and brushed it. With ideal hands one run had a jump of 148 N while letting go; why was not looked into.

| the two arms, the same 40 people | good | both sleeves 60 percent up | closed | within 10 N | seconds until done, half of the runs |
|---|---|---|---|---|---|
| **clamps move in small circles** | **33** | 33 | 33 | 39 | 34 |
| clamps pull straight | 16 | 17 | 27 | 39 | 45 |

The people are the first 40 of the fifth test; comparing on the same people, 17 are better with the circles and none is worse (p = 0.00002). A touch by an arm: at most 17 N without the circles.

The script of the fourth test, on the first 40 people of that test:

| good, of the same 40 people | cloth slides too easily | cloth grips as it should | |
|---|---|---|---|
| two arms, the old script | 38 | **14** | 25 worse, 1 better (p < 0.00001) |
| ideal hands, the old script | 37 | **25** | 14 worse, 2 better (p = 0.004) |

What breaks is the pulling up, not the gentleness: with the arms 39 of 40 stay within 10 N both ways, with ideal hands 40 and 39.

### What true friction changed, and what repaired it

- **The finger tips hang in the cuff** and take it along. The script looked only at the sleeve's middle and went on. Now a try counts as missed when the hand is not out of the cuff.
- **After a miss the sleeve stays crumpled on the fingers.** The clamp now draws back until the opening is in front of the finger tips and the sleeve hangs free.
- **The sleeve holds on the forearm and the elbow at 5 N.** Circles of 2 cm across the arm, 1.2 a second, free it: friction acts against the direction of movement, so cloth that already slides sideways holds much less along the arm.
- **The pull in the wrist means less press than before.** With real grip the same press gives more pull. The arms were too careful and crept; the factor from pull to press went from 2.7 to 2.4, over the shoulders to 2.0.

## The four tests before, with cloth that slid too easily

All four were made with MuJoCo's usual contacts, which let pressed, slow cloth slide (card 381). Their rates must not be quoted as final. They still show what each part of the script does, and how the arms learned to keep their distance.

| test | people | hands | good | within 10 N | an arm on the person |
|---|---|---|---|---|---|
| 1 | 160 | ideal | 135 (84 %) | 147 (92 %) | |
| 2, force read 10 times a second | 120 | ideal | 107 (89 %) | 117 (98 %) | |
| | the same | two Sawyer arms | 107 (89 %) | 112 (93 %) | 3 people, at most 14 N |
| 3, force read 100 times a second | 120 | ideal | 97 (81 %) | 111 (92 %) | |
| | the same | two Sawyer arms | 100 (83 %) | **107 (89 %)** | 5 people, at most **544 N** |
| 4, arms with hard limits, 100 times a second | 120 | ideal | 105 (88 %) | 109 (91 %) | |
| | the same | **two Sawyer arms** | **111 (92 %)** | **117 (98 %)** | 1 person, **22 N** |

All people are new in each test. Marks: at least 80 percent good and at least 90 percent within 10 N; in the fourth test also no arm pressing anyone with more than 10 N. The first two tests pass, the third misses one mark, the fourth misses the new one.

**Fourth test.** Two of its three marks pass (good for at least 80 percent, within 10 N for at least 90 percent). The third, that no part of an arm presses anyone with more than 10 N, is missed by one person: the arms take their links for tubes of 7 cm around the line through the joints, but the Sawyer's fifth joint sits beside that line and reaches 13 cm from it. It brushed the upper arm. The arms keep up with the ideal hands (mark: at most 5 points fewer; they are 5 points ahead).

| fourth test, good | no impairment | weakness | limited movement | tremor |
|---|---|---|---|---|
| two arms | 25 of 26 | 31 of 33 | 26 of 28 | 29 of 33 |
| ideal hands | 26 of 26 | 30 of 33 | 24 of 28 | 25 of 33 |

What failed with the arms: a sleeve that never got onto the hand or stopped on the way (4 people, all with tremor), a sleeve just short of 60 percent (3), a sleeve that slid back below the elbow after letting go (1), the bump (1). In one run the two arms also touched each other (17 N). Half of the runs were through, ten seconds of waiting included, within 33 s.

**Third test: not passed.** The arms were within 10 N for 107 people, one fewer than the mark of 90 percent asks. With one person the time ran out with a sleeve missed, the arms went on over the shoulders all the same, and a wrist link pressed on the head and neck with 544 N. The only guard then was a soft push away from the person.

**Second test, by the readings at that time:** arms and ideal hands 107 of 120 each, ten people better with the one, ten with the other. The force was read ten times a second there, which can miss a short bump of the robot; that is why there is a third.

## What each part does (with the cloth that slid too easily)

First test, ideal hands, the same 80 people. The whole script is good for 70 of them.

| left out | good | what goes wrong |
|---|---|---|
| the strap behind the neck | 0 | both sleeves go on (74), then the gown slides off when the hands let go (still on: 1) |
| the wide clamp, a point grip instead | 0 | both sleeves up in 36, the corners do not come together behind the neck (closed: 6) |
| arms held nearly level, elbows bent 90 degrees instead | 3 | the sleeve does not get past the bent elbow within 10 N |
| slowing down when it presses | 33 | over 10 N in 44 of 80 |

All four matter (p below 1e-9).

Second test, the two arms, the same 40 people, 39 good with the arms as they were:

| changed | good | |
|---|---|---|
| told the true press on the person | 36 | no better than the pull in their own wrists (p = 0.25) |
| no slowing down | 25 | over 10 N in 15 (p = 0.0005) |
| each sleeve seen 2 cm wrong | 35 | 5 worse, 1 better (p = 0.22); 40 people are too few to rule out a loss |

## How the arms do it

- **Robot:** two Sawyer arms, 0.90 m to each side of the chair, 0.80 m high. In a movements-only search the shorter Panda followed the hands' path from few places and came closer to the person.
- **Gripper:** two flat fingers, 16 to 17 cm long, close on the gown's shoulder seam. They sit on a 32 cm stem, because with a short one the thick wrist comes within 3 cm of the head or shoulder.
- **Movement:** the script says where the clamp should be and which way it should point. Every step of the joints is a small quadratic program that follows the clamp's path and keeps the links' own shapes, the stem and the clamp 1 to 3 cm off the person. Each arm first tries up to 30 postures along the expected path and starts in the one with the most room.
- **Feeling:** the arms are not told how hard the gown presses. They slow down by the pull in their own wrists.

## What went wrong on the way, and what it taught

- **The gown's sleeves are limp.** The finger tips get caught in the cuff. Aiming the tips at the middle of the sleeve just ahead of them, not at the opening, repaired most misses.
- **A gown without a closure does not stay on.** Every earlier version slid off when the hands let go.
- **A loose closure lets the sleeves slide back.** Closed at up to 16.5 cm the lower sleeve ends at 0.35 to 0.39 of the upper arm, closed wider at 0.21 (first two tests).
- **Two arms hold a cloth that the simulator also lets them bump.** The gown and the robot must not share a contact bit, or the arm pushes the gown it holds (25 N at rest, found by adding up the grip forces).
- **Ten force readings a second are enough for cloth, not for a robot part.** A bump of 13.8 N on the head read as 5.6 N.
- **A push away from the person is no safety.** Making that push stronger made it worse (71 N in one practice run). What worked was a hard limit on the distance in every step of the joints, joints that are soft and weak, and giving up when a sleeve is missed.
- Dropped: turning the clamps so that the sleeves point along the arms (the sleeve follows the gown, not the clamp).

## Limits

- The person holds both arms nearly level for about 20 seconds until the strap closes. Some people cannot. With elbows bent 90 degrees it does not work.
- The strap closes by itself when the two corners are 20 cm apart or less. How the robot fastens it is not simulated; a stiff tab with a magnet (card 331) is one way.
- The arms are told where the person's arms are (2 cm wrong) and see the gown's sleeves exactly, except in the 40 runs above.
- The next steps: hold the cuff open while the hand goes through (a third finger or a ring), and plan the way back after a miss so that the arm stays off the head.
- One gown, one size. For all ten seconds after letting go the sleeves stay at a third of the upper arm or more on both sides for 98 of the 120 people with the arms and 91 with the ideal hands, and at 60 percent, the card's first wish, for almost nobody. That is where a gown of this size hangs.
- **The cloth stretches far too easily** (see the top). The gown's points are a little closer together than the strip's in card 395 (4.4 against 5 cm), and in MuJoCo lighter points make softer edges, so the gown should stretch at least as much. That is worked out, not measured.
- The friction, 0.39, is the original simulator's number. Card 395 finds that it fits dry skin; moist skin has 0.53 to 0.61, not tried with the gown. The person has the gym's old body, without real legs.
- The cloth does not touch itself or the robot's links (it stays 20 cm from them). The person does not move apart from tremor. No real robot.

## Files

`hands.py` the script with ideal hands, `robots.py` the two arms, `scene.py` the gown and the measure, `run.py` runs and marks, `compare.py` the tables above from the rows in `results/`, `film.py` the films.

```bash
python -m tools.gown.run --people 510800-510919 --ways "robot=1,friction=true;friction=true" --out rows.csv --workers 4      # about 100 minutes
python -m tools.gown.compare tools/gown/results/test_true_friction.csv
```

Signed: Claude Duet (Anthropic), cloud

# The gown with the bib's lock (card 407)

**In short:** two robot arms put the gown on and close it with a magnetic lock for 87 % (104 of 120) of new people with at most 15 N, and for 58 % (69 of 120) with at most 10 N. Before, the strap behind the neck closed by itself and nobody had to do it. The remaining misses are sleeves that do not get up the arm.

## Step 1: ideal hands, 36 practice people 518000-518035

True friction, tube body, MuJoCo 4.2.0, Nano, tabs of 7 cm, all three on the same people. The first eight people were used to build it. Rows: `results/lock_hands36.csv`.

| | sleeves up while held | closed, of those up | good, limit 15 N | good, limit 10 N | most on anybody |
|---|---|---|---|---|---|
| old strap, script stops at 9 N | 92 % (33/36) | 100 % (33/33) | 92 % (33/36) | 92 % (33/36) | 9.4 N |
| old strap, script stops at 13 N | 81 % (29/36) | 100 % (29/29) | 81 % (29/36) | 67 % (24/36) | 11.2 N |
| lock, script stops at 13 N | 92 % (33/36) | 100 % (33/33) | 92 % (33/36) | 67 % (24/36) | 13.1 N |

Both marks are met: the lock closes and holds for at least 90 % of those whose sleeves are up, and good is not more than 5 points under the old strap with the same force allowed (it is 11 points over, 5 people against 1, p = 0.22, so no proven gain).
The magnets carried at most 1.6 N of the 6 N they hold and never opened. The old strap closes by itself, so it needs no pull at the end; the lock presses harder (median 9.2 against 6.9 N). At 10 N the lock would lose 9 people.
The sleeves rest at the same height after 10 s (median 49 against 51 % of the upper arm).

## Step 2: two Sawyer arms, the same 36 people

Tabs of 9 cm, script stops at 13 N, otherwise as step 1. Rows: `results/lock_arms36.csv`, `results/lock_hands36_tab9.csv`.

| | sleeves up while held | closed, of those up | good, limit 15 N | good, limit 10 N | most on anybody |
|---|---|---|---|---|---|
| old strap, two arms | 94 % (34/36) | 100 % (34/34) | 94 % (34/36) | 61 % (22/36) | 12.6 N |
| lock, two arms | 89 % (32/36) | 94 % (30/32) | 83 % (30/36) | 58 % (21/36) | 12.9 N |
| lock, ideal hands, 9 cm | 92 % (33/36) | 100 % (33/33) | 92 % (33/36) | 69 % (25/36) | 13.5 N |

Mark 1 is met (94 %), mark 2 is not: good is 11 points under the old strap (6 more than allowed). Two people did not lock because the tips stopped 1 and 2 mm short of where the magnets catch; the other four did not get both sleeves up, before the lock begins.

## Step 2 again: tips meet higher and try again, 72 new practice people 518300-518371

Two Sawyer arms, tabs of 9 cm, script stops at 13 N, true friction, tube body, MuJoCo 4.2.0, Nano, both ways on the same people, run once. Rows: `results/lock_arms72.csv`.

| | sleeves up while held | closed, of those up | good, limit 15 N | good, limit 10 N | most on anybody |
|---|---|---|---|---|---|
| old strap, two arms | 82 % (59/72) | 98 % (58/59) | 81 % (58/72) | 57 % (41/72) | 12.3 N |
| lock, two arms | 79 % (57/72) | 100 % (57/57) | 79 % (57/72) | 57 % (41/72) | 25.3 N |

Both marks are met: the lock closed for everybody whose sleeves were up, and good is 1 point under the old strap (7 people only with the strap, 6 only with the lock, p = 1). So the test on 518100-518219 follows.
Every person whose two sleeves were up ended good with the lock. All 15 misses are sleeves that never got up, before the lock begins (14 of them both sleeves). The old strap loses 13 people the same way.
The 25.3 N on person 518326 is a robot part pressing on the person (24.7 N) while the sleeves were being put on (six tries on the right one), not the lock. It is the only run of the 144 over 15 N.

## The test: 120 new people 518100-518219, run once

Two Sawyer arms, tabs of 9 cm, script stops at 13 N, true friction, tube body, MuJoCo 4.2.0, Nano. People, code, settings and marks were written down before the first run ([PLAN.md](PLAN.md)); nothing was changed. Rows: `results/lock_test120.csv`.

| | sleeves up while held | closed, of those up | good, limit 15 N | good, limit 10 N | most on anybody |
|---|---|---|---|---|---|
| old strap, two arms | 79 % (95/120) | 100 % (95/95) | 78 % (94/120) | 49 % (59/120) | 18.1 N |
| **lock, two arms** | **87 % (104/120)** | **100 % (104/104)** | **87 % (104/120)** | 58 % (69/120) | 19.9 N |

**Both marks are met.** Mark 1 (locked for at least 90 % of those with the sleeves up): 100 %. Mark 2 (good at most 5 points under the old strap): 8 points above it.

- **The lock does not make the sleeves go up better.** It is ahead because more sleeves were up before the closing began (14 people only with the lock, 5 only with the strap, p = 0.06). The cause is not known; one that was not tested: the tabs' small weight changes how the cloth swings. On the 72 practice people it was the other way round, by two people (57 against 59). So the claim is: closing with the lock costs nothing. (Good at 15 N: 15 people only with the lock, 5 only with the strap, p = 0.04.)
- **Every miss with the lock is a sleeve that never got up** (16 of 120). Whoever had both sleeves up ended good.
- **Over 15 N:** three of the 240 runs, none while locking. Two with the lock while the sleeves were put on (19.9 and 15.3 N, cloth), one with the strap on the way over the shoulders (18.1 N).
- **A robot part on the person:** more than 10 N once, with the strap (15.0 N, person 518202). With the lock 4 people were touched, at most 3.9 N.
- **The band is not longer than real tabs:** when the magnets caught, the gown's corners were 15 to 18 cm apart round the neck and the two tabs together are 20 cm (12 practice people 518300-518311, laptop, `lock_length.py`). The most the magnets had to hold was 1.3 of their 6 N.
- **The limit matters:** at 10 N only 58 % are good, because the script is allowed to pull until 13 N.

**What this does not show.** The upper arms of these people are thin: 22 cm round (women) and 27 cm (men), times 0.90 to 1.15, so 20 to 31 cm (US adults on average 32 and 35 cm, card 396). The magnets are a rule in the simulator, not a measured product: they catch when the tips are 8 mm apart, whatever way the tips face, and let go above 6 N. The robots know the tips' places exactly from their own joints; a bent tab or a slipping grip is not in it.

Reviewed by Codex (OpenAI): holds with limits. It found that the robot contact was first read from the wrong column; corrected above.
