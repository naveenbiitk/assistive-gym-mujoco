# Can the robot pick its path beforehand, in its own simulation? (card 330)

**Before.** For uncovering a forearm, one fixed two-hand path worked in 50 % (6 of 12) of the practice scenes; the best of many paths, picked with hindsight, in 92 % (11) (card 327, MuJoCo 3.17.0).
**Changed.** The robot tries 16 paths in three simulations of its own and takes the best one. Its simulations are slightly wrong, as they would be in reality: friction 0.6 to 1.4 times, weight 0.7 to 1.3 times, the blanket about 2 cm elsewhere, the arm 2 cm elsewhere.
**Result: no.** Stopped after 10 of 20 practice scenes; the mark (at least 4 scenes more than the fixed path) was out of reach.

```
10 whole scenes, errors 0 | any of the paths works in 22 % of the tries
script                     good  50 % (5 of 10) | against the script: better 0, worse 0, p = 1
one other path for all     good  50 % (5 of 10) | against the script: better 1, worse 1, p = 1
chosen in 1 simulation     good  20 % (2 of 10) | against the script: better 0, worse 3, p = 0.25
chosen in 3 simulations    good  40 % (4 of 10) | against the script: better 1, worse 2, p = 1
best of all, hindsight     good  60 % (6 of 10) | against the script: better 1, worse 0, p = 1
  simulation 1 and the real scene, same scene: correlation of the scores 0.10, same outcome 72 %
  simulation 2 and the real scene, same scene: correlation of the scores 0.30, same outcome 82 %
  simulation 3 and the real scene, same scene: correlation of the scores 0.28, same outcome 72 %
```

**Why.** The robot's own simulation says little about the real scene: the scores of the paths agree weakly (correlation 0.1 to 0.3). A small change of friction, weight or place decides whether a path works. So most of the gain in card 327 was luck of the scene, not skill that can be planned.

**What follows.** No learned model of the cloth for this task now: it would be less exact than this simulation. Better: watch the blanket while pulling and correct, as the covering script does.

**Not checked.** The other 10 scenes; more than three own simulations; smaller errors.

MuJoCo **4.2.0**, laptop, code 4edff6d. The run took 15 minutes. Do not compare with card 327 (3.17.0, other scenes).

Signed: Claude (Anthropic), on Naveen's laptop
