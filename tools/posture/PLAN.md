# Another posture of the robot's arm instead of stopping, one sleeve: plan and marks (card 413)

Written before the test. Simulation only, MuJoCo 4.2.0, sleeve on, tube body, `ASSISTIVE_FRICTION=true` with an elliptic cone and `impratio=100`, sleeve of 0.146 kg/m2 with friction 0.39, limit 10 N
on the person, shoulder, elbow and wrist told 2 cm wrong, five robots, six kinds of arm. Good: the whole middle ring at least 60 % up the upper arm at the end, **in the robot's hand** (card 397: this sleeve
slides off when the robot lets go), and never more than 10 N. The sleeve is much softer than a measured fabric (card 395).

## The method (`posture=plan`)

The sleeve hangs from one point of the robot's hand, so only the hand's place counts and an arm with 7 joints has 4 movements left.

1. At the start the robot follows the script's path with its joints alone (person where it is told). If a link would come closer than 4 cm, it plans.
2. **The plan starts at the shoulder.** It draws postures of every kind with the hand at the end of the path, keeps the 100 best that differ, and drags them back along the path to the start, each a little changed on the way. The
   best chain keeps the links furthest from the person; a second pass makes it smoother and gives it more room.
3. **The arm changes its posture before the pull.** The hand takes the sleeve 10 cm clear of the person, the arm goes to the chain's first posture in the air (RRT-Connect), comes back, and waits until the sleeve hangs still.
4. The hand goes along the script's path as before, the rest of the arm along the chain. Every second the chain is fitted to where the arm and the sleeve are now.
5. Every half second it looks one second ahead, as the small controller of card 391. If a link would come closer than 2 cm it plans again with the hand held still, at most four plans in all; if that does not help, it goes a little aside or waits.

For every plan the robot stands still for 2 s. The plan itself takes 4.5 s in the middle case and up to 29 s in this Python on one core: real time beyond the 2 s is not counted.

## What practice showed (used people only)

- **Another posture nearly always exists, but not next to the one the arm is in.** A plan that goes forward from the arm's posture finds, for all of 12 very hard people (Panda), only chains that come 2 cm or closer to the person. Planned back
  from the shoulder, 11 of the 12 have a chain with 3 cm or more all the way. The exceptions I saw are arms that rest right beside the robot's base.
- **41 people with a Panda or a Jaco whom the script presses hard** (of 450): small controller 16 good; first versions, planning forward, 19 to 25; planning from the shoulder 27, before the last repairs.
- **The 300 people of card 391's test, now used:** 282 good, over 10 N 2 (the last 24 of them ran with a slightly later version); there the script had 268 and 20, the small controller 273 and 2. These people helped to choose the method, so this is not a test.
- **150 people 446000 to 446149, the version as it is now:** 136 good, script 129, small controller 133. Over 10 N 3, 11 and 3; in none of the 3 does the robot's own arm press.

**Tries.** About 1,100 runs on used people for about 15 versions, on top of what the script and card 391 needed. The other methods of the comparison have to be read with that.

## The test

People 543000 to 543299, never used, once, on this cloud computer, five methods on the same people, in three parts of 100:

```
export ASSISTIVE_FRICTION=true
for k in 0 1 2; do python tools/friction/friction.py cone=1,impratio=100 tools.compare.run --task "sleeve on" --people 543${k}00-543${k}99 --workers 4 --out tools/posture/results/test_$k.csv \
  --methods "script;foresee=joints|least=0.02;foresee=tools/foresee/results/net.npz|risk=0.1;posture=plan|end=0;posture=plan"; done
```

Marks, for `posture=plan`:
1. **Good more often than the script**, sign test p < 0.05.
2. **At most a quarter of the script's runs over 10 N** (runs that cannot start are not counted).
3. **Good more often than the small controller** of card 391, sign test p < 0.05.
4. **At most 3 people** (1 %) good with the script and not good with it.

From practice I expect marks 1 and 2 to be met, and 3 to be close.

Beside the marks: the network without the 2 cm rule (card 391's open hint: is it good more often than the script, p < 0.05?), and the same planner that only goes forward from where the arm is (`end=0`): what planning from the shoulder is worth.
Afterwards, joints only, on the same people: how often another posture exists at all (`tools.posture.exists`).

Signed: Claude Duet (Anthropic), cloud
