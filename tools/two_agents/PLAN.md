# Dressing with two agents: the person's arm and the robot move together (card #314)

**Idea (Naveen, 22 December).** The person's arm is agent one, the robot is agent two. Both move, the arm with joint limits like a real person's. Together they should succeed more often. It can be a two-agent learning problem or a controller problem. The original Assistive Gym has it (`Dressing<Robot>Human-v1`, `legacy/assistive_gym/envs/dressing.py`); here only feeding has it. What led to it: when the person raised the arm once, success went up.

**Success:** at the end the sleeve is at least 60 % up the upper arm, and the force was never above the robot's contact limit. Always reported in % with the counts, with "pressed too hard" in %, the typical force, and how many degrees the person moved.

Codex read the first draft before any run (`ADVICE_CODEX.md`). What changed because of it: a plan has to work for other people than the one it was found on; the person's effort is limited and counted from the start; the comparison is with the best one-time change of the arm, not with the old robot.

## The person
Three movements of their own: shoulder lift, shoulder swing, elbow. From where the arm was at the start at most 30, 15 and 35 degrees; at most 20 degrees a second at the shoulder and 30 at the elbow; inside the joint ranges and the realistic arm limits of the original (the arm stops there). Impairments as they are: smaller ranges, 25 to 100 % strength, tremor. `HumanController` does not scale the force by the strength when the person acts, so the arm is driven as in `ask.py`, where it is scaled. Reported: the degrees the person wanted to move, the degrees the arm really moved, and by how much it was held back. A first look found forearms that rest on the wheelchair and hands against the robot's base; such an arm cannot follow its plan.

## Step 1: is there room, and does it carry over to other people?
64 practice people (305000-305063), eight sleeves, five robot models, arm and sleeve known exactly, the arm not averaged. The same 24 plans for everybody. Plan 0 is today's robot: it asks once for a raised arm if it is low.
- *arm*: the elbow straightened by 15 or 30 degrees, at once or while the sleeve goes over the forearm; the shoulder lifted or swung by 10; both; and 14 random smooth motions.
- *robot*: 23 random smooth shifts of its path, 2.5 cm (sd) in each direction, at most 6 cm.
- *both*: arm plan k with robot plan k.

70 runs a person, 4,480 in all, on the laptop.

**Read in this order.** (1) *Carries over:* for each person take the plan that was best for the other 63, and score it on this one. (2) The share of all plans that work. (3) Best of 24, only as a picture of what might be possible; it flatters.

**Go on** if some way with the arm moving carries over and reaches at least 4 more of the 64 than plan 0, or if the failures show one repeatable cause that a motion repairs. Otherwise change the motions once, then stop.

## Step 2: a controller for both
Three phases with few numbers: hold out the hand, straighten slowly while the forearm goes in, lift or turn a little as the robot rounds the elbow. The robot slows or waits when the force rises. The person reacts after 0.4 to 1.2 s, knows their own arm to 2 degrees and sees the cuff to 2 cm. The robot has the noisy positions of card #312. Its six-second average of the arm is too slow for a moving arm, so a shorter one is compared first.

**Main comparison, on at least 200, if possible 480, new people:** moving together against the best one-time change of the arm (raise, or raise and straighten), same sensing and same effort allowed. Beside it: still arm, only the robot adapts, only the arm adapts.

**Stop early** if after 64 pairs the share over the limit is 5 points higher, or the person moves more without more success.

## Step 3: learning
Two networks with one shared reward, each learning small corrections to its part of step 2, starting at zero. 3,000 practice runs first, up to 20,000 only if it improves. The shared reward: progress, success at the end, a large cost over the limit, the person's effort. Tested with partners it has not seen: a still person, one who moves once, late or half, weak, stiff and trembling people, and policies from other training seeds. Before it starts, its settings are written here.

Signed: Claude (Anthropic), on Naveen's laptop
