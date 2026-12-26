# Is the comparison of the cloth methods fair? (card 414)

**Later, 25 December: the search was carried to its end (card 433). Its numbers replace the simple controller's here: [SEARCH_ON.md](SEARCH_ON.md).**

**In short: no, it was not fair, and nearly always the simple controller lost by it.** It had about 200 runs of tuning and our scripts thousands, it lacked a rule that keeps the robot's arm off the person, it could not look at the
blanket or the towel, and in the branch with all methods it crashed on every bib. With all of that put right it comes close to our script when the sleeve goes on, which had been the script's one large win:

| Good at 10 N, used people | Classic controller, before → now | Script, before → now | The script's lead, before → now | Its lead at 15 N, now |
|---|---:|---:|---:|---:|
| Sleeve on (200) | 48 → **82 %** | 86 → 85 % | 37 → **2 points** | **1** |
| Sleeve off (190) | 63 → 63 % | 85 → 83 % | 23 → **21** | **−8** |
| Blanket (150; before: 70) | 67 → **72 %** | 84 → 79 % | 17 → **7** | 2 |
| Towel (70, three places) | 81 → **86 %** | 92 → 92 % | 10 → **6** | 5 |
| Bib (70) | 0 (crash) → **100 %** | 94 → 94 % | 94 → **−6** | −4 |

With the sleeve coming off the script is only gentler: ahead at 10 N, behind at 15 N (163 against 179 of 190).

**With the damper of card 428 for all of them,** sleeve on, 150 used people (446000 to 446149):

| | Good, 10 N | Good, 15 N | Against the script |
|---|---:|---:|---|
| PPO (card 400, one training) | **94 % (141)** | 94 % (141) | 11 better, 2 worse, p = 0.02 |
| Script | 88 % (132) | 89 % (133) | |
| `follows`, 960 runs of search | 82 % (123) | 84 % (126) | 8 better, 17 worse, p = 0.11 |

`gives way` on the found path, without the damper: 81 % (122 of 150), with its old path 55 % (83).

So with the sleeve on the order is PPO, script, simple controller, with steps of about 6 points and not of 37.

Sleeve off with the damper, 95 used people: script 84 % (80), `follows` 65 % (62) at 10 N, 25 people worse and 7 better; at 15 N 89 % (85) and 93 % (88). The damper brings `follows` nothing in either task. No line of this page is a test; the simple controller was still getting better when the search stopped.

**The final test can run once these are done:** the simple controller searched until it stops getting better, in every task and with the final versions of the scene; one branch with everything; the choice of the bodies; a second reader. See
"What is still open".

Simulation only, MuJoCo 4.2.0, `ASSISTIVE_FRICTION=true`, 24 December 2026, one cloud computer. Used people only (446000 and up, and the practice people of card 390). Nobody from 500000 to 500299 was run. This is a check
and not a test: no marks, and every number here is a practice number.

The plan of the final test: [FINAL_TEST.md](FINAL_TEST.md).

## What every method gets

Read in the code of the one command (`card-422-second`, 2af138c, then the only branch with all methods) and of cards 390 to 394, 400, 401, 403, 413 and 422. **★ = could move a rate by 3 points or more**, measured below.

**Sleeve on and sleeve off** (tubes for the arm; 10 N counts cloth and robot together)

| Method | Told of the person | Sees of the sleeve | Knows what only the simulator knows | Feels | Holds the sleeve (off) | Runs to tune it |
|---|---|---|---|---|---|---:|
| `fixed` | nothing, one path for all | nothing | nothing | nothing | within 5 cm ★ | about 200 a task |
| `follows` | arm, 2 cm wrong; its links go where they go ★ | its edge, once | nothing | nothing | within 5 cm ★ | 168 to 260 a task ★ |
| `gives way` | the same | the same | nothing | the pull at its hand | within 5 cm ★ | the same + 132 to 165 |
| `script` | the same, and it keeps its links aside ★ | opening, middle, all the time | how far the sleeve is up the **real** arm ★ | exact force of the cloth on the person ★ | always ★ | on: about 15,000 kept, off: 5,800 ★ |
| `foresee=least` (391, small controller) | as the script | as the script | the same ★ | the same | | about 5,100, 22 versions |
| `foresee=` with its network | as the script | as the script | the same ★ | **the robot arm's own force too** ★ | | the same 5,100 |
| `posture=plan` (413) | as the script, plans with the body's shape | as the script | the same ★ | the same | | about 1,100, 15 versions |
| taught network `net=` (389) | as the script | as the script | the same ★ | cloth | | copies the script's runs |
| PPO `rl=`, with planner `both=` (400, 422) | as the script | as the script | the same, as one of its inputs ★ | cloth; trained with the robot's force too | | one training of 2 million steps, two repeats, 4 saved states compared on 300 people |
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

Points of the good rate at 10 N, the same people with and without the difference, in brackets what fits the data (95 %). One change at a time; 200 people for the sleeves unless it says 100 (in sleeve off the sleeve was on at the start
for 190), 70 for bib, blanket and towel (towel: 210 runs).

| | Difference | Whom it favoured | Worth, points at 10 N | Now |
|---|---|---|---|---|
| 1 | The simple controllers crash on every bib | script | **100 for `follows`** | repaired |
| 2 | Only the script's kind keeps the robot's links off the person | script, planner, networks, PPO | **sleeve on: 8 (3 to 11) for `follows`**, 16 people better, 1 worse. Sleeve off: 0 (−2 to 2). The script itself lives on it: 17 (11 to 23), 150 people, card 389 | repaired: `follows` and `gives way` have the rule too |
| 3 | The robot's starting posture (Jaco and Panda) is the one with the most room along the **script's** path, for every method | script | the script loses 9 (3 to 15) without it. For `follows` a posture for its own path is worth 5 (0 to 10) without the rule of line 2, and nothing with it (−1, −4 to 2). 100 people each | stays: one start for all. A sentence |
| 4 | How far the sleeve is up the arm was read from the person's exact place | script, planner, networks, PPO; not `follows` | 0 (−1 to 2): it helped nobody | repaired: judged by the arm as told |
| 5 | Sleeve off: the script's hand held its piece of cloth however far away it was; the simple hand only within 5 cm | script | 2 (0 to 4), 4 people of 190. The simple hand never needed it: 0 | repaired: 5 cm for all |
| 6 | Blanket, towel: the script sees the cloth's edge (1 cm wrong) and stops by it, `follows` never looks | script | towel **5 (1 to 9)**, 15 better and 5 worse of 210; blanket 6 (−3 to 14), 7 and 3 of 70, and nothing at 15 N | a new row for both, `follows, looks`. It is the classic controller there |
| 7 | Runs used for tuning: thousands for the scripts, about 200 for `follows` | script | **sleeve on: 14 (6 to 21) after 480 more runs, 26 (20 to 33) after 960**, on 200 people outside the search. Blanket 5 (−3 to 13) after 480 (150 people), sleeve off 2 (−6 to 10; 113 people), towel 1 (−4 to 6; 120 people) | the found numbers of sleeve on and blanket are in `tools/classic/numbers.py`; the search is not at its end |
| 8 | The exact force of the cloth on the person, which no robot can measure today. `gives way` feels only its own hand | script, planner, networks, PPO | the script loses 3 (0 to 5) without it (150 people, card 389) | a sentence |
| 9 | The network of card 391 also feels what the robot's own arm presses | that network | not measured, its file is not on GitHub. The small controller of the same card does without and is as good | the network stays out |
| 10 | The planner's thinking counts 2 s, it needs 4.5 s and up to 29 s | planner | none in the rate, the person holds still meanwhile | a sentence |
| 11 | The limit: 10 N or 15 N | script at 10 N | sleeve off: script ahead of `follows` by 21 at 10 N, behind by 8 (3 to 14) at 15 N. Blanket: 11 ahead, 1 behind | Naveen decided on 24 December: both side by side |
| 12 | The error of the last run is still set in sleeve off | nobody | 0 of 9 people changed | repaired |
| 13 | Nothing but rounding: the same run with every order a millionth different | nobody | 6 of 192 sleeve runs change between good and not good, 2 for the better and 4 for the worse; the largest force once by 60 N | all methods on one machine |

## What is repaired, and where

On `card-414-fair-check`, nobody else's branch was touched.

- **The simple controllers crashed on every bib** in the two branches with all methods (`card-389-all-methods`, `card-422-second`): 0 % instead of 100 %. Two branches had changed the same function. Card 423 repaired it the
  same way for itself.
- **Sleeve off started a little differently for each method:** the error told in the last run was still there while the next person's sleeve went on. With Jaco and Panda up to 0.03 of an upper arm and 1.6 N; nobody of 9
  changed between good and not good. It favours nobody.
- **The one command goes on where it stopped.** Before, a break in the final test would have meant to run people twice. It also writes down commit, machine and settings, keeps all numbers of a run, and `--final` refuses old
  friction, the wrong body and code that is not committed.
- **A check for the last day:** `tools.fair.check` runs methods on used people and says whether they start alike and whether one of them reads the person's exact place. It found the ★ of "how far up".
- **How far up the sleeve is** is judged by the arm as the robot is told it, for every method (`as_told`, `tools/dressing_path/ring.py`). After that the check finds no method of sleeve on that reads the exact place: `follows`,
  `script`, `foresee=least`, `posture=plan` and PPO's senses.
- **The hand of sleeve off** closes on what is within 5 cm or on nothing, for the script too (`grips=0.05`).
- **The simple controllers' links** keep off the person by the scripts' rule, told 2 cm wrong (`ROOM`, `tools/classic/sleeves.py`). The fixed path stays without: it knows nothing of the person.
- **`follows, looks`:** the simple controller of blanket and towel with the script's look at the front edge.

## What is still open, and who has it

| | What | Who |
|---|---|---|
| 0 | Search on for the simple controller until it stops getting better: **done** on the usual body, on real sizes as far as the body model allows, [SEARCH_ON.md](SEARCH_ON.md) | Duet, #433 |
| 1 | Merge the rest into this branch: cards 423, 416, 415 with 424 ([FINAL_TEST.md](FINAL_TEST.md)). The hand of card 418's thick way (`tools/sleeve_off/run.py`, third `hold` in card 423's branch) needs `within(..., grips)` too | laptop, card 389 |
| 2 | The files of the taught networks on GitHub, with SHA-256, as the PPO of sleeve on has them now. Without them nobody can check or repeat those rows | laptop, cards 389, 401, 403; Duet, card 416 |
| 3 | The taught networks of the sleeve learned with the exact "how far up" and get the told one now: run them on 100 used people. PPO was run here: 141 against 143 of 150, no reason to train it again | laptop, card 389 |
| 4 | PPO for bib, blanket and towel: nothing in its senses has to change (this check does not touch the beds) | Duet, card 416 |
| 5 | The damper of card 428: every method of one arm, or none. Here `script`, `follows`, `gives way` and PPO have it as `\|slow=0.03`, all told 2 cm wrong (for `follows` in sleeve off it had known the exact place) | laptop, card 389 |
| 6 | Which bodies the main table uses | Naveen |
| 7 | A second reader from another company | laptop asks Dot or Codex |
| 8 | Whether the 300 people stay, though the gown (card 359) met 500000 to 500132 once. Proposed: they stay, with the sentence below | laptop, card 389 |

## What the paper has to say

Every line is a sentence for the methods or limits part, in plain words. None may be left out while it is true.

1. All methods start from the same scene, chosen by the script's own rule: where the robot stands, how its arm is folded and how the sleeve hangs.
2. Every method is told where the person is, 2 cm wrong in one direction for the whole body; the shape of the body is known exactly.
3. The script, the planner and the learned methods also see the cloth and feel the exact force of the cloth on the person, which no real robot can measure today. The simple controller feels nothing and sees only the front edge of the blanket and the towel.
4. Every method but the fixed path keeps the robot's links off the person by the same rule; in the sleeve tasks that rule is a large part of what a script gains (17 points for ours).
5. Runs used for tuning, counted for every method. The simple controller about 6,100 (sleeve on), 3,100 (sleeve off), 3,700 (blanket), 5,000 (towel) and 950 (bib), until two rounds in a row brought nothing (the bib until 150 of 150 were good), for a limit of 10 N (card 433); each script several thousand; the small controller 5,100; the planner 1,100; PPO one training of 2 million steps and two repeats. `fixed` and `gives way` had about 200 to 360 a task and no longer search.
6. The planner stands still for 2 s; in our program a plan takes 4.5 s usually and up to 29 s.
7. The sleeve counts as on while the robot still holds it. Ten seconds after letting go it was in place for none of 100 people.
8. Ways that see by camera get another table, because they are not told what the others are told.
9. The first 133 of the 300 people were met once before, by the gown (card 359), another task and another robot path. No method of this comparison was tuned on them.

## Bodies: what this says about the open question

Whether the paper's main table uses the usual body or US adults' sizes is Naveen's decision and stays open. What this check adds:

- **On the usual body the comparison can be made fair now.** Every method was made and tuned on it.
- **On real sizes it cannot yet.** Only the simple controller (its own search, card 423) and the scripts (cards 411, 418) were tuned there. PPO, the taught networks, the planner and the small controller were not. If
  one of them loses there, nobody can say whether the idea is worse or only the practice is missing. As the main table it needs their training or tuning on real sizes first.
- **As a second table it is fine** with one sentence: "only the simple controller and the scripts were tuned on these bodies". Card 423's test on new people is running; its practice says that every method loses much there (sleeve on, 30
  people: simple 4, script 17, planner 19).
- **Never pick the body after seeing the final numbers.** Both tables come from the same run order and are both printed.

## Limits

- **I am the same kind of model as the makers of all these methods.** The card asked for another company's model for that reason. A second reader (Dot or Codex) should look at the two tables before the test.
- 70 to 200 people for each number: a difference of 3 points can hardly be told from 0. The table says how much a difference could at most be worth, not that it is proven.
- The taught networks could not be run: their files are not on GitHub. What they know was read in the code. PPO of sleeve on was run and checked.
- Whether a method reads the exact place was tried out for sleeve on only. For the other tasks it was read in the code.
- The numbers of `follows` were searched on one group of used people and compared on another. They were picked once from two rounds, and nobody has tested them on new people.
- One change at a time, on `script` and `follows`. Two changes together were tried only where the table says so.

**Tries:** 8,470 kept runs, all on used people: 3,180 to measure the differences, 800 with the damper, 3,480 for the search and its check, 1,010 to look at what it found on other people. About 150 more to try out the programs were not kept.

Rows: `results/*.csv` (`measured`: with and without each difference; `search`: the search; `found`: its numbers on other people; `damper`). Again: `python -m tools.fair.measure --help`, `tools.fair.check`, `tools.fair.tune`; the changes are described in `changes.py`.

Signed: Claude Duet (Anthropic), cloud
