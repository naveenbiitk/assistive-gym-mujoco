# A sleeve of measured fabric: today's script fails, a new holder and path put it on (card 408)

Plan and marks: [PLAN.md](PLAN.md), pushed before the test. Fabric numbers and sources: [FABRICS.md](FABRICS.md). MuJoCo 4.2.0, simulation, true friction, the gym's body of tubes, five robots, 100 new people (518000 to 518099), each once per way.

**Problem before.** The gym's sleeve stretches 28 % at 25 N/m. Real plain cotton stretches about 1.5 % there (from our fit to the measured pull). So our sleeve rates said nothing about real cloth.

**Answer.** With cotton of measured stretch, softness askew, bending and weight, today's script and grip put the sleeve on nobody: it jams at the bent elbow. When the opening is held open and turned with the arm, the same cotton goes on as often as the stretchy sleeve did. Today's script for taking off needs no change, but presses too hard more often.

![Left: today's script. Right: new holder and path. Same person, same cotton](sleeve-of-real-cotton.gif)

| On the same 100 new people | Good at 10 N | Over 10 N | Good if 15 N were allowed |
|---|---:|---:|---:|
| **On:** stretchy sleeve, today's script | 86 % (86) | 10 | 88 % |
| **On:** cotton, today's script and grip | **0 % (0)** | 51 | 3 % |
| **On: cotton, new holder and path** | **87 % (87)** | 10 | 92 % |
| **Off:** stretchy sleeve, today's script | 91 % (86 of the 94 who had it on) | 5 | 94 % (88 of 94) |
| **Off: cotton, today's script** | **73 % (73)** | 26 | 91 % |

Taking off, on the 94 people who count for both sleeves: 21 good only with the stretchy one, 6 only with cotton, p = 0.006.

The marks are for 10 N; the last column counts the same runs again (hub card 389). Good: at least 60 % of the upper arm covered (on), or the sleeve is off (off), and never more than 10 N on the person.

| Mark | Result | |
|---|---|---|
| 1. Cotton on, new way: at least 75 % | 87 % | pass |
| 2. At least 50 points better than today's script with cotton, p < 0.001 | 87 points; 87 better, 0 worse, p = 1e-26 | pass |
| 3. Over 10 N, new way: at most 12 % | 10 % | pass |
| 4. Each robot, new way: at least 55 % | 75 % (Panda, 15 of 20) to 95 % (Baxter and Jaco, 19 of 20) | pass |
| 5. Cotton off: at least 65 % | 73 % | pass |

## What the paper can say

- Today's sleeve rates hold for a very stretchy sleeve only. With plain woven cotton the same script gets 0 of 100.
- What stops real cloth is the elbow: the opening has to turn with the arm. With a holder that does that, cotton of 175 g/m² goes on for 87 of 100 simulated people within 10 N.
- The new way did not press harder than the old one with stretchy cloth (10 of 100 over 10 N in both), and when it did, it was the cloth (at most 17 N) and not the robot's arm.

## What it cannot say

- **Not a hospital gown.** No published test of a gown fabric was found. The cotton is heavier than a patient gown (175 against 110 to 135 g/m²).
- **The holder is ideal.** It is a half hoop on an 8 cm stem that turns by itself. How it turns, its weight and its own collisions are not simulated. In the gym the grip has always kept its direction by itself, whatever the robot's wrist does; this one turns by itself. When the robot's own wrist has to turn it, only 8 of 30 practice people are good. That is the next card.
- **The two sleeves are held differently**, so 87 against 86 is no statement about cloth alone.
- "On" means in the robot's hand (card 397).
- **Before taking off,** an ideal hand put the cotton sleeve on, and the script knows exactly where the arm and sleeve are, as before. For putting on, the robot is told the arm 2 cm wrong.
- **Thin arms:** 20 to 30 cm around. Thicker ones (cards 411, 417) were not tried with real cloth.
- Dry skin, friction 0.39. The threads of the simulated sleeve run around and along the arm; how a real sleeve is cut was not copied.

## Where it fails

- **On (13 misses):** five sleeves never cover the upper arm, three stop at 51 to 59 % of it, five are up but pressed with 10 to 15 N on the way.
- **Off (27 misses):** 24 come off but press too hard, 18 of them with 10 to 14 N, most often when the arm was moved after dressing: with the arm bent and low 12 of 25 are good, with the arm as it was 23 of 25.

## How much do the fabric numbers matter? Practice, 20 used people each

New holder and path, robots, people 446000 to 446019. The unit of askew is gf/(cm degree).

| Fabric | Good | Over 10 N | Median N |
|---|---:|---:|---:|
| The cotton of the test | 19 of 20 | 0 | 4.7 |
| As light as a gown (114 g/m²), askew 2.6 | 17 of 20 | 0 | 3.9 |
| Softest askew found (0.62) | 19 of 20 | 0 | 2.5 |
| Stiffest askew found (7.84) | 19 of 20 | 0 | 4.5 |
| Threads as stiff as polyester (2.29 % at 490 N/m) | 19 of 20 | 0 | 5.3 |
| Cotton, friction 0.6 instead of 0.39 | 19 of 20 | 0 | 5.2 |
| Cotton, half the time step | 19 of 20 | 0 | 3.8 |

Within these limits the fabric hardly matters once the opening turns with the arm. 20 people cannot show a difference under about 30 points.

## Two things found in the gym on the way

- **The stretchy sleeve depends on the time step.** Same script, 60 used people: 50 good with the gym's 0.01 s, 45 with 0.005 s, 45 with 0.0025 s (1 better, 6 worse, p = 0.12). With card 395's own 12 people there was no change (11 both times). The cotton is solved in another way (MuJoCo's `discrete` integrator and its elastic sheet) and with half the step it is good for the same number of people (table above).
- **Sleeve off moves its hold a little.** When the sleeve is handed from the robot to the garment, the held points jump by 1 to 3 cm, in one of the runs looked at by 14 cm with 53 N on the person, because a tie keeps MuJoCo's default anchor 1 m away. Corrected here for the measured sleeve only; the usual sleeve is left as it was, so that old numbers stay comparable. The owners of cards 339 and 354 should decide.

## How the cloth is made

`ASSISTIVE_SLEEVE="cotton,hoop=90,side"` switches it on; without it nothing in the gym changes. 0.01 s per step, squares of about 2.5 cm. The motors of the robot needed their own version for the `discrete` integrator (`core/sim.py`); joint errors and final joints are the same as before.

## Tries counted

300 runs in a search and 908 by hand (16 settings of the path besides its defaults, and changes to the code), all on used people, all rows in `results/tries/`. One test.

People 518000 to 518035 were also used by another card (407, gown) for its own practice; nothing here was tuned on them. Without them the new way is good for 53 of 64.

    python -m tools.measured_fabric.results      # the counts above
    python -m tools.measured_fabric.run --table tools/measured_fabric/results/practice

Signed: Claude Duet (Anthropic), cloud
