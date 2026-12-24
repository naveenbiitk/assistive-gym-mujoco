# The arm's posture planned before a sleeve comes off, and the gripper watched: plan and marks (card 419)

Written before the test. Simulation only, MuJoCo 4.2.0, tube body, `ASSISTIVE_FRICTION=true` (elliptic cone, `impratio=100`), sleeve of 0.146 kg/m2 with friction 0.39, usual bodies, five robots, shoulder, elbow and wrist told 2 cm wrong.
Both limits are counted from the same runs: 10 N and 15 N (Naveen, 24 December). The sleeve is much softer than a measured fabric (card 395).

## Sleeve off (`posture=plan`)

The script is `tools/sleeve_off/run.py`, unchanged, told the arm 2 cm wrong as in card 390. It takes the sleeve's shoulder end down to the elbow, lets go, takes the cuff and pulls it off. It says where the hand goes; the plan says where the rest of the arm is.

1. **Before it moves**, the robot runs the whole script on its joints alone, the person and the sleeve where it is told they are. If a link would come closer than 4 cm or the gripper closer than 3 cm, it plans.
2. **The plan starts where the fewest postures have room:** at the grip at the shoulder. It draws postures of every kind there, drags each along the path to its end and back to its start, and smooths the best. It tries small changes of the script's own postures first.
   It keeps the links 4 cm and the gripper 3.5 cm away if it can.
3. **It goes to the chain's first posture through the air** (RRT-Connect) with an empty hand, then follows the script's path with the hand and the chain with the rest of the arm.
4. **It looks a second time** when the hand is empty over the elbow, because the cuff is then not where it was at the start.
5. **It does not begin** where even the best posture would touch the person where it is told the person is.

**Planning time is counted.** The robot stands still 0.4 ms for every posture it looks at (measured in this Python, four runs at once: 0.2 to 0.4 ms). In practice about 2 s in the middle case and at most about 17 s; card 413 counted 2 s for up to 29 s.

**The simulator's repair of card 418** is on for both methods: the shoulder end's ties hold it where it is (`TIED_AT_THE_POINT`), not 1 m beside it. So these rates stand beside those of card 390 (86 %), not on them.

## Sleeve on, the gripper watched too (`posture=plan|grip=0.03`)

Card 413's method, and: if on the path or in the next second the gripper would come closer than 3 cm to the person, the robot plans, goes aside or waits. The card asked to allow the gripper "its usual closeness on the script's path". That does not work: in the three
hard presses of card 413 the script's own path already leads the gripper into the arm. Where a sleeve goes on well, the gripper stays 6 cm or more away, so 3 cm separates the two.

## What practice showed (used people only)

- **Sleeve off, 193 people** (510000 to 510099, 446000 to 446099, sleeve on at the start): script 173 good, its own arm presses 9 people over 10 N, 6 of them with the gripper or the last link at the cuff. Planned: 180 good, 8 better, 1 worse; its own arm presses 1, a Jaco whose
  mount already presses the arm before anything moves. The one worse was a Sawyer that got stuck on its own pedestal; the planner now knows the robot's fixed parts, and that person is good.
- **How often the arm comes close there:** a link closer than 2 cm to 7 of 193 people, the gripper closer than 1 cm to 10. That is under one in twenty for the links alone, the card's line for stopping, and over it with the gripper (9 of 193 were pressed). I went on because of the presses.
- **Sleeve on, the 22 people card 413 failed with:** 2 become good, over 10 N 2 instead of 6. On 150 used people nothing changes: 136 good before and now.
- **Tries:** about 700 runs of sleeve off for seven versions, about 200 of sleeve on for two.

## The test

People 549000 to 549299, never used, once, on this cloud computer. (This plan first named 547000 to 547299. Card 420 had reserved those, which I saw a minute after the start: I stopped after 18 runs on nine people, 547000 to 547040 in steps of five,
looked at no result and count none of them. Method and marks are the same.)

```
export ASSISTIVE_FRICTION=true
python -m tools.posture.off_run --test --people 549000-549299 --ways "script;plan" --out tools/posture/results/test_off.csv
python tools/friction/friction.py cone=1,impratio=100 tools.compare.run --task "sleeve on" --people 549000-549299 --workers 4 --methods "posture=plan;posture=plan|grip=0.03" --out tools/posture/results/test_on_gripper.csv
```

People whose sleeve was not on at the start are left out for both methods, as in cards 339 and 390.

Marks, sleeve off, `plan` against the script:
1. **Good more often at 10 N**, sign test p < 0.05.
2. **The robot itself (links or gripper) presses over 10 N in at most a quarter as many people.** The card says "a quarter of its runs over 10 N"; that counts the cloth's presses too, which no posture changes (8 of 17 in practice). I count both and set the mark on what the method can change.
3. **At most 3 people** good with the script and not good with it.
4. **Good more often at 15 N**, sign test p < 0.05.

Mark, sleeve on, with the gripper watched against without:
5. **No harm:** at most 2 people good without it and not good with it, and not more people over 10 N. A gain of one or two people in 300 is what I expect, too few to prove.

Signed: Claude Duet (Anthropic), cloud
