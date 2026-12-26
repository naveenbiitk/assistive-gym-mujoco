# Sleeve on with a script that follows PPO's way (card 434)

**In short.** A script with eight points beside the arm, taken from where PPO's hand goes, puts the sleeve on for 91 % of 300 new people on the usual body and 71 % on real US body sizes, with at most 10 N. Our old script has 70 and 35 %. On the usual body the new script is within five percentage points of PPO (90 %); on real sizes PPO stays ahead (78 %; over 600 people and three trainings 73 to 80 % against 71 %). **All five marks fixed beforehand are met.**

MuJoCo 4.2.0, physics step 0.005 s, true friction, five robots, six postures and heights, the arm told 2 cm wrong, the rule that slows links near the person (3 cm) for all but the planned posture, which keeps its distance by its plan. The largest force is read at every physics step.

- **Before.** The old script was tuned at a physics step of 0.01 s, which is too coarse for this sleeve. At 0.005 s the sleeve often stays below the shoulder: 70 % on the usual body, 35 % on real sizes.
- **Changed.** `tools/compare/by_way.py`: the hand goes past the elbow by 27 cm and at least 15 cm out of the arm's plane before it goes up the upper arm. When the cloth holds it harder than 8 N for a second, it goes back 8 cm along its way and pulls again. The same numbers for both bodies.
- **Where the points come from.** The middle of PPO's hand in 28 good runs, then numbers tried by hand on used people (446000 to 446249): about 930 runs on the usual body and 1,120 on real sizes. Learning found the way. The script shows what it is, and is not an independent opponent of PPO.

## The test, once, 300 new people per body (594000 to 594299), laptop

| | usual body, 10 N | 15 N | real sizes, 10 N | 15 N |
|---|---|---|---|---|
| **new script (`way`)** | **91.0 % (273)** | **93.7 % (281)** | **70.7 % (212)** | **77.3 % (232)** |
| PPO, first training | 90.3 % (271) | 93.7 % (281) | 78.0 % (234) | 84.0 % (252) |
| PPO, second and third | 87.7 % (263), 91.0 % (273) | 92.7 % (278), 93.0 % (279) | being trained | |
| planned posture, on the old path | 70.3 % (211) | 70.3 % (211) | 41.7 % (125) | 41.7 % (125) |
| old script | 69.7 % (209) | 70.0 % (210) | 35.3 % (106) | 35.3 % (106) |

| mark, at 10 N, posted on card 434 before | result | |
|---|---|---|
| usual: better than the old script | 70 better, 6 worse, p < 0.0001 | met |
| real: better than the old script | 118 better, 12 worse, p < 0.0001 | met |
| usual: at least 80 % | 91.0 % | met |
| real: at least 60 % | 70.7 % | met |
| usual: less than 5 points below PPO (first training) | +0.7 points, 95 % interval -3.1 to +4.4 | met |

- **Real sizes against PPO, not judged:** 26 better, 48 worse, -7.3 points (-12.9 to -1.7), p = 0.014.
- **Three PPO trainings on real sizes, 600 new people** (594000 to 594299 and 598000 to 598299), 10 / 15 N; the first 300 people are the table above for the script and the first training:

| | good at 10 N | at 15 N | over 15 N | against the new script, 10 N | 15 N |
|---|---|---|---|---|---|
| new script | 71.0 % (426) | 77.0 % (462) | 15 | | |
| PPO, first training | 77.5 % (465) | 83.8 % (503) | 38 | 96 better, 57 worse, p = 0.002 | 83 and 42, p = 0.0003 |
| PPO, second | 72.7 % (436) | 82.7 % (496) | 40 | 78 and 68, p = 0.46 | 80 and 46, p = 0.003 |
| PPO, third | 79.5 % (477) | 87.0 % (522) | 36 | 99 and 48, p < 0.0001 | 89 and 29, p < 0.0001 |

  At 15 N all three are ahead of the script, at 10 N two of three. PPO presses over 15 N on more people (36 to 40 against 15). These comparisons over both blocks were not fixed beforehand.
- **By upper arm, the same 600 people, 10 N,** script and the three trainings: under 30 cm 162 and 146, 144, 157 of 175; 30 to 34 cm 135 and 148, 138, 148 of 173; 34 to 38 cm 90 and 117, 103, 119 of 151; 38 cm and more 39 and 54, 51, 53 of 100; one person had no start.
- **Choosing by the arm brings nothing that shows (card 447, dropped).** Script under 30 cm, PPO from there on, on 300 new people: 78.3 % against 77.0 % for the first training alone (9 better, 5 worse, p = 0.42; the mark was p < 0.05), with the second and third training 72.7 against 71.3 and 79.3 against 79.0 %. The script's lead on thin arms was large on the first 300 people (82 against 70 of 86), where it was found, and small on the new ones (80 against 76 of 89).
- Harder than 15 N: usual 1 of 300 (PPO 2, 1, 5), real 7 (PPO 22).
- No starting posture was found for two people (usual) and one (real); they count as misses for every method.

## How much is the path, how much is going back and pulling again (card 481)

**The path is most of the gain on the usual body, half of it on real US sizes.** `way` has two things the old script has not: PPO's path, and the rule to go 8 cm back and pull again when the cloth has held the hand with more than 8 N for a second. `way|retry=0` drives the same path and never goes back; it only waits while the cloth holds.

Laptop, MuJoCo 4.2.0, 0.005 s, true friction, dry skin, slow-down rule for all. The people are those of the tests above and of card 445 (used before: this explains a result, it is no new test), 300 for each body, good at 10 / 15 N:

| | usual body (594000 to 594299) | real sizes, repaired body (599000 to 599299) |
|---|---|---|
| old script | 70 / 70 % (209, 210) | 33 / 33 % (100, 100) |
| the path alone (`way\|retry=0`) | **88 / 90 %** (263, 269) | **49 / 56 %** (146, 168) |
| path and pulling again (`way`) | 91 / 94 % (273, 281) | 67 / 77 % (201, 230) |

| points, 95 % interval over people (factor 1.96, as in the final analysis) | usual, 10 N | usual, 15 N | real, 10 N | real, 15 N |
|---|---|---|---|---|
| **the path** | **+18.0 (12.9 to 23.1)** | +19.7 (14.6 to 24.7) | +15.3 (9.9 to 20.8) | +22.7 (17.4 to 27.9) |
| **pulling again** | +3.3 (1.3 to 5.4) | +4.0 (1.8 to 6.2) | **+18.3 (13.9 to 22.8)** | +20.7 (15.8 to 25.5) |
| both | +21.3 (16.2 to 26.5) | +23.7 (18.7 to 28.7) | +33.7 (27.6 to 39.8) | +43.3 (37.6 to 49.0) |

- **By the rule fixed on the card** (interval of the path above 0 at 10 N on the usual body, and more than half of the 21 points) the paper may say both: PPO's path improves the script, and most of the gain there is the path.
- **Pulling again loses almost nobody at 10 N:** 0 of 300 people on the usual body and 1 of 300 on real sizes; it helps 10 and 56. For 267 people on the usual body and 156 on real sizes the largest force and the height of the sleeve are the same with and without it.
- **It does not press harder on the whole,** but it can: on real sizes 8 people are over 10 N only with it and 9 only without it; over 15 N 3 only with it, nobody only without it.
- **Where the path helps on the usual body:** the elbow that bends during the pull (17 to 47 of 50) and the arm that hangs low (16 to 34 of 50); on the easy arms both scripts are good already.
- "Path" means the path as it is driven: up to 20 cm/s, waiting while the cloth holds with more than 8 N. The old script is slower. Path and speed are not measured apart.
- Before each body `way` did ten people again and gave its stored rows. No starting posture was found for two people on the usual body; they count as misses for all three.
- Codex (gpt-6.3-astra) counted all of it again from the rows and read the code: `retry=0` switches off the going back and nothing else.

Rows: `results/by_way/path_alone/`, `results/by_way/test_usual.csv`, `results/by_way/straighter/test_real_repaired_body.csv`.

## What this does not say

- That script and PPO are equal: only that the difference on the usual body is within five points.
- That scripts do not need learning: the way came from PPO.
- PPO's step is limited to 6 cm in each direction per 0.1 s; the script has no such limit, but moves at 20 cm/s at most until the turn.
- One simulator, one sleeve, no real robot. Real sizes: three PPO trainings, not more.

## Beside it, practice: when the robot is told the arm further off

100 used people (446000 to 446099), Nano, the same start, only the place the robot is told moves, in a random direction. Good at 10 / 15 N:

| told wrong by | 0 cm | 2 cm (usual) | 4 cm | 6 cm |
|---|---|---|---|---|
| **usual body: new script** | 94 / 96 % | 93 / 94 % | 78 / 80 % | **70 / 72 %** |
| PPO, first training | 91 / 94 % | 93 / 94 % | 79 / 83 % | 40 / 44 % |
| planned posture, on the old path | 76 / 76 % | 73 / 76 % | 55 / 57 % | 32 / 35 % |
| old script | 74 / 74 % | 67 / 69 % | 54 / 55 % | 29 / 32 % |
| **real sizes: new script** | 70 / 80 % | 71 / 79 % | 57 / 63 % | **50 / 54 %** |
| PPO, first training | 84 / 85 % | 79 / 86 % | 63 / 77 % | 35 / 48 % |
| planned posture, on the old path | 34 / 35 % | 35 / 35 % | 27 / 30 % | 15 / 16 % |
| old script | 31 / 31 % | 31 / 31 % | 24 / 27 % | 14 / 15 % |

At 6 cm the new script is ahead of PPO: usual body 35 people better and 5 worse (p < 0.0001), real sizes 29 and 14 at 10 N (p = 0.03), at 15 N not shown. PPO trained with 2 cm only. Rows: `tools/compare/results/by_way/told_wrong_*.csv`, PPO's in `ppo_usual_told_wrong_*.csv` and, for real sizes, in gym PR 140.

## Beside it, practice: other kinds of arms

100 used people (446000 to 446099), laptop, the same people with another arm (`--more arm=...`), good at 10 / 15 N:

| arm | usual body: new script | PPO | planned posture | old script | real sizes: new script | PPO |
|---|---|---|---|---|---|---|
| healthy | 93 / 94 % | 94 / 94 % | 73 / 73 % | 67 / 67 % | 73 / 77 % | 75 / 84 % |
| "weak", a quarter of the strength (no arm gives way here, see below) | 91 / 92 % | 92 / 93 % | 69 / 70 % | 63 / 64 % | 72 / 75 % | 81 / 88 % |
| usual tremor | 92 / 95 % | 93 / 95 % | 76 / 76 % | 72 / 73 % | 64 / 76 % | 71 / 84 % |
| twice the tremor | 83 / 86 % | 80 / 88 % | 71 / 73 % | 66 / 69 % | 62 / 75 % | 66 / 77 % |
| **straighter: half the range in every joint, elbow bent 64° instead of 75 to 105°** | **58 / 84 %** | **69 / 74 %** | 83 / 84 % | **85 / 85 %** | 50 / 79 % | 59 / 59 % |

**Straighter arms turn the order round:** the new script and PPO lose 35 and 25 points at 10 N on the usual body, the old script gains 18 (each p <= 0.001). The new script then presses 10 to 13.5 N with the cloth on the way up the upper arm, mostly with the sleeve on in the end: its last points were found at elbows bent by about 90°. A version whose points turn with the upper arm is tried on card 445.

**The arm in this scene never gives way.** Its motors hold the pose: under up to 13 N the wrist moves 0.00 cm, also with a quarter of the strength (8 people of each kind); only people with tremor and those who bend the elbow by plan move. So the row for weak arms says nothing about weak people, and "limited movement" is only another posture. Rows: `tools/compare/results/by_way/arms/`.

Again: `ASSISTIVE_FRICTION=true python -m tools.compare.run --task "sleeve on" --step 0.005 --people 594000-594299 --methods "way;script|on=0|sway=0|slow=0.03;posture=plan;rl=tools/compare/policies/sleeve_on_ppo0.npz|slow=0.03" --out rows.csv`, for real sizes with `ASSISTIVE_BODY=real` and `--sizes real`. Rows: `tools/compare/results/by_way/` and `tools/compare/results/by_size/`.

Checked by Codex (gpt-6.3-astra): script and plan before the test (two mistakes in the going back and the side of the arm, repaired before), all 3,000 rows after it: no wrong number, claim narrowed to "within five points".

Signed: Claude (Anthropic), on Naveen's laptop

## Straighter arms: the points turn with the upper arm (card 445)

`way|turns=2|straighter=1`: where the elbow is bent less than 90 degrees, the last three points of the path turn with the person's upper arm. Nothing changes for other elbows. Chosen on people used before by a rule posted before.

"Straighter arms" is the simulator's limited movement (`limits=0.5`): every joint of the arm has half its range, and the elbow therefore rests at 64 instead of 75 to 105 degrees. It is not a test of the elbow alone.

**One test, 300 new people (599000 to 599299), usual body, laptop, 0.005 s, true friction,** good at 10 N / 15 N:

| | straighter arms (elbow 64 degrees) | usual mix |
|---|---:|---:|
| `way` as it is | 61 / 87 % (184, 260) | 93 / 94 % (278, 282) |
| **with the new path** | **91 / 91 %** (273, 273) | 93 / 94 % (280, 282) |
| PPO, first training | 72 / 77 % (215, 232) | 94 / 95 % (281, 285) |
| old script + rule | 83 / 83 % (249, 249) | not run |

- Straighter arms at 10 N: 89 people better, 0 worse (p < 0.0001). Usual mix: +0.7 points, 95 % interval -1.0 to +2.3. The three marks for the usual body, fixed beforehand, are met.
- On the usual body the three marks were judged first; the fourth, real US sizes, had to wait for the repaired body.

**Real US sizes on the repaired body, the same 300 people, once, laptop,** good at 10 N / 15 N:

| | all 300 | arm under 34 cm (168) | 34 to 38 cm (72) | 38 cm and more (60) |
|---|---:|---:|---:|---:|
| `way` as it is | 67 / 77 % (201, 230) | 137, 143 | 45, 57 | 19, 30 |
| **with the new path** | **69 / 77 %** (206, 231) | 137, 143 | 48, 59 | 21, 29 |
| PPO, first training, learned on the body before the repair | 79 / 89 % (236, 268) | 142, 151 | 59, 68 | 35, 49 |

- **The fourth mark is met:** at 10 N the new path is +1.7 points from `way`, 95 % interval -0.1 to +3.4 (6 people better, 1 worse); it had to stay above -5. This says "not more than five points behind", not "better" and not "the same".
- **PPO stays ahead on real sizes:** +10.0 points on the new path at 10 N (+4.1 to +15.9), +12.3 at 15 N (+7.1 to +17.6). No mark. On most of the people that the script loses the sleeve is not up (65 of 300, PPO 24).
- Over 15 N: `way` 8, new path 9, PPO 14 people.
- **The body** (card 453, `ASSISTIVE_CHEST=measured`; from the records on the cards 445 and 453, not from these rows): before the repair about half of the people of real sizes started with the upper arm pressed into their own trunk with over 50 N; on 40 starts checked after it, nobody. The test was run from branch `card-453-sleeves`, commit fdd88cd, which joins this branch with that body; every row says `real, measured chest`. The first try on the body before the repair was stopped after 258 of 900 runs, before anybody looked at them, and is not counted.
- **All other rates for real sizes in this file are from the body before the repair** and are not to be mixed with this table.
- All four marks are met. **Naveen decided on 25 December that this path replaces `way` in the plan of the final test** (`tools/compare/final_plan.json`, still a draft; nothing of that test has been run). On 26 December `way, by the elbow` replaced it there (card 467, `SWITCH_RESULTS.md`). The networks of the cards 444 and 393 copied `way` without it.
- Recounted by Codex (gpt-6.3-astra) from the rows: holds.

Rows: `tools/compare/results/by_way/straighter/test_*.csv`; the practice before it in the same folder.
