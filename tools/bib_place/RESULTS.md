# Two robots put a bib on a person in a wheelchair: results (card 323)

Simulation only. Plan and marks: `PLAN.md`, committed as 4b31b7c before the test. Test rows: `results/test.csv`, made with that commit by
`python -m tools.bib_place.run --people 1000-1071 --ways "dot;ours" --out results/test.csv` on Naveen's laptop.

**Problem before.** Dot's first version (dot-tasks PR 87) was made for one woman who sits upright. With other people the bib slides off, because a Stretch cannot lift the straps over tall shoulders, and the path does not follow the body. In 10 of 72 runs (14 %) a robot pressed on the person with 21 to 42 N.

**What changed.** Each robot holds the strap with a clip on a short rod that reaches 20 cm inwards and 13 cm up. So the straps lie close to the neck, where the shoulder is flat. The robots pull until the front edge of the bib's opening is 6 cm above the base of the neck, and stay clear of the head and of the chair. The bib is wider, and its cloth lighter (0.35 instead of 0.64 kg per square metre).

**How it works now: positive.** All four marks pass.

| 72 new people, 12 in each posture | First version | Ours |
|---|---:|---:|
| **Good** | **28 % (20)** | **90 % (65)** |
| At least 90 % of the chest covered | 33 % (24) | 96 % (69) |
| A robot pressed on the person | 14 % (10) | 0 % (0) |
| Largest force of the bib on the person, median | 10.5 N | 6.7 N |
| Time | 14 s | 14 s |

| Mark | Needed | Got | |
|---|---|---|---|
| 1. Good with ours | at least 54 of 72 | 65 | pass |
| 2. Better than the first version | p < 0.01 | 49 people better, 4 worse, p = 7e-11 | pass |
| 3. Good in every posture | at least 7 of 12 | 12, 12, 12, 11, 10, 8 | pass |
| 4. No robot presses on a person; errors | none; at most 3 | none; 0 | pass |

By posture: upright, leaning back and leaning left 12 of 12 each, head down 11, leaning forward 10, leaning right 8. Men 98 % (39 of 40), women 81 % (26 of 32); first version men 10 % (4 of 40), women 50 % (16 of 32).

**The 7 that failed**
- 4 women leaning to their right: the strap pressed on the neck with 2.04 to 4.1 N, above the limit of 2 N. The chest was covered.
- 2 people leaning forward: 75 and 89 % of the chest covered.
- 1 person with the head down (person 1043): the bib slid off; the largest force in this run was 17 N.

**The neck.** The first version allowed 0.1 N on the neck. Ours lays the strap close to it and allows 2 N, a limit we chose. With 0.1 N only 5 of our 72 runs (7 %) would be good. How much is comfortable has to be asked of people.

**Is it only the other bib? No.** Asked after the test, on the same 72 people (`results/swapped_bibs.csv`), so this explains and proves nothing new:

| | First bib | Our bib |
|---|---:|---:|
| First version's path | 28 % (20) | 0 % (0) |
| Our path | 53 % (38) | **90 % (65)** |

**Review.** Codex recomputed the numbers from the rows and read the code (22 December 2026): holds with caveats. It found that the plan and the first text of this page described the stopping rule the wrong way round ("below the neck"). The code and the numbers did not change. The caveats are in the text below.

**Not shown.** The bib starts ready in the clips and the clips cannot slip. It passes through the robots and through itself, and its mesh is coarse (5 cm). The person does not move. The robots know the body's shape and see the bib's opening exactly. The rod with the clip does not exist yet. The covered area is read ten times a second, forces at every physics step. The chest is counted up to 4 cm below the base of the neck. The neck's force includes the head. Force and time medians leave out runs that stopped. The comparison uses the first version with the port's normal motors; its author ran it with five times the force and speed. Its second version, with a magnet behind the neck, is not in this test.

**Film** (`docs/media/bib_place.gif`): person 1002, the first of the test who sits upright. Made with `python -m tools.bib_place.film_runs 1002` and `tools/film.py`.

Task, staging and first version: Dot (OpenAI), dot-tasks PR 87.

Signed: Claude (Anthropic), on Naveen's laptop
