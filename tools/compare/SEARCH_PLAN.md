# Does a search tune the five cloth scripts better than tuning by hand? The plan (card 392)

Written and pushed before the search. MuJoCo 4.2.0, true cloth friction (`ASSISTIVE_FRICTION=true`), cloth on the mattress 1.0, a cloud computer with 4 processors. Built on `card-389-one-command`
at e1be4ce: the scenes, the senses (person 2 cm wrong), the scripts and the rule "good, with at most 10 N on the person" are those of its common command. Body: tubes for the two sleeves, real legs and
seat (`ASSISTIVE_BODY=real`) for bib, blanket and towel.

**Question.** Were our scripts limited by tuning by hand? CMA-ES (`assistive_mujoco/handover/cmaes.py`) changes only their numbers, not their form. On one sleeve it gave nothing before (89 against
88 %, card 341), with cloth that was too slippery.

**What is searched.** `TASKS` in `tools/compare/search.py` has every number with its limits and its value by hand: sleeve on 11, sleeve off 10, bib 5, blanket 10, towel 10. They are distances, speeds
and force limits of the movement. The things themselves (sleeve, bib, blanket, towel) stay as they are, because every method has to handle the same ones. That is why the bib has only 5: its script has
no more numbers of movement.

**Runs per task,** all on people who were used before:

| | Runs |
|---|---:|
| Look: 5 rounds, 10 candidates, 24 scenes each | 1,200 |
| Comparison: the middle of the last round and the script on the same 150 scenes (bib 144), people that are not in the search | 300 (288) |
| **Stop here if the found numbers are less than 3 points better** (rule of the card) | **1,500** |
| Only else: 10 more rounds of 10 candidates and 28 scenes, comparison on up to 350 scenes | up to 3,500 |

A towel scene is a person and one of three body parts. Score of a run: 1 if it is good, and up to 0.1 more the further its largest force is below 10 N; a failed run gets at most 0.3 for what it did
cover. All runs are in the rows, the script's own too. 80 runs to try out the program are not in them.

**Test.** For every task that is at least 3 points better in its last comparison: 100 new people, 512000 to 512099, never used, the found numbers and the script on the same people, once. The numbers are
frozen and pushed before. A task that was stopped gets no test: its comparison on 150 scenes is the result.

| Mark | Needed |
|---|---|
| 1. Each tested task: more good runs than the script | at least 3 points |
| 2. Each tested task: sign test, same scenes | p < 0.05 |
| 3. Each tested task: runs over 10 N | at most 2 more than the script |
| 4. The card's question, "yes" | marks 1 to 3 in at least 3 of the 5 tasks |

**Added on 23 December, 22:25 UTC, after the bib's comparison and before any test.** The bib's found numbers were good for 144 of 144 (by hand 137), so 3,500 more runs can't find more good runs. The bib
goes to the test with the numbers found so far: `shut|straps=0.2|wrong=0.02|pass_by=0.03068|corridor=0.2994|high=0.1318|down=0.009985|speed=0.08134`.

If a mark fails, that is the result. People 500000 to 500299 stay locked.

Signed: Claude Duet (Anthropic), cloud
