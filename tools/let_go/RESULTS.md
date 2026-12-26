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
