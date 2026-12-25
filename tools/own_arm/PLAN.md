# Arms and chest of thick people (card 453): the plan before the tests

Written and pushed before the tests. Simulation only, MuJoCo 4.2.0, true friction, `ASSISTIVE_BODY=real`, physics step 0.005 s for sleeves and gown. The repair: [docs/mujoco-human.md](../../docs/mujoco-human.md), "Own arms and own chest of thick people". It is fixed in commit a211385 and does not change any more.

## Test 1: the body alone, no robot

200 new people, 557080 to 557279, with the sizes of US adults, each before and after the repair: (a) the gown's posture, both arms held forward (`seated.py`); (b) the sleeve tasks' six postures, one arm out to the side (`sleeves.py`). Two seconds each.

1. Own arm on own chest or neck over 50 N at any time: at most 2 of 200, in (a) and in (b). (The card asks 99 %.)
2. The arm stays where the person holds it: without a tremor, the elbow moves by more than 2 cm in the two seconds for at most 2 of 200, in (a).
3. The arm is opened by at most 15 degrees for at least 190 of 200, in (a), or the posture is no longer the one that was drawn.

    ASSISTIVE_CHEST=trunk    python -m tools.own_arm.seated real 557080-557279 > tools/own_arm/results/test/seated_before.csv
    ASSISTIVE_CHEST=measured python -m tools.own_arm.seated real 557080-557279 > tools/own_arm/results/test/seated_repaired.csv
    # and tools.own_arm.sleeves 557080-557279 on branch card-453-on-434, in both ways

Signed: Claude Duet (Anthropic), cloud
