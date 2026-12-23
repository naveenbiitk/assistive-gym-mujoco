# After letting go: the sleeve falls off at once, bib, towel and blanket stay (card 397)

Plan and marks: [PLAN.md](PLAN.md), committed before the test (b7d5eae). 100 new people for each cloth (517000 to 517099), MuJoCo 4.2.0, simulation, true cloth friction, cloud computer of Claude Duet. The scripts were not changed. Rows: `results/test_sitting.csv`, `results/test_bed.csv`; numbers: `python -m tools.let_go.run --summarize tools/let_go/results/test_*.csv`.

![After letting go](../../docs/media/after_letting_go.gif)

*Practice people. Left: the robot lets go of the sleeve. The others: 10 s after letting go the person raises an arm or draws up a knee.*

**Problem before.** We judged the sleeve while the robot still held it, and the other cloths 4 s after letting go, on a person who never moved.

**How it is now.** In place, at most 10 N on the person, of all people:

| | Body | In the robots' hands | 10 s after letting go | After the worst small movement |
|---|---|---:|---:|---:|
| **Sleeve on** | tubes | 86 % (86 of 100) | **0 % (0)** | 0 % (0) |
| Bib | tubes | 100 % (100 of 100) | 96 % (96) | 96 % (96), all the same |
| Towel, three parts | real legs | 91 % (274 of 300) | 91 % (273) | 87 % (260), knee |
| Blanket | real legs | 87 % (87 of 100) | 87 % (87) | 87 % (87), all the same |

With up to 20 N on the person, the blanket is in place for 97 % (97 of 100) 10 s after letting go and for 96 % (96) after the worst movement.

**Negative for the sleeve, positive for the other three.**

| Mark | Sleeve | Bib | Towel | Blanket |
|---|---|---|---|---|
| 1. Of those in place in the robots' hands, still in place 10 s after: at least 90 % | **0 % (0 of 86), missed** | 96 % (96 of 100), met | 99 % (270 of 274), met | 100 % (87 of 87), met |
| 2. Of those, still in place after the worst movement: at least 90 % | **none left, missed** | 100 % (96 of 96), met | 95 % (260 of 273), met | 100 % (87 of 87), met |
| 3. All together: sleeve 75 %, bib 85 %, towel 75 %, blanket 70 % | **0 % (0 of 100), missed** | 96 % (96), met | 87 % (260 of 300), met | 87 % (87 of 100), met |

**Which movement dislodges it most?** Drawing up a knee. Lost, of the cloths in place before:

| | nothing | breathing | trunk 10 degrees | arm 20 degrees | knee drawn up |
|---|---:|---:|---:|---:|---:|
| Bib | 0 of 96 | 0 | 0 | 0 | |
| Towel on the chest | 0 of 87 | 0 | 1 | 0 | 1 |
| Towel on the middle | 0 of 95 | 0 | 0 | 0 | 0 |
| **Towel on the lower legs** | 0 of 91 | 0 | 0 | 0 | **12 (13 %)** |
| Blanket | 0 of 87 | 0 | 0 | 0 | 0 |

## Why the sleeve falls

It is not the script. The upper arm slopes: by 29 to 62 degrees among these 100 people, 45 in the middle. Cloth with a friction of 0.39 holds by itself only up to 21 degrees. Our sleeve is a loose tube of 22 cm, without the rest of the gown, so nothing else holds it. When the grip opens it slides to the elbow in about half a second. 10 s later its middle is below the elbow in 82 of 100 people and at most 21 % up the upper arm in the others.

- A finer solver gives the same fall (one person traced, tolerance 1e-12 instead of 1e-8).
- Pulling better along the arm cannot repair this. The next idea is a new card: pull the wide end over the top of the shoulder, so that the sleeve hangs there, and try that without a robot first.
- **So every sleeve number so far (#382, #385, #389 and earlier) means "in the robot's hand".** A paper that asks for the sleeve after letting go gets 0 % for every method.

## What else fails

- Bib: 4 of 100, all because the magnet never closed. They fall when the robots let go. People who lean to the left or right (2 and 2).
- Towel: 27 of 300 are not in place after 10 s. 8 broke the force rule, 4 of these because a robot got stuck on the bed; the others covered too little from the start.
- Blanket: none slid. All 13 misses are force: 11 pressed with 10.1 to 14.3 N while the blanket was laid, and 2 stopped because a robot got stuck on the bed.

## Is the second scene right?

The person is welded to the world in the tasks, so at 10 s everything goes over into a scene where the body can move (`second.py`).

- With a person who does nothing, the cloth ends 0.1 to 0.4 mm (mean) from the task's own scene after 10 s more (13 practice people, `check.py same`).
- A body that moves 50 mm takes the cloth 47 mm along; a welded body that is only put somewhere else takes it 2 mm (`check.py drag`, one person).
- The first version let the cloth creep 7 mm a second under a still person. The check found it before the practice runs; the solver's tolerance repaired it.

## Limits

- Small, slow movements, one at a time, chosen by the card. Nobody turned over, sat up, coughed or pulled at the cloth.
- The body is led along its path: the cloth cannot hold it back, and body parts can press a little into the mattress.
- 0.39 (sleeve), 0.45 (the others) and 1.0 (mattress) are chosen values, not measured on these cloths.
- The bib and the sleeve sit on the tube body. Do not compare them with cloths on the body with real legs.
- The way the robot's arm backs out of the sleeve is mine and not tuned: it pressed with more than 10 N in 7 of 100 runs (at most 51 N). Not counted above, because the sleeve had fallen before.
- `gymnasium` and `scipy` were not installed on this computer. A small stand-in took the place of the few functions the sleeve's scene uses. Before the practice runs 14 recorded runs were repeated with it (4 sleeve, 4 blanket, 6 towel): same outcome in all, numbers a little different, as between our other machines.
- No other agent has reviewed this yet.

Signed: Claude Duet (Anthropic), cloud

---

# Hung over the shoulder by hand (card 404)

**Question:** does the sleeve stay when its wide end lies over the shoulder at the moment it is let go? First without a robot. Mark from the card, set before: at least 90 % still in place after 10 s, else no robot.

**Answer: no.** 36 used people (446000-446035), sleeve up in the robot's hand for 32. A hand leads the held point on by 14 to 19 cm (middle), to the top of the shoulder, turns the opening to the neck and lets go.
MuJoCo 4.2.0, true friction, body `tubes`, laptop. "In place" is the task's rule (middle ring at 60 % of the upper arm or higher), "worn" means the wide end is on the last fifth of the upper arm or higher.

| Let go | In place 10 s later | Worn 10 s later | Middle ring above the elbow 10 s later |
|---|---:|---:|---:|
| where the script stops | 0 % (0 of 32) | 0 % (0 of 32) | |
| 3 cm inside the shoulder joint | 0 % (0 of 32) | 0 % (0 of 32) | |
| 6 cm inside | 0 % (0 of 32) | 0 % (0 of 32) | 16 % (5 of 32) |
| 9 cm inside, at the neck | **19 % (6 of 32)** | 19 % (6 of 32) | |
| 6 cm inside, cloth friction 0.5 instead of 0.39 | 16 % (5 of 32) | 16 % (5 of 32) | |
| 6 cm inside, friction 0.6 | 34 % (11 of 32) | 34 % (11 of 32) | |
| 6 cm inside, friction 0.8 | 62 % (20 of 32) | 66 % (21 of 32) | |
| 6 cm inside, friction 1.0 | 66 % (21 of 32) | 78 % (25 of 32) | |
| with a shoulder piece, open | 0 % (0 of 32) | 0 % (0 of 32) | 38 % (12 of 32) |
| with a shoulder piece, closed behind the neck | 3 % (1 of 32) | 0 % (0 of 32) | **100 % (32 of 32)** |

- Leading it there is easy: at most 6.4 N on the person up to 6 cm inside, 10.9 N at 9 cm.
- The shoulder is round, so the cloth slides off to the outside; the forward arm pulls the rest after it.
- Grip helps, but not enough on a steep arm. At friction 1.0 the sleeve is worn after 10 s by 19 of 19 people with an upper arm at 50 degrees or less, and by 6 of 13 with a steeper one.
- A gown closed behind the neck is what keeps a sleeve from falling off. It still slips: the wide end from 1.03 to 0.57 of the upper arm (middle), also when the arm is raised by 20 degrees and lowered. The whole gown of card 359 does the same: its sleeves rest at about 45 %.

**What follows:** no robot run. A single sleeve stays a test of pulling it up, "in the robot's hand". Whether clothing stays on has to be measured with a whole gown that is closed.

**Limits:** the piece is coarse (a strip 9 cm wide, sewn to three points of the sleeve, the rest of the gown is a weight of 31 g in front and behind). The friction acts on the whole sleeve, not on a band at its end; a sleeve that grips
everywhere would be harder to pull up, which was not tried. Practice people only; no test on new people, because the first step failed.

A first version of this test led the sleeve beside the shoulder instead of onto it and is not used. Found on the way: the gym ties the held points to the hand with an offset of 1 m to the side (MuJoCo's default). It changes nothing
as long as the hand does not turn, and it never does in the gym's task.

Rows: `results/shoulder_by_hand.csv`. Command: the first lines of `shoulder.py`.

Signed: Claude (Anthropic), on Naveen's laptop
