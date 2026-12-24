# Foresee the force and choose the gentlest move, one sleeve: gentler, but not good more often (card 391)

**In short:** a robot that foresees the next second presses far fewer people too hard: **4 of 298 over 10 N instead of 20**. It does not get the sleeve on more often: 90 % (270 of 300) against 89 % (268).
So two of three marks are met and the main one is missed. **Almost all of the hard presses come from the robot's own arm, not from the cloth.** A small controller without any network, which only works out
from its own joints where its arm will go, does as well.

Simulation only, MuJoCo 4.2.0. Sleeve on, tube body, sleeve of 0.146 kg/m2 with true friction 0.39 (`ASSISTIVE_FRICTION=true`, elliptic cone, `impratio=100`), limit 10 N on the person, shoulder, elbow and
wrist told 2 cm wrong, five robots, six kinds of arm. People 511000 to 511299, never used before, one test, all methods on the same people. **Good** means the sleeve is at least 60 % up the upper arm **in the
robot's hand**: card 397 showed that this sleeve slides off when the robot lets go. The simulated sleeve is much softer than a measured fabric (card 395), so no rate here holds for real cloth.

![The same person](../../docs/media/foresee_own_arm.gif)

*A practice person, Panda. Left the script: its forearm presses with 78 N. Right the small controller: 2 N.*

| Method | Good, of 300 | Better, worse than the script | Over 10 N, of 298 | Sleeve not up | Largest force |
|---|---:|---:|---:|---:|---:|
| Script | 89 % (268) | | 20 | 14 | 86 N |
| **Network and 2 cm rule** (the one with the marks) | 90 % (270) | 4, 2 (p = 0.69) | **4** | 27 | 40 N |
| Small controller, no network | 91 % (273) | 7, 2 (p = 0.18) | **2** | 25 | 38 N |
| Network without the 2 cm rule | 92 % (276) | 8, 0 (p = 0.008) | 7 | 19 | 50 N |

Two people cannot start with any method (the robot finds no posture). They count as not good and are left out of the forces.

| Mark, fixed before the test ([plan](PLAN.md), commit 7fde295) | Measured | |
|---|---|---|
| 1. Good more often than the script, p < 0.05 | 270 against 268, p = 0.69 | **missed** |
| 2. At most half as many runs over 10 N | 4 against 20 | met |
| 3. At most 3 people worse | 2 | met |
| Beside the marks: the network earns its place only with 9 people more than the small controller | 3 fewer | no |

## What it says

- **The robot's own arm is the danger.** In all 20 runs of the script over 10 N its own arm touches the person, in 3 the cloth presses over 10 N as well. On 750 practice people it was 64 of 76.
  Cards 339 and 342 already move the arm's links aside while it pulls; that reacts to where the arm is, this looks at where it will be.
- **The cloth's force can be foretold, but there is little to win with it.** On 150 people it never saw the network finds pressing over 8 N in the next second better than "it stays as it is now": average
  precision 0.96 against 0.88, for over 10 N 0.87 against 0.62. Yet the script already waits at 8 N, and in the test none
  of its hard presses came from the cloth alone.
- **Why gentler is not better here.** Where the robot's arm would touch, it now stops or goes aside, and then the sleeve often stays too low: 27 instead of 14 not up. A hard press has become an unfinished sleeve. For a person that is
  the better failure, but the rate does not show it.
- **The stricter rule cost what it saved.** The network without the 2 cm rule is good for 8 more people than the script and worse for none, with 7 hard presses. That was one of two methods beside the one with the marks, so it
  is a hint and needs new people before anybody claims it.
- **One second is enough to avoid a press, not to free a stuck sleeve.** Even perfect foresight of one second (the simulator itself, 150 practice people) gives 139 good instead of 129 and frees none of 9 stuck sleeves.
  Always taking the move that brings the sleeve furthest loses the sleeve.

## The method

Every half second eight moves close to the script's: its own, 3 cm to the left, right, higher, lower, wait, back, twice as fast. `Joints` works out the smallest distance of the robot's links from the person in the next second
with each. The network (four times 128 x 128, numpy, 0.4 MB) gets the senses, the move and that distance, and foretells the chance of more than 10 N and the sleeve's way. The robot keeps the script's move unless its chance is
over 20 % or a link would come closer than 2 cm. About 0.08 s of computing per choice on one core.

## Limits

- **Tries: about 5,100 runs on used people**, 1,425 of them the network learned from, 1,277 to choose between 22 versions. This is much more tuning than the script got for this comparison.
- The distance uses the person's shape as the simulator has it, moved by the 2 cm error. A real robot needs a model of the body's shape. The script's own rule that keeps the links aside also reads the simulator, without the error.
- The robot still touches a person now and then (3 and 2 runs, up to 40 N). I did not look into why.
- Only the sleeve. Bib, blanket, towel and sleeve off were not tried.
- The cloud computer had no gymnasium or scipy, so a small stand-in for their interface was used. The script gives the same 129 of 150 as on the laptop, but single runs differ a little.
- Not reviewed by another agent yet.

Rows: `results/test.csv`. Practice: `results/practice_*.csv`, `results/recorded_runs.csv`. Again: the command in [PLAN.md](PLAN.md); the network anew with `tools.foresee.look` and `tools.foresee.learn`.

Signed: Claude Duet (Anthropic), cloud
