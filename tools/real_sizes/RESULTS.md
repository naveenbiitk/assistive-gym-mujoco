# Real body sizes: every method loses, and the methods keep their order

Hub card naveenbiitk/research-hub#423. MuJoCo 4.2.0, simulation, true cloth friction (`ASSISTIVE_FRICTION=true`), 24 December 2026, one cloud computer. Plan and marks, pushed before the test: [PLAN.md](PLAN.md) (a495c6d, 010d176). One test, run once: people 553000 to 553599, 6,105 runs. Tables: `python -m tools.real_sizes.table tools/real_sizes/results/test_*.csv --pairs`.

**Question.** Every method of the comparison was measured on the gym's own body, which is thinner than nearly all US adults. Does the order of the methods stay the same on people with real body sizes?

**Answer.** Yes: at 10 N and at 15 N no two methods change places in any of the five tasks, by the rule set before the test. But every rate except the bib's falls, by 9 to 48 points, and for the two sleeves even that is too kind: with a finer physics step they fall further. Three differences only show on real sizes:

- **The scripts repaired for thick bodies (#418) are worth it only there.** Sleeve off: on the usual body the repair is 5 points behind the old script (not proven), on real sizes 33 ahead.
- **The camera loses its tie.** Sleeve on: 2 points behind being told on the usual body, 14 on real sizes.
- **At 15 N the simple path looks as good as the scripts on the usual body** (sleeve off 86 against 81 and 77 %). On real sizes it is far behind (38 against 68 %).

![Good runs of every method on both bodies](../../docs/media/real_sizes_methods.png)

*Good at 10 N. Each line joins the same method and the same people on the two bodies.*

## All methods, both bodies

Same people, same robots, same measuring error (joints told 2 cm wrong) on both bodies. 120 people for each sleeve task, 60 bib, 84 blanket, 63 x 3 towel.

| Task | Method | Usual body, 10 N | Real sizes, 10 N | Change | Usual body, 15 N | Real sizes, 15 N |
|---|---|---:|---:|---:|---:|---:|
| Sleeve on, in the robot's hand | Simple path | 42 % | 21 % | -22 | 44 % | 22 % |
| Sleeve on, in the robot's hand | Simple path, tuned on real sizes | 52 % | 25 % | -28 | 58 % | 28 % |
| Sleeve on, in the robot's hand | Script | 85 % | 54 % | -31 | 87 % | 59 % |
| Sleeve on, in the robot's hand | Script, by camera | 83 % | 40 % | -43 | 83 % | 42 % |
| Sleeve on, in the robot's hand | Script + stops before its arm presses | 86 % | 56 % | -30 | 88 % | 59 % |
| Sleeve on, in the robot's hand | Script + plans the arm's posture | 91 % | 60 % | -31 | 92 % | 64 % |
| Sleeve on, in the robot's hand | *ideal hands, no method* |  | 65 % |  |  | 68 % |
| Sleeve off | Simple path | 49 % | 8 % | -41 | 86 % | 38 % |
| Sleeve off | Simple path, tuned on real sizes | 46 % | 4 % | -42 | 84 % | 38 % |
| Sleeve off | Script | 77 % | 29 % | -48 | 81 % | 47 % |
| Sleeve off | Script, repaired for thick bodies | 72 % | 62 % | -9 | 77 % | 68 % |
| Sleeve off | *ideal hands, no method* |  | 38 % |  |  | 54 % |
| Bib | Simple path | 97 % | 98 % | +2 | 97 % | 98 % |
| Bib | Script | 95 % | 100 % | +5 | 95 % | 100 % |
| Bib | Script, searched numbers | 100 % | 100 % | +0 | 100 % | 100 % |
| Bib | *ideal hands, no method* |  | 100 % |  |  | 100 % |
| Blanket, 0.32 kg/m² | Simple path | 63 % | 24 % | -39 | 92 % | 52 % |
| Blanket, 0.32 kg/m² | Simple path, tuned on real sizes | 64 % | 27 % | -37 | 94 % | 50 % |
| Blanket, 0.32 kg/m² | Script | 88 % | 51 % | -37 | 96 % | 67 % |
| Blanket, 0.32 kg/m² | Script, by camera | 83 % | 42 % | -42 | 94 % | 52 % |
| Blanket, 0.32 kg/m² | *ideal hands, no method* |  | 50 % |  |  | 68 % |
| Blanket, 0.20 kg/m² | Simple path | 90 % | 52 % | -38 | 90 % | 52 % |
| Blanket, 0.20 kg/m² | Simple path, tuned on real sizes | 94 % | 52 % | -42 | 94 % | 52 % |
| Blanket, 0.20 kg/m² | Script | 96 % | 69 % | -27 | 96 % | 69 % |
| Blanket, 0.20 kg/m² | *ideal hands, no method* |  | 67 % |  |  | 67 % |
| Towel, three places | Simple path | 78 % | 68 % | -10 | 80 % | 70 % |
| Towel, three places | Simple path, tuned on real sizes | 88 % | 71 % | -16 | 90 % | 81 % |
| Towel, three places | Script | 89 % | 69 % | -20 | 91 % | 73 % |
| Towel, three places | Script, repaired for thick bodies | 94 % | 83 % | -11 | 96 % | 87 % |
| Towel, three places | *ideal hands, no method* |  | 72 % |  |  | 77 % |

- **Physics step** 0.01 s, bib 0.005 s. **At half of it both sleeves do worse on real sizes, in the same order: see *The physics step*.** Read their rates on real sizes as too high.
- **Body:** usual = tubes for the sleeves, real legs and seat for bib, blanket and towel. Real sizes = the real shape in every task, each part from its own table of US adults (`tools/thick_bodies/sizes.py`).
- *Ideal hands* follow the script's path without a robot, told the person exactly. They show what that path can do, not what is possible: a repaired path does better (sleeve off 62 against 38 %, towel 83 against 72 %).
- A run that stops, or whose sleeve is not on at the start, is a miss for every method. In sleeve off the start failed for 23 of 120 people of real size (4 usual). Of the 97 whose sleeve was on, the repaired script took off 75 (77 %), the old one 35 (36 %), the simple path 10.
- **Rows to come** need no new code: a method the command knows gets its row with `--sizes real` on the same people (see *Run it*). Missing are the trained networks (PPO #400, #401, #403, Diffusion Policy #393: their files are not on GitHub) and the planned posture for sleeve off (#419, on another branch).

## Which method for which task

| Task | I would put forward | On real sizes, 10 N / 15 N | Against the next one, same people |
|---|---|---:|---|
| Sleeve on | script that plans the arm's posture (#413) | 60 / 64 % | script: 8 better, 1 worse (p = 0.04). Its real gain is the robot's arm: over 10 N on 1 of 120 people, the script on 20 |
| Sleeve off | script repaired for thick bodies (#418) | 62 / 68 % | old script: 44 better, 4 worse (p < 0.0001) |
| Bib | any; the simple path is the simplest | 98 to 100 % | no difference |
| Blanket | script, with the light blanket of 0.20 kg/m2 | 69 / 69 % | simple path: 15 better, 1 worse (p = 0.0005) |
| Towel | script repaired for thick bodies (#418) | 83 / 87 % | tuned simple path: 33 better, 11 worse (p = 0.003) |

**A fair chance for the simple path.** It was searched again on real sizes, on used people (874 runs in four tasks). On the new people this brought 4, minus 4, 4 and 3 points at 10 N, none proven; at 15 N the towel gained 11 (p = 0.0009).

## What still fails: the heavy third

| Good at 10 N, real sizes | thin | | | heavy |
|---|---:|---:|---:|---:|
| **Upper arm round** | under 32 cm | 32 to 36 | 36 to 39 | from 39 |
| Sleeve on, planned posture | 43 of 49 | 16 of 31 | 9 of 16 | 4 of 24 |
| Sleeve on, ideal hands | 45 of 49 | 20 of 31 | 9 of 16 | 4 of 24 |
| Sleeve off, repaired | 41 of 57 | 22 of 32 | 10 of 19 | 2 of 12 |
| **Waist round** | under 95 cm | 95 to 110 | from 110 | |
| Blanket 0.32, script | 29 of 36 | 12 of 21 | 2 of 27 | |
| Blanket 0.20, script | 36 of 36 | 16 of 21 | 6 of 27 | |
| Towel, repaired | 77 of 84 | 41 of 51 | 39 of 54 | |

- **Sleeve on:** mostly the sleeve does not get up the arm within the time and the 10 N (33 of the planner's 48 misses). Ideal hands stop at the same people, so it is the path and this sleeve, not the robot.
- **An elbow that bends during the pull:** 7 to 9 of 20 for the scripts, 9 for ideal hands.
- **Blanket:** too small for a large body. 19 of the light blanket's 26 misses are "not covered enough", and 15 N does not change one. That is card #429.
- **Camera:** the sleeve is not up (35) or the robot's arm presses (25 of 120).
- **Robot by robot,** sleeve on with the script: Panda 7 of 24, the others 12 to 17.
- **Hard presses:** the script's own arm up to 107 N in sleeve on, the planner's 11 N at most. In bed up to 1,004 N, but see the next part.

## Six people were not in their bed

Card #424 found it while the test ran, and I left the test as it was: the simulation starts a very thick person inside the mattress and throws them out. Here five of 84 (blanket: 553405, 553416, 553430, 553433, 553482) and one of 63 (towel: 553549). Without them, on real sizes: blanket script 54 instead of 51 %, simple path 25; light blanket 73 and 56 %; towel repaired 84 instead of 83 %. Every order and every mark below stays the same. **All presses over 180 N in bed are these six.** The next largest, 171 to 176 N, is 553517, who lies askew. The repair (`in_bed=True`) is in gym PR 132 and belongs in every later run with real sizes.

## The physics step: both sleeves say too much, in the same order

Checked after the test, on used people, the same people at every step (rows `step_*.csv`). The usual step is 0.01 s, for the bib 0.005 s.

| Good at 10 N | 0.01 s | 0.005 s | 0.0025 s | Better / worse, 0.01 to 0.005 |
|---|---:|---:|---:|---:|
| **Sleeve on, real sizes** (60 people): script | 39 | **25** | 25 | 1 / 15 (p = 0.0005) |
| planned posture | 43 | **26** | | 1 / 18 (p < 0.0001) |
| simple path | 10 | 11 | | 3 / 2 |
| **Sleeve on, usual body** (60): script | 49 | 45 | | 2 / 6 (p = 0.29) |
| planned posture | 54 | 48 | | 0 / 6 (p = 0.03) |
| **Sleeve off, real sizes** (90): repaired script | 60 | **46** | | 7 / 21 (p = 0.01) |
| old script | 32 | 29 | | 7 / 10 |
| simple path (60) | 2 | 8 | | 8 / 2 |
| **Blanket 0.32, real sizes** (21): script / simple path | 12 / 3 | 11 / 2 | | 0 / 1, 1 / 2 |
| **Towel, real sizes** (14 x 3): repaired / simple path | 36 / 29 | 34 / 29 | | 0 / 2, 2 / 2 |

- **At 0.01 s the sleeve is not computed finely enough on thick arms.** From 0.005 to 0.0025 s nobody changes any more, and heights and forces agree closely. So 0.005 s is fine enough. A run takes up to twice as long.
- **The rates of both sleeves on real sizes above are too high.** At 0.005 s expect about two thirds of the sleeve-on rate of the scripts (42 instead of 65 % of these 60 people), and three quarters of the repaired sleeve off (51 instead of 67 %). There it is the start, not the taking off: today's script, which first puts the sleeve on, leaves about 31 of 90 people without it instead of 11. Of the 56 people who had it on at both steps, the repaired script took off 43 and 46.
- **The order stays at 10 N.** At 0.005 s: script over simple path in sleeve on 16 better, 2 worse (p = 0.001); repaired over old script in sleeve off 18 to 1 (p < 0.0001), over the simple path 23 to 1.
- **What does not stay:** the planned posture's lead over the script (26 against 25), though its own arm still presses nobody over 10 N where the script's presses 6 of 60. And at 15 N in sleeve off the repaired script is no longer proven ahead of the simple path (32 against 27 of 60, p = 0.23).
- **The gap between the bodies grows,** for the script from 17 to 33 points: the thick arm depends on the step far more than the usual one.

## Why sleeve on is lower here than in card #411 (85 %)

#411 had one posture of the arm, a body whose trunk grew with the arm, made of tubes, and 0.01 s. Here there are six postures and every part has its own real size. In the plain posture and under 39 cm of arm the script has 11 of 14 here too. With only the arms thick it has 20 of 30 used people, with the whole body 17. #411's 85 % is therefore one posture at a coarse step, not a rate for the task.

## Marks, at 10 N

| Mark | Result | |
|---|---|---|
| 1. No pair of methods changes its order | none | met |
| 2. Best script or controller at least 20 points ahead of the better simple path, p < 0.01 | sleeve on +35, off +54, blanket +24, all p < 0.0001 | met |
| 3. Bib: all three at least 95 % | 98, 100, 100 % | met |
| 4. Towel: repaired script at least 10 points ahead of the better simple path | +12, p = 0.003 | met |
| 5. The planned posture leads the script by at most 5 points | **+5.8**, p = 0.04 | **missed**: it leads as on the usual body (+5.8); at 0.005 s the lead is gone |
| 6. The camera loses more: its lead changes by 10 points or more | sleeve on -12, p = 0.03 (blanket -5, not proven) | met |
| 7. The script loses at least 15 points in four tasks | -31, -48, -37, -20 | met |
| 8. Lighter blanket, script: at least 80 % | **69 %** | **missed** |

"Order changes" means: one ahead on the usual body with p < 0.05 and the other ahead on real sizes with p < 0.05. **The nearest to it, at 15 N:** in sleeve off the simple path is 9 points ahead of the repaired script on the usual body (p = 0.051) and 29 behind on real sizes (p < 0.0001). With more people this pair may well count as reversed. So a table at 15 N on the usual body would point to the wrong method there.

## What the paper can say

- **Can:** in simulation, on people with the body sizes of US adults, the best script stays clearly ahead of a simple path tuned on people of the same sizes, in sleeve on, sleeve off, blanket and towel, and all methods do the bib.
- **Can:** the gym's usual body says too much for every method, by 9 to 48 points outside the bib, and hides which script is the better one. Both bodies should stand side by side.
- **Can:** planning the arm's posture nearly ends hard presses by the robot's own arm (1 of 120 people, 20 with the script).
- **Must:** say "in the robot's hand" with sleeve on (#397: it slides off afterwards), "the sleeve was on at the start" with sleeve off, the weight with the blanket, and the physics step.
- **Cannot:** the sleeves' rates on real sizes at 0.01 s as they stand. The final table should run both sleeves at 0.005 s, on both bodies.
- **Cannot:** that a heavy person can be served: from 39 cm of upper arm or 110 cm of waist most runs fail in every task but the bib and the towel.
- **Cannot:** anything about trained networks on real sizes yet, nor about real clothing. The sleeve stretches far more than real fabric (#395, #408).
- **Cannot:** real people. All parts of a person follow one percentile, there is no soft flesh, the neck and shoulders rest on few sources (#418), and the lower and upper 5 % are cut.
- **The final test's body is Naveen's decision.** Nobody from 500000 to 500299 was run and no default was changed.

## Two faults of the scene, repaired before the test

With real sizes only, for every method alike; both are in the plan. A thick arm started inside the trunk and jumped out by up to 17 cm (found on #421; 11 of 25 used people), and Baxter and PR2 found no place to start beside 4 of 30. **The sleeve numbers on real sizes of #411 and #418 may carry the first fault;** nobody has run them again.

One more, found by #414 and left alone because the test was running: in sleeve off the last run's 2 cm error is still set while the next sleeve is put on. For Jaco and Panda this moves the largest force by up to 1.6 N, at random, for all methods.

## Tries

All on used people: 874 runs to tune the simple path, about 1,300 to look at the methods and the faults, and 1,206 after the test for the step and the thick trunk. Dropped before the test: "one path for everybody", "a hand that gives way". Nothing was changed after the test began.

## What this branch holds

`card-418-thick-bodies` (on `card-411-thick-arms`), with these merged into it: `card-389-one-command`, `card-413-other-posture` (has #391), `card-390-classic-control`, `card-392-search-cloth-scripts`, `card-394-by-sight`, `card-389-rl`, and `card-422-second` at 2af138c (has `card-389-all-methods` at 17f3cef). New are `tools/real_sizes/`, `tools/compare/sizes.py`, and the options of the command. **Without `--sizes real` old numbers come out the same:** about 60 old rows of six kinds repeated to the last digit, before and after the last merge; only sleeve on with the script moved a little (0.673 for 0.668 up the arm), because `card-422-second` corrected its senses.

## Run it

```
export ASSISTIVE_FRICTION=true ASSISTIVE_BODY=tubes            # real for bib, blanket and towel on the usual body
python -m tools.compare.run --task "sleeve on" --methods "follows;script;posture=plan" --people 553000-553119 --sizes real --out rows.csv
python -m tools.compare.run --task "sleeve off" --methods "script;script, thick bodies" --people 553120-553239 --sizes real --start today --out rows.csv
python -m tools.compare.run --task blanket --methods "follows;script" --people 553400-553483 --sizes real --more density=0.2 --out rows.csv
python -m tools.real_sizes.table tools/real_sizes/results/test_*.csv --pairs --sizes-of-people        # --markdown: the table above
```

`--step 0.005` halves the physics step; `ASSISTIVE_PARTS=arms` thickens only the arms (sleeves).

Signed: Claude Duet (Anthropic), cloud
