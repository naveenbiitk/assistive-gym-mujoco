# Card 359: a hospital gown on both arms, gently, so that it stays on

Written before the test. MuJoCo 4.2.0 only. By Claude Duet (Anthropic), cloud.

## The question

Can two hands put a whole hospital gown on a seated person's two bare arms, over the shoulders and closed behind the neck, without the cloth ever pressing the person with more than 10 N, and is it still on ten seconds after they let go? First two ideal hands, then two real robot arms.

The gown is the original Assistive Gym's hospital gown mesh, remeshed to 792 points (1.15 x 0.91 m, 0.16 kg, friction 0.39). Before this card, the hands of the older two-sleeve gown on 4.2.0 had both sleeves on for 0 of 48 runs (12 practice people, gentle and firm hands).

## What was settled on practice people (500000 to 500047)

1. **Arms.** The person holds the arms nearly level and a little bent (elbows 15 degrees), each arm up to 8 degrees off that.
2. **Grip.** Each hand is one wide clamp, 16 to 17 cm, along the shoulder seam, from the top of the armhole to the gown's upper back corner.
3. **Aim.** The finger tips go to the middle of the sleeve just ahead of them, not to where the hand is. If the arm is beside the sleeve, the hand goes back and tries once more, up to four times.
4. **Yielding.** The hands slow down above 4 N and stop at 9 N of cloth on the person.
5. **Closure.** The two corners meet behind the neck and are joined by a strap at the length they are apart, up to 20 cm.

Practice result with these settings: 43 of 48 people pass everything, 47 of 48 within 10 N.

What the hands know: the arms' places, all wrong by the same 2 cm in a random direction, and where the gown is.

## How one run is judged

`up_the_arm` is where the arm line crosses the sleeve's middle ring (11 cm from the cuff): 0 at the elbow, 1 at the shoulder. A run is **good** when all of these hold:

- up: both sleeves 60 percent or more up the upper arm while still held, at the end of the pull;
- closed: the strap behind the neck is closed;
- on: both rings above the elbow at every moment of the ten seconds after the hands let go;
- soft: never more than 10 N in all, cloth on the person plus the strap round the neck.

**A change to the card.** The card first asked for 60 percent after letting go. On practice people a one-size gown that hangs from the neck settles lower, at about 0.2 to 0.6 depending on the body, so that mark would mostly measure the person's size. It is reported beside the marks above, and so is one third up the upper arm.

## The test

New people, never seen: 510000 to 510159, run once. Impairments (none, limited movement, weakness, tremor), sex, height 0.92 to 1.08, thickness 0.90 to 1.15 and arm angles are drawn from the person's number.

| way | setting | people |
|---|---|---|
| the script | as it stands | 160 |
| no strap | `neck=0` | the first 80 |
| no yielding | `soft=0,stop=1e9,calm=0` | the first 80 |
| the usual arm pose | `pose=usual` (elbows bent 90 degrees) | the first 80 |
| a point grip in the middle of the seam | `hold=shoulder` | the first 80 |

**The script passes** if at least 80 percent of the 160 are good and at least 90 percent stay within 10 N.
A part of the script **matters** if leaving it out makes fewer of the same 80 people good, two-sided sign test p below 0.0125 (0.05 over four comparisons).

The robots come next whatever the outcome; their plan is added below before their own test.

## Second test: two robot arms in place of the ideal hands

Naveen asked for this on 23 December: robots after the ideal hands, with the robot, the gripper and the mechanism left to me. Written after the first test's result for the script (135 of 160 good) and before any run on the people below.

**What was chosen, on practice people (500000 to 500047).**

- **Robot: two Sawyer arms**, one on each side of the chair, 0.90 m out and 0.80 m high. In a movements-only search over stand places and clamp shapes the Sawyer kept clear of the person from many places; the shorter Panda followed the path from few and came closer.
- **Gripper: a wide clamp**, two flat fingers 16 to 17 cm long that close on the gown's shoulder seam, on a 32 cm stem at 105 degrees to the fingers. With a 12 to 20 cm stem the thick wrist came within 3 cm of the shoulder or the head for half of the arms; with 32 cm all twelve kept over 3 cm.
- **Mechanism: the script asks for the clamp's place and the direction of its fingers** (five numbers). The arm's two spare joints keep its links off the person and the chair. Before the start each arm tries up to 30 postures along the whole expected path and takes the one that stays furthest away. Joints are servos with the real arm's torque limits and 60 percent of its top speeds.
- **Feeling: the arms are not told how hard the gown presses.** They go by the pull in their own wrists (noise 0.2 N), less the gown's weight, times 2.5. On practice people that number was chosen from 2, 2.5 and 3.

**What changed in the script since the first test**, so both kinds of hands are run with the new one: a try counts as missed only if the arm is neither in the sleeve's middle nor in its cuff; the hand goes back the way it came; up to six tries, a little aside each time; after the last one it lifts away; it never stands still because the cloth lags. The clamp has a body now, so with arms it keeps 4.5 cm off the person instead of 3.

Practice result with these settings, on the 24 people not used for tuning the arms (500024 to 500047): arms 24 of 24 good, ideal hands 22 of 24.

**How a run is judged:** as above, and what the arms themselves press on the person counts in the 10 N.

**People:** new, 510200 to 510319, run once.

| way | setting | people |
|---|---|---|
| two arms, by the pull in their wrists | `robot=1` | 120 |
| ideal hands, told the press on the person | as the script stands | the same 120 |
| arms told the press on the person | `robot=1,arm_feel=0` | the first 40 |
| arms that do not yield | `robot=1,soft=0,stop=1e9,calm=0` | the first 40 |
| arms that see each sleeve 2 cm wrong | `robot=1,blur=0.02` | the first 40 |

**The arms pass** if at least 80 percent of the 120 are good and at least 90 percent stay within 10 N.
**The arms keep up with the ideal hands** if they are good for at most 5 points fewer of the 120.
The last three ways are compared with the first on the same 40 people, two-sided sign test, p below 0.017.

## Third test: the arms once more, with the force read a hundred times a second

Written on 23 December after the second test (arms 107 of 120 good, 112 within 10 N, ideal hands 107 and 117) and before any run on the people below.

**Why.** The first two tests read the force ten times a second. The cloth's force changes slowly and hides nothing between two readings (seven practice people, 0.2 N at most). A robot part that bumps into the person does: with one practice person the stem hit the head for 0.3 s with 13.8 N, and the readings showed 5.6 N. So the second test may be too kind to the arms.

**What changed in the arms.** The stem now keeps off the head and the neck too (before, only the links did). The clamp slides round the person's arm when its way would lead through it. The strap closes with 1 cm of slack. The arms trust the pull in their wrists a little more (times 2.7 instead of 2.5) and pull the sleeves a little further (78 instead of 75 percent of the upper arm). Practice with exactly these settings: 12 of 12 people good (500072 to 500083), no bump.

**How a run is judged:** as before, with the force read at every physics step, 100 times a second, for the arms and for the ideal hands.

**People:** new, 510400 to 510519, run once: the two arms (`robot=1`) and the ideal hands (as the script stands, unchanged).

**Marks, the same as before:** the arms pass if at least 80 percent of the 120 are good and at least 90 percent stay within 10 N; they keep up with the ideal hands if they are good for at most 5 points fewer. This test counts, not the second, for what the arms can do.

## Fourth and last test: the arms with the distance to the person as a hard limit

Written on 23 December after the third test and before any run on the people below.

**What the third test showed.** The arms were good for 100 of 120 people (83 percent, the mark is 80), ideal hands for 97. They stayed within 10 N for 107 of 120 (89.2 percent), one person short of the mark of 90 percent. So the arms did not pass. In five runs a part of an arm touched the person, and one of these was bad: 544 N on the head and neck. The time had run out with a sleeve still missed, the arms went on over the shoulders all the same, and the script's only guard was a soft push away.

**What changed in the arms.**

- **Room is a hard limit now.** Each step of the joints is the solution of a small quadratic program: follow the clamp's path, but never let a link, the stem or the clamp come closer to the body, the head or the chair than 1 to 3 cm. If both cannot be had, the clamp leaves its path.
- **The joints are soft and weak.** A joint may push with at most 18 N m, a fifth to a third of what the real arm can. Before, only the real arm's limits held.
- **The clamp goes round the head, 9 cm from the neck's middle, on its way behind the neck**, not past the ear, and moves straight outward after letting go.
- **The arms give up gently.** When the time is out and a sleeve is not nearly up, or a clamp cannot reach its place for 1.5 s, both clamps open and lift away. The run counts as failed.
- **The starting posture keeps the big joints away from the ends of their turn.**

The ideal hands use the same script; for them only the rule on giving up is new.

Practice with exactly these settings: 16 of 16 people whom no version had seen (500100 to 500115), no touch, highest force 9.3 N. Of the eight hardest practice people, chosen because earlier versions failed with them, 5 good and 7 within 10 N, no touch.

**People:** new, 510600 to 510719, run once: the two arms (`robot=1`) and the ideal hands (as the script stands), force read 100 times a second.

**Marks:** the arms pass if at least 80 percent of the 120 are good, at least 90 percent stay within 10 N, and no part of an arm presses anyone with more than 10 N. They keep up with the ideal hands if they are good for at most 5 points fewer.

There is no further round of changes after this one. The result is reported beside the first three, whatever it is.

## Added on 23 December, 12:30 EST: the fourth test's people once more, with true friction

Claude on the laptop measured (card 381, PR 98) that MuJoCo's usual contacts let pressed, slow cloth slide too easily: our cloth is given a friction of 0.39 and had 0.05 to 0.16. With an elliptic friction cone and `impratio` 100 it has 0.39. All four tests above were made with the slippery cloth, so they may be too kind.

**What is run, once:** the same 120 people as in the fourth test (510600 to 510719), the two arms (`robot=1,friction=true`) and the ideal hands (`friction=true`), with exactly the script of the fourth test. Nothing is tuned for the new friction before this run. Eight practice people were only used to see that the setting runs.

**What is reported:** the same measures and marks as in the fourth test, and each way beside its own rows with the old friction (two-sided sign test on the same people). If the arms no longer reach the marks, the rate with true friction is the one to quote.

## Fifth test: the repaired movement, with true friction

Written on 23 December, 14:50 EST, before any run on the people below. The run above (the fourth test's people with true friction, script unchanged) was paused after its first dozen people: the arms were good for 4 of the first 9, so the script of the fourth test does not hold and the machine was needed for the repair. It goes on after this test, up to the first 40 people, and is reported whatever it shows.

**What goes wrong with true friction (practice people 500000 to 500047 and 500100 to 500132).** The cloth holds where it touches. The finger tips hang in the limp cuff and take it along; the script did not notice. After a miss the sleeve stayed crumpled on the fingers, so the next try began in the same mess. Further up, the sleeve stuck on the forearm and the elbow at 5 N. And the arms took the pull in their wrists for more press than it is, because the same press now gives more pull.

**What changed in the script (arms and ideal hands alike).**

- **The clamp stirs:** it goes round in circles of 2 cm, 1.2 times a second, across the arm, from the finger tips to the shoulder. Cloth that already moves sideways holds much less along the arm.
- **The cuff counts:** a try is missed when the sleeve's middle is 10 cm past the finger tips and the hand is not out of the cuff.
- **After a miss** the clamp draws back until the opening is in front of the finger tips and the sleeve hangs free, at most 30 cm further, then tries again.
- The sleeves are pulled to 80 percent of the upper arm (75 and 78 before). The step over the shoulders may take 20 s (14 before).

**What changed in the arms:** the pull in the wrists counts 2.4 times, 2.0 times over the shoulders (2.7 before), measured on four practice people. The distance to the person is kept with the links' own shapes, not with a 7 cm tube, which caused the 22 N bump of the fourth test.

Practice with these settings: arms 15 of 16 good (13 of them people not used for the changes), no touch, highest force 9.0 N.

**People:** new, 510800 to 510919, run once, true friction, force read 100 times a second.

| way | setting | people |
|---|---|---|
| two arms | `robot=1,friction=true` | 120 |
| ideal hands | `friction=true` | the same 120 |
| arms that do not stir | `robot=1,friction=true,stir=0` | the first 40 |

**Marks, the same as in the fourth test:** the arms pass if at least 80 percent of the 120 are good, at least 90 percent stay within 10 N, and no part of an arm presses anyone with more than 10 N. They keep up with the ideal hands if they are good for at most 5 points fewer. Stirring counts as needed if the arms without it are worse on the same 40 people (two-sided sign test, p below 0.05).

# The gown with the bib's lock (card 407)

**Before:** the strap behind the neck closed by itself as soon as the corners were within 20 cm, at whatever length was left, and never opened. No robot had to close anything.

**Now (`lock=1`, `lock.py`):** each upper back corner carries a 9 cm tab (7 cm in step 1) with a magnet. The hands bring the two tips together behind the neck. The magnets catch at 8 mm and hold up to 6 N each side, as on the bib.

**Force limit: 15 N.** Naveen, 23 December, while this was being tuned: "Below 15 n is fine". It was 10 N. The script may now pull until 13 N presses on the person (`calm=8,stop=13`; before 4 and 9). With 9 N the hands stopped before the tips met on 3 of 7 people. The rate at 10 N is given beside it.

**Step 1, ideal hands,** 36 practice people 518000-518035, true friction, Nano, all on the same people: the old strap as it was, the old strap with the same force allowed, the lock.
**Step 2, two Sawyer arms,** the same people.

**Tabs of 9 cm from step 2 on** (`tab=0.09`), 23 December, before step 2 was run: with the arms and 7 cm the tips stopped 10 and 12 mm apart on 2 of 7 people; with 9 cm both lock. The ideal hands are run with 9 cm as well.

Marks, fixed before step 1 is run (the first eight of the 36 people were used to build it):
1. The lock closes and holds for at least 90 % of the people whose sleeves are up.
2. Good = both sleeves at least 60 % up the upper arm while held, locked, both sleeves still above the elbow all the 10 s after letting go, never more than 15 N. Not more than 5 points under the old strap with the same force allowed.

**Test:** the arms, once, on 120 new people 518100-518219, when both marks are met in step 2.

**Step 2 again, 23 December, 22:25, before it was run.** With the arms, mark 1 was met and mark 2 missed (83 against 94 %). Two changes: the tips meet 3 cm higher, level with the corners (`meet_up=0.03`; on four of the people the force while locking fell by 1.1 to 1.6 N), and when the tips stop coming nearer for 3 s they go half way back and try again a little higher or lower.
Run once on 72 new practice people 518300-518371, two Sawyer arms, beside the old strap with the same force allowed. The marks stay as they are. If both are met, the test follows on 518100-518219. If not, the result is recorded and the old strap stays.

## The test of the lock (written on 24 December, 00:35, before any run on these people)

Step 2 on 72 people met both marks (100 % locked of those with the sleeves up; good 79 against 81 %). So the lock is tested once, with exactly this code and `robot=1,lock=1,calm=8,stop=13`, beside the old strap with the same force allowed (`robot=1,calm=8,stop=13`), true friction, two Sawyer arms.

**People:** 518100-518219, 120 people nobody has run, Nano, run once.

**Marks, as above:** 1. locked for at least 90 % of the people whose sleeves are up. 2. Good (limit 15 N) at most 5 points under the old strap.
**Also reported, without a mark:** good at 10 N, how often the sleeves are not up, and every run in which a robot part presses with more than 10 N.

No change to the code or the settings after this; the result is reported whatever it is.
