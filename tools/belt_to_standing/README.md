# One robot, from the belt on its stand to a standing person

Card: research-hub #376. A robot with two arms takes a belt with handles from a stand, puts it round a seated person, shuts and tightens it, checks that it holds, hooks on to its side handles and
helps the person stand up. MuJoCo 4.2.0, the gym's body with real legs, feet and buttocks (`ASSISTIVE_BODY=real`, card 375). What came out: [RESULTS.md](RESULTS.md). What was fixed before the
test: [PLAN.md](PLAN.md).

It joins two finished pieces of work: the wrap gripper and the belt of dot-tasks PR 94, and the standing up of card 367 (`../stand_up`, PR 91), whose person, chair and lift are used here.

| file | what is in it |
|---|---|
| `person.py` | the seated person: arms raised for the belt, crossed for standing up; where the waist is; what the robot gets wrong about them |
| `wrap.py` | the gripper's shape, five belt sizes, the search for its way round the person |
| `place.py` | the scene: person, chair, stand, belt, gripper; magnets, buckle, strap motor; what touches what |
| `routine.py` | the chain, link by link, with the checks between |
| `lift.py` | how hard the hooks pull: card 367's way, with three changes |
| `ur30.py`, `robot.py` | the two arms: reach, load, ways round the person, control by joint torques |
| `run.py` | many people, one row each; `marks.py` holds the rows against PLAN.md; `film.py` makes the GIF |

    export PYTHONPATH=<this repository>
    python run.py --people 1310000-1310119 --ways "robot|ours;robot|joined" --workers 4 --out rows.csv
    python film.py film.gif 1310000 "robot|ours"

The person's body is set to `real` by `person.py`, friction to a true one (`impratio` 100, card 381) by `place.py`. No robot meshes are needed: the arms are drawn with simple shapes, with lengths,
weights and greatest torques from the maker's public description.
