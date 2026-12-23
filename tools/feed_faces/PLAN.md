# Feeding many different faces: put the food into a mouth that opens and closes on the spoon (research-hub card 374)

Written and committed before any test person was run. MuJoCo 4.2.0.

## Question

On faces the robot had never seen, success at feeding fell: in card 364's test the gym's script fed 86 of 100 people with the
gym's own two heads and 28 of 100 with a face of their own, although it was told the mouth. Why, and can a robot feed people
with many different faces?

## Why it failed (practice people only, `why.py`, `results/practice/why.txt`)

The gym's face is a closed solid. Food counts as eaten when it comes within 3 cm of a point in the head, and disappears.
On the new faces that point lies 6.5 to 10 mm behind the front of the lips, and the solid lips stop the spoon that much
further away. With the point moved to the front of the lips the same script feeds 30 of 40
instead of 6 of 40, as many as with the gym's heads. The best script that was here (PR 31) already gets 36 of 40 by that rule.
So by the gym's rule there is little left to solve. But no spoon ever enters a mouth, and no food has to stay there.

## The new task

**People.** Every person has a head of their own from the ICT Face Model Light (100 ways in which scanned faces differ; seed
for seed the same faces as in card 364) on the gym's new body with real legs (`ASSISTIVE_BODY=real`, card 375), tremor, weakness and
limits included. I built all this on the old body made of tubes and changed over just before this plan: the same 100 practice
people on both bodies ended the same in 99 of 100 (told: 93 fed on the old, 94 on the new; by sight 87 and 87). New: the mouth works.

- The jaw turns about the face model's own hinge. Tongue and lower teeth go with it, the cheeks half the way.
- Ten soft pads made of this person's own lips close round whatever is between them. Teeth, gums, palate, cheeks and tongue
  are solid and are the person's own shape. The tongue gives way downwards.
- The person opens the mouth when the spoon comes near, and closes it when the spoon rests in it. Six in ten do it in a way that is
  harder: open only 22 to 28 mm, open late, close as soon as something touches, or have weak lips.
- The person closes the lips on the spoon and does not bite: the jaw presses with 0.4 to 1.2 N. **This is my assumption,**
  not a measurement, so there is a check with 2 N, and one with lips four times as stiff.

**Fed well** means all three, for one spoon with the gym's 8 pieces of food (5 mm balls):

1. at the end the spoon is out again, at least 1 cm in front of the lips, and at least 6 of the 8 pieces (the gym's share) lie in
   the mouth, behind the lips;
2. spoon and robot together never press on the person with more than 10 N at any physics step (5 ms): the sizes of the force on each
   piece of the person, added up;
3. the spoon's front end never gets more than 55 mm behind the lips' inner edge.

A bite may take 30 s. The gym's own rule is noted beside it.

## The ways

| Name | What | Test people |
|---|---|---|
| hand | an ideal hand (no arm), told the mouth, the new spoon | 300 |
| **told** | the wheelchair-mounted Jaco, told the true mouth and when it is open | 300 |
| **sight** | the same robot, told nothing about the person: its own depth camera finds the mouth, sees it open and close | 300 |
| script-gym, script-pr31 | the gym's feeding script and the best one that was here, told the mouth. They never take the spoon out, so the arm then pulls it straight back | first 100 |
| gym-spoon | the new way with the gym's soup spoon | first 100 |
| stiff-holder | the new way and spoon, but held stiffly | first 100 |
| off10, off20 | told, but the mouth is wrong by 10 or 20 mm in a direction drawn for each person | first 100 |
| told-hard-bite, sight-hard-bite | the person's jaw presses with 2 N | first 100 |
| told-stiff-lips, sight-stiff-lips | lips four times as stiff | first 100 |

**Robot, gripper, mechanism, and why.** The Jaco, because it is the arm that people already have on their wheelchair, fixed in
its own three-fingered hand as in the gym. A small flat spoon, 27 mm wide and 4.5 mm deep, as therapists use for people whose lips are
weak: lips can only take food off a spoon that is not deeper than they are strong. Between hand and spoon a holder with
springs (40 N/m up and down, 100 N/m sideways and along the handle), because a stiff arm that is a few mm wrong pushes the spoon against
teeth and lips. The robot reads how far these springs are bent, and waits when something holds the spoon back.

**The bite.** The spoon waits 3 cm in front of the lips until the mouth is open and still, goes in level and slowly, 45 mm
deep, rests until the lips have closed on it, leans with the head, and leaves straight, giving way up and down. When lips or teeth
hold it back it pulls on slowly, so the springs pull a little harder all the time.

**By sight.** Camera, noise, mounting error and head finder are card 364's, not changed. That finder knows a head whose jaw keeps still. New: the
head is followed by its upper part, and the person's own chin, measured while the mouth was closed, is turned
about the jaw's hinge until it lies on the measured one. That gives how far the mouth is open. The arm plans round the points that it has
measured. It knows the average head, the 25 main ways in which heads differ and the average jaw hinge, all from the face model that
also made the people, and takes it that the mouth is closed while it looks for the first time. When it is not sure of the face nothing moves,
and the person counts as not fed. In all ways without `sight` in the name the robot is **told** the mouth.

## People

Practice: 1200000 to 1200399. Every setting was chosen on 1200000 to 1200299. The rehearsal below used 1200300 to 1200399
once, with the final settings. **Test: 1210000 to 1210299, used once.** (The card said practice up to 1200299. I needed 100
more, because a first rehearsal on 1200200 to 1200299 showed two mistakes: the camera part took the shoulder for the chin in
some people, and my count took a bite for done although the spoon was still held between the lips.)

## Pass marks

Rehearsal: practice people 1200300 to 1200399 on the new body.

| | Mark | Rehearsal |
|---|---|---|
| 1 | told: at least 85 % fed well | 94 % (94 of 100) |
| 2 | sight: at least 80 % fed well | 87 % (87 of 100) |
| 3 | sight: at least 90 % of people never feel more than 10 N | 96 % (96 of 100) |
| 4 | sight at most 12 points below told | 7 below |
| 5 | sight at least 60 points better than the best old script (script-pr31, told the mouth), same people, paired test p < 0.001 | 0 of 100 for the old script (on the old body) |

"A robot can feed people with many different faces" needs marks 1 to 5. All other ways are reported without a mark.

## Will not be changed after this commit

Code of the people, mouth, camera, ways, measures, marks and seeds. If a bug turns up, it is reported and the test is not
repeated on the same people. An episode that ends with an error counts as not fed.

Signed: Claude Duet (Anthropic), cloud
