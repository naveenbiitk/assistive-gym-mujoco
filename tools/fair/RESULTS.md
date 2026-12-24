# Is the comparison of the cloth methods fair? (card 414)

@@SHORT@@

Simulation only, MuJoCo 4.2.0, `ASSISTIVE_FRICTION=true`, 24 December 2026, one cloud computer. Used people only (446000 and up, and the practice people of card 390). Nobody from 500000 to 500299 was run. This is a check
and not a test: no marks, and every number here is a practice number.

The plan of the final test: [FINAL_TEST.md](FINAL_TEST.md).

## What every method gets

Read in the code of the one command (`card-422-second`, 2af138c, the only branch with all methods) and of cards 390 to 394, 400, 401, 403, 413 and 422. **★ = could move a rate by 3 points or more**, measured below.

**Sleeve on and sleeve off** (tubes for the arm; 10 N counts cloth and robot together)

| Method | Told of the person | Sees of the sleeve | Knows what only the simulator knows | Feels | Holds the sleeve (off) | Runs to tune it |
|---|---|---|---|---|---|---:|
| `fixed` | nothing, one path for all | nothing | nothing | nothing | within 5 cm ★ | about 200 a task |
| `follows` | arm, 2 cm wrong | its edge, once | nothing | nothing | within 5 cm ★ | 168 to 260 a task ★ |
| `gives way` | the same | the same | nothing | the pull at its hand | within 5 cm ★ | the same + 132 to 165 |
| `script` | the same, and it keeps its links aside ★ | opening, middle, all the time | how far the sleeve is up the **real** arm ★ | exact force of the cloth on the person ★ | always ★ | on: about 15,000 kept, off: 5,800 ★ |
| `foresee=least` (391, small controller) | as the script | as the script | the same ★ | the same | | about 5,100, 22 versions |
| `foresee=` with its network | as the script | as the script | the same ★ | **the robot arm's own force too** ★ | | the same 5,100 |
| `posture=plan` (413) | as the script, plans with the body's shape | as the script | the same ★ | the same | | about 1,100, 15 versions |
| taught network `net=` (389) | as the script | as the script | the same ★ | cloth | | copies the script's runs |
| PPO `rl=`, with planner `both=` (400, 422) | as the script | as the script | the same, as one of its inputs ★ | cloth; trained with the robot's force too | | one training of 2.2 million steps, repeats, 4 checks on 300 people |
| by camera (394) | from its own depth pictures, its links too | as the script, but how far up from the **seen** arm | nothing of the place | cloth | | about 210 with the camera, on top of the script's |
| SmolVLA (403) | pictures | pictures | nothing | nothing | | demonstrations of the script |

**Bib, blanket, towel** (real legs and seat; cloth at most 10 N, robot on the person at most 1 N)

| Method | Told of the person | Sees of the cloth | Force used | Runs to tune it |
|---|---|---|---|---:|
| `fixed` | nothing | nothing | nothing | about 200 a task |
| `follows` | the part to cover, 2 cm wrong | **never looks** ★ | nothing | 168 to 260 a task ★ |
| `gives way` | the same | the same | the pull at its hands | the same + 132 to 165 |
| `script` | the same | blanket, towel: its front edge, 1 cm wrong, and stops by it ★ | nothing | bib 1,600, blanket 2,700, towel 5,400 ★ |
| taught network `net=` (401) | the same | the same edge | nothing | 120 runs to copy a task, 6 rounds of correction |
| PPO (416) | the same | the same edge | nothing | being made |

`script, does not look` is a wrong name: that one sees the edge too, 2 cm wrong instead of 1 cm.

**Equal for all, checked:** the scene at the moment a method takes over (joints, speeds, cloth, masses, friction, grips: the same to nine digits for 4 or 5 methods on 3 to 6 people a task), the physics (elliptic cones,
impratio 100, the task's step, 1.0 between cloth and mattress), the 2 cm (the same direction for all methods), the shape of arm, hand and body (every method that uses it has it exactly), the rule of what is good, the order of robots, arms and postures.

## What each difference is worth

@@TABLE@@

## What is repaired, and where

On `card-414-fair-check`, nobody else's branch was touched.

- **The simple controllers crashed on every bib** in the two branches with all methods (`card-389-all-methods`, `card-422-second`): 0 % instead of 100 %. Two branches had changed the same function. Card 423 repaired it the
  same way for itself.
- **Sleeve off started a little differently for each method:** the error told in the last run was still there while the next person's sleeve went on. With Jaco and Panda up to 0.03 of an upper arm and 1.6 N; nobody of 9
  changed between good and not good. It favours nobody.
- **The one command goes on where it stopped.** Before, a break in the final test would have meant to run people twice. It also writes down commit, machine and settings, keeps all numbers of a run, and `--final` refuses old
  friction, the wrong body and code that is not committed.
- **A check for the last day:** `tools.fair.check` runs methods on used people and says whether they start alike and whether one of them reads the person's exact place. It found the ★ of "how far up".
@@REPAIRS@@

## What is still open, and who has it

@@OPEN@@

## What the paper has to say

@@PAPER@@

## Bodies: what this says about the open question

@@BODIES@@

## Limits

- **I am the same kind of model as the makers of all these methods.** The card asked for another company's model for that reason. A second reader (Dot or Codex) should look at the two tables before the test.
- @@N@@ people for each number: a difference of 3 points cannot be told from 0. The table says how much a difference could at most be worth, not that it is proven.
- The trained networks could not be run: their files are not on GitHub. What they know was read in the code, and for PPO checked with a policy that was not trained.
- One change at a time, on `script` and `follows`. Two changes together were tried only where the table says so.

Rows: `results/*.csv`. Again: `python -m tools.fair.measure --help`, `tools.fair.check`, `tools.fair.tune`; the changes are described in `changes.py`.

Signed: Claude Duet (Anthropic), cloud
