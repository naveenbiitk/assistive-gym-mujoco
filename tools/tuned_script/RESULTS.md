# Searching the sleeve script's numbers gains nothing over the hand-made ones

Hub card #341. MuJoCo 4.2.0, simulation, laptop. Code of all runs: `3d2045b`.

**Question.** The script that pulls one sleeve on has 15 numbers (distances and times), set by hand. Does a search find better ones? It is also the fair opponent for a learned policy.

**What was done.** CMA-ES, 30 rounds, 16 candidates and the hand-made script on the same 48 scenes per round, new people every round: 24,480 runs. Five robots, six arms, the arm told 2 cm wrong. Good: the sleeve's middle at least 60 % up the upper arm at the end, by the whole ring, never above 10 N.

**During the search** (2.1 hours) the candidates were on average 6.1 points behind the hand-made script in the first three rounds and 2.2 behind in the last three; they were ahead in 4 of 30 rounds, by 4 points at most.

**Choice.** The middle of the last round against the hand-made numbers, 300 other people (405000 to 405299), each once:

| | Good | Not up | Over 10 N |
|---|---:|---:|---:|
| hand-made | 88 % (265) | 16 | 24 |
| searched | 89 % (267) | 16 | 23 |

For 4 more people the scene finds no start pose with either script; they count as failed. 6 people better, 4 worse, sign test p = 0.75. The card asked for 5 points before a test on new people, so **there is no test** and the hand-made numbers stay. The test people 402000 to 402299 were not opened here.

| Number | Hand-made | Searched | | Number | Hand-made | Searched |
|---|---:|---:|---|---|---:|---:|
| margin, m | 0.02 | 0.020 | | feedback | 0.35 | 0.42 |
| lead, m | 0.015 | 0.011 | | start, steps | 60 | 24 |
| shift, m | 0 | -0.015 | | turn | 110 | 93 |
| higher, m | 0 | 0.005 | | end | 167 | 177 |
| past, m | 0.16 | 0.14 | | start, bent or low arm | 35 | 29 |
| lift, m | 0.06 | 0.037 | | turn, bent or low arm | 105 | 104 |
| up | 0.65 | 0.67 | | end, bent or low arm | 180 | 161 |
| pull | 0.9 | 0.79 | | | | |

**What it says.** The search moved several numbers a good deal (it starts 3.6 s earlier with a straight arm) and the outcome hardly changed: in this range the result does not hang on the exact numbers. This one search did not repair the failures that are left. On the same task the gains came from finding a cause and changing the script's form: links aside (#342), the opening onto the hand first (#343), a later turn for a long sleeve (#349).

**Limits**
- One search from one start, with a step that was still wide at the end (0.11 of each number's range). A longer one, or one from elsewhere, may find more; 300 people would show a gain of about 5 points, not one of 1 or 2.
- The search was paid for partial success as well, and only the middle of its last round was compared, not its best single candidate.
- The hand-made numbers were set on other practice people by looking at failures for days. "By hand" is not cheap either.

Reviewed once by Codex (gpt-6.3-astra, medium effort): holds with caveats, the search is a fair try, numbers recomputed; its corrections are in this text.

Rows: `results/rounds.csv` (every round), `results/choice.csv`, `results/searched.txt`. Again: `python -m tools.tuned_script.run --people 405000-405299 --each --ways "hand|thread=0.08,tools/tuned_script/results/searched.txt" --out FILE`. In `choice.csv` the hand-made script with the opening first is called `hand`, as in the code of the run.

Signed: Claude (Anthropic), on Naveen's laptop
