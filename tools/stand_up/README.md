# Standing up with help at the belt

A robot helps a person who is too weak to get up alone out of a chair, by the side handles of a waist belt. MuJoCo 4.2.0 only.
Plan and pass marks: [PLAN.md](PLAN.md). Results: [RESULTS.md](RESULTS.md). Card: research-hub #367.

    pip install mujoco==4.2.0 quadprog scipy numpy pillow imageio
    sh get_arm.sh ~/menagerie                     # the arm's model, not kept here
    export STAND_UP_ARM=~/menagerie/mujoco_menagerie/kuka_iiwa_14
    export PYTHONPATH=../..                       # the gym's person (assistive_mujoco)
    python run.py --people 900000-900019 --ways "robot|ours;robot|lead|time=5" --out rows.csv
    python film.py out.gif "900020|hands|none|Too weak to get up alone" "900020|robot|ours|The robot helps"
    python marks.py                               # holds results/ against the pass marks

| file | what is in it |
|---|---|
| `body.py` | the person: the gym's body, set free, with muscles of limited strength and a will of their own (lean forward, rise, keep the balance, sit down when told) |
| `strength.py` | how strong hips, knees and ankles are for people over 65, by angle and speed: measured values of Anderson et al. 2007, table 3 in [PMC6820133](https://pmc.ncbi.nlm.nih.gov/articles/PMC6820133/) |
| `people.py` | who sits there: a new person for every number |
| `scene.py` | chair, floor, and the cloth belt with four sewn-on handles of dot-tasks PR 94, closed and pulled snug |
| `help.py` | how the hands help: `ours`, `lead`, `up`, `none` |
| `robot.py` | two KUKA LBR iiwa 14 on a frame with wheels, a snap hook each; plans its arms' posture for every person beforehand |
| `run.py` | many people, one row each; `marks.py` reads them, `film.py` films them |

## Why this robot

- **Two arms, one on each side.** One arm at the front handle or behind the back would have to reach round the person, and could not lift the weaker side more.
- **KUKA iiwa 14.** Feels its pull through a torque sensor in every joint, and is one of the strongest arms made to work next to people. A Franka Panda (PR 94) carries 3 kg, too little here.
- **A snap hook on a swivel instead of fingers.** It closes by itself on the handle, cannot slip off, pinches nobody and only ever pulls.
- **A frame like a patient lift's,** low in front and open towards the chair, so that it stands round the chair and leaves the way out free. Its brakes are on.

## How the robot helps

1. It hooks on and pulls lightly forward (at most 8 % of the weight), so that the hips come towards the feet.
2. The lift grows as long as the person does not come up at 12 cm/s, and shrinks quickly when they do. So a strong person gets little, a weak one more, and nobody has to say which they are.
3. The hands stay on the way the belt takes when people get up by themselves, and hold back firmly when the person falls forward.
4. The side that hangs lower gets more.
5. When a knee gives way, the hands hold on, for that moment with up to 80 % of the weight.
6. When it does not work out (no progress for 3 s, the person hangs in the belt for 1.5 s, or slips off the front of the seat), the robot asks them to sit, moves them back over the seat and lets them down at 12 cm/s.
