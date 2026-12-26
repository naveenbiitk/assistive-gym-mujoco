# Two robots pull a blanket over a person in bed: results (card 321)

Simulation only. Plan and marks: `PLAN.md`, committed as 8260f27 before the test. Test rows: `results/test.csv`, made with that commit by
`python -m tools.blanket_cover.run --people 1000-1069 --ways "dot;ours" --out results/test.csv` on Naveen's laptop.

**Problem before.** Dot's first version (dot-tasks PR 85) moves both hands along the same path for everybody. With other people the blanket stops too low: the upper chest and the arms stay bare.

**What changed.** The robots watch the blanket's front edge and stop when it is 5 cm below the chin, over the whole width of the head. They then go back a little so that the blanket lies straight, and let go to the side. The height follows the body. The blanket is larger (1.1 x 1.8 m instead of 0.9 x 1.3 m) and held 10 cm inside its corners, so the front edge does not sag.

**How it works now: positive.** All four marks pass.

| 70 new people, 10 in each pose | First version | Ours |
|---|---:|---:|
| **Good** | **9 % (6)** | **89 % (62)** |
| Body covered after letting go, mean | 82 % | 97 % |
| At least 90 % of the body covered | 9 % (6) | 96 % (67) |
| Largest force of the blanket on the person, median | 13.5 N | 17.1 N |
| Time | 16 s | 26 s |

| Mark | Needed | Got | |
|---|---|---|---|
| 1. Good with ours | at least 53 of 70 | 62 | pass |
| 2. Better than the first version | p < 0.01 | 56 people better, 0 worse, p = 3e-17 | pass |
| 3. Good in every pose | at least 6 of 10 | 10, 10, 10, 10, 9, 7, 6 | pass |
| 4. No robot presses on a person; errors | none; at most 3 | none; 1 | pass |

By pose: on the back, arms apart, knees bent and one knee bent 10 of 10 each, left side 9, curled up 7, right side 6. Men 86 % (24 of 28), women 90 % (38 of 42).

**The 8 that failed**
- 4 people on their side: the blanket pressed with 20.3 to 22.1 N, just above the limit of 20 N. All four were at least 97 % covered.
- 3 people curled up: 82 and 86 % covered in two, 23.8 N in the third. In the first of them (person 1014) the blanket also caught: 54 N on the person, a robot pushed the bed with 56 N.
- 1 person on the right side (person 1005): the blanket got stuck. The run stopped because a robot pressed the bed with 68 N; the blanket was at 42 N. The stored row has no other forces, so this run was repeated: no robot touched the person.

So two of 70 runs (3 %) ended with a clearly too high force. A real robot needs a stop for that; here only the simulation stops, when the blanket or a robot on the bed passes 60 N.

**Is it only the larger blanket? No.** Asked after the test, on the same 70 people (`results/swapped_blankets.csv`), so this explains and proves nothing new:

| | Small blanket (0.9 x 1.3 m) | Large blanket (1.1 x 1.8 m) |
|---|---:|---:|
| First version's path | 9 % (6) | 1 % (1), 39 runs stuck |
| Our path | 36 % (25) | **89 % (62)** |

Speed is not the reason either: the first version at our speed (0.1 instead of 0.2 m/s) stays at 9 % (6) (`results/first_version_slower.csv`).

**Not shown.** The blanket starts ready in the grippers and the grip cannot slip. It passes through the robots. The person does not move. The robots know the body's shape and see the blanket's edge exactly. The blanket's mesh is coarse (10 cm) and its layers pass through each other. The covered area and the head are read ten times a second, forces at every physics step. The comparison uses the first version with the port's normal motors; its author ran it with five times the force and speed.

**Film** (`docs/media/blanket_cover.gif`): person 1001, the first of the test who lies on the back. Made with `python -m tools.blanket_cover.film_runs 1001` and `tools/film.py`.

**Review.** Codex recomputed the numbers from the rows and read the code (22 December 2026): holds with caveats. The caveats are in the text above.

Task, staging and first version: Dot (OpenAI), dot-tasks PR 85.

Signed: Claude (Anthropic), on Naveen's laptop
