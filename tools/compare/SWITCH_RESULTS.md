# Sleeve on: one script that chooses its numbers by the elbow (hub card 467)

**In short.** `way, by the elbow` puts the sleeve on moist arms for 88 % of 300 new people at no more than 10 N, the script of the draft plan for 62 %. On dry skin it is one point behind (93 and 94 %), within the five points allowed; on real US sizes it is ahead (80 and 67 %). **All three marks are met.** On real US sizes PPO stays ahead of both (88 %).

**The hardest case, real US sizes with moist skin, tested later on 300 other new people:** by the elbow 52 %, the script before it 18 %, PPO 56 % at 10 N (56, 20 and 74 % at 15 N). A large gain, but no method serves more than 56 % at 10 N, and on arms of 38 cm or more our script has none of 59 within 10 N.

Simulation, MuJoCo 4.2.0, physics step 0.005 s, true friction, `onboard`. Five robots, six postures and arm sizes, the arm told 2 cm wrong, everything with the slow-down rule (3 cm).

- **Problem before.** We had two scripts, and neither served everybody (card 462, 100 used people). The plan's script (`way|turns=2|straighter=1`) is made for straighter arms and loses the sleeve on moist skin. Duet's numbers for both skins (`way, both skins`, card 432) hold on moist skin and fail on straighter arms.
- **What changed.** When the sleeve is over the hand (or the time for that is over) and the way up the arm begins, the robot looks once at the bend of the elbow: under 77 degrees it takes the plan's script, otherwise Duet's numbers. Nothing between the two, no number tuned. 77 lies half way between the straighter arms (64) and most of the usual ones (90): two postures of our simulator that we knew. The choice reads neither the skin nor any result.
- **Check before the test** (Nano, 25 used people in four cases, `results/by_elbow/used_*.csv`): each of the 100 rows is, but for name and running time, the row of one of the two scripts in `results/one_script/`.

## The test, once: 300 new people (604000 to 604299), the same in all three cases

Good at 10 N / 15 N:

| | script of the plan | **by the elbow** | PPO, first training |
|---|---:|---:|---:|
| usual body, moist skin (friction 0.65) | 62.0 / 63.0 % (186, 189) | **88.3 / 88.7 %** (265, 266) | 72.7 / 82.3 % (218, 247) |
| usual body, dry skin | 94.3 / 95.0 % (283, 285) | **93.3 / 94.7 %** (280, 284) | 94.0 / 94.7 % (282, 284) |
| real US sizes, dry skin, repaired body | 67.3 / 78.3 % (202, 235) | **79.7 / 87.3 %** (239, 262) | 88.3 / 93.3 % (265, 280) |

On real US sizes PPO is the network taught on that body (card 417), on the usual body the one taught on the usual body.

**The marks,** fixed on card 467 before anybody was opened: by the elbow against the script of the plan at 10 N, points, 95 % interval over people:

| | difference | needed | |
|---|---:|---|---|
| 1 (judged): usual body, moist skin | +26.3 (+21.2 to +31.4) | whole interval above 0 | **met** |
| 2: usual body, dry skin | -1.0 (-2.7 to +0.7) | whole interval above -5 | **met** |
| 3: real US sizes, dry skin | +12.3 (+8.0 to +16.7) | whole interval above -5 | **met** |

Beside them, without a verdict:

| by the elbow against | at 10 N | at 15 N |
|---|---:|---:|
| script of the plan, moist skin | see above | +25.7 (+20.6 to +30.7) |
| script of the plan, dry skin | see above | -0.3 (-2.1 to +1.4) |
| script of the plan, real US sizes | see above | +9.0 (+5.0 to +13.0) |
| PPO, moist skin | +15.7 (+10.0 to +21.3) | +6.3 (+1.6 to +11.1) |
| PPO, dry skin | -0.7 (-3.6 to +2.3) | 0.0 (-2.6 to +2.6) |
| PPO, real US sizes | -8.7 (-14.0 to -3.3) | -6.0 (-10.2 to -1.8) |

## What went wrong in the misses

| | | sleeve not up | up, 10 to 15 N | up, over 15 N | over 15 N at all | largest force |
|---|---|---:|---:|---:|---:|---:|
| moist | script of the plan | 110 | 3 | 1 | 3 | 56 N |
| | **by the elbow** | 32 | 1 | 2 | 3 | 34 N |
| | PPO | 50 | 29 | 3 | 4 | 23 N |
| dry | script of the plan | 13 | 2 | 2 | 2 | 49 N |
| | **by the elbow** | 15 | 4 | 1 | 1 | 29 N |
| | PPO | 13 | 2 | 3 | 3 | 20 N |
| real sizes | script of the plan | 63 | 33 | 2 | 7 | 66 N |
| | **by the elbow** | 36 | 23 | 2 | 4 | 66 N |
| | PPO | 17 | 15 | 3 | 7 | 54 N |

The largest forces of the new script (34, 29 and 66 N) come mostly from the Panda's own arm on two raised arms; the cloth pressed with at most 7 N there. The elbow is bent little there, so the script of the plan runs and gives the same force.

## Where the gain comes from (looked at afterwards), good at 10 N of 50 people each

| | moist: plan | moist: by the elbow | real sizes: plan | real sizes: by the elbow |
|---|---:|---:|---:|---:|
| arm hangs low, elbow bent (`posture-`) | **4** | **41** | **17** | **40** |
| scene `large` (thick arm on the usual body only) | 28 | 47 | 38 | 39 |
| usual (`nominal`) | 43 | 50 | 33 | 38 |
| elbow bends in between | 32 | 44 | 33 | 40 |
| scene `small` (thin arm on the usual body only) | 42 | 46 | 38 | 39 |
| arm raised (`posture+`) | 37 | 37 | 43 | 43 |

- About half of the gain on moist skin (37 of 79 people) and 23 of the 37 on real sizes come from the low, bent arm.
- On the raised arm the choice always falls on the script of the plan, so nothing changes there.
- By the real thickness of the upper arm (real sizes): under 30 cm 54 and 55 of 64, 30 to 34 cm 75 and 89 of 97, 34 to 38 cm 55 and 72 of 87, **38 cm and more 18 and 23 of 52, PPO 48.** Very thick arms stay the weak place of the script.

## Real US sizes with moist skin: one more test, 300 other new people (606000 to 606299)

It was the weakest case for every method in practice (card 462). Fixed on card 467 before anybody was opened: three differences with their intervals, no mark. Nano, once, everything else as above; the skin has friction 0.65. PPO is the first network taught on the repaired body, and it learned on dry skin only.

| | 10 N | 15 N | sleeve not up | up, 10 to 15 N | up, over 15 N | over 15 N at all | largest force |
|---|---:|---:|---:|---:|---:|---:|---:|
| script before it (`way\|turns=2\|straighter=1`) | 17.7 % (53) | 20.0 % (60) | 238 | 7 | 2 | 16 | 82 N |
| **by the elbow** | **52.0 % (156)** | **56.0 % (168)** | 126 | 12 | 6 | 20 | 82 N |
| PPO, first training | 56.0 % (168) | 74.3 % (223) | 47 | 55 | 30 | 48 | 117 N |

| difference in points, 95 % interval over people | at 10 N | at 15 N |
|---|---:|---:|
| by the elbow against the script before it | **+34.3 (+28.9 to +39.8)**, 104 better, 1 worse | +36.0 (+30.6 to +41.4) |
| by the elbow against PPO | -4.0 (-11.0 to +3.0), 51 better, 63 worse | **-18.3 (-25.0 to -11.6)** |
| PPO against the script before it | +38.3 (+31.8 to +44.9) | +54.3 (+48.0 to +60.6) |

- **They fail in different ways.** Our script leaves the sleeve down (126 of its 144 misses). PPO gets it up and presses: 85 of its 132 misses. So at 10 N no difference between the two is shown, and at 15 N PPO is clearly ahead.
- **By the real thickness of the upper arm,** good at 10 N (looked at afterwards):

| | under 30 cm | 30 to 34 cm | 34 to 38 cm | 38 cm and more |
|---|---:|---:|---:|---:|
| script before it | 38 of 75 | 11 of 93 | 4 of 73 | 0 of 59 |
| by the elbow | **62 of 75** | **65 of 93** | 29 of 73 | **0 of 59** |
| PPO | 50 of 75 | 55 of 93 | **45 of 73** | **18 of 59** |

- **Thin arms our script, thick arms PPO.** With moist skin the script has more good runs under 34 cm. From 38 cm on it has none at 10 N and 1 of 59 at 15 N, PPO 18 and 36.
- The low, bent arm gains again (0 to 19 of 50), but the raised arm (19 and 19) does not, because there the choice is the script before it.
- Not to be set against the dry rates above as a price of moist skin: other people and another computer.

## If the bend of the elbow is told wrong (worked out, no new runs)

On 100 used people both scripts have a row for each person (`results/one_script/`, Nano). With an error in the angle the switch sometimes takes the other script, so its rate follows from the two rows and the bend of that elbow (`results/by_elbow/used_bends.csv`). Good at 10 N, error with the given standard deviation:

| | right angle | 5 degrees | 10 degrees | 20 degrees | always the script of the plan |
|---|---:|---:|---:|---:|---:|
| usual body, moist | 90 % | 90 % | 88 % | 85 % | 61 % |
| usual body, dry | 95 % | 95 % | 95 % | 95 % | 94 % |
| real sizes, dry | 84 % | 83 % | 83 % | 81 % | 70 % |
| straighter arms, dry | 86 % | 86 % | 85 % | 83 % | 86 % |

So the choice forgives errors of about 10 degrees. This counts only the wrong choice; a hand that follows a wrongly told arm is another matter.

## What this does not say

- **Not a new method.** It joins two scripts that were there: Duet's numbers of card 432, and the path of card 445, which goes back to a path found by PPO. The choice only keeps each where it works.
- **Straighter arms are not in this test.** There the switch is the plan's script itself, with its own test on 300 people (`WAY_RESULTS.md`, card 445). With moist skin added: 81 % of 100 used people at 10 N, the numbers for both skins 40 %, PPO 44 % (practice, Nano).
- **Real sizes with moist skin have their own test above, on other people and another computer.** Whether a choice by the thickness of the arm would help there is not tried.
- **The robot knew the bend of the elbow exactly.** The arm is told 2 cm wrong, but shoulder, elbow and wrist by the same shift, so the angle stays right. What an error would cost is worked out below, not run.
- The networks for copying and Diffusion Policy in sleeve on learned from `way` before both changes, not from this script.

**Naveen decided on 26 December that this script replaces `way|turns=2|straighter=1` in the plan of the final test** (`tools/compare/final_plan.json`, still a draft; nothing of that test has been run). "Script of the plan" on this page is the one before that decision.

Rows: `results/by_elbow/test_*.csv` (`test_real_moist.csv` is the later test, code 1cee71b), the check and the practice before it `results/by_elbow/used_*.csv`. Code of the test: 7911bbe.

The later test on real sizes with moist skin was recounted by Codex too: every number holds, two sentences were made weaker.

Again: `ASSISTIVE_FRICTION=true python -m tools.compare.run --step 0.005 --task "sleeve on" --people 604000-604299 --methods "way|turns=2|straighter=1;way, by the elbow;rl=tools/compare/policies/sleeve_on_ppo0.npz|slow=0.03" --out rows.csv`, moist skin with `--more friction=0.65`, real sizes with `ASSISTIVE_BODY=real`, `--sizes real` and `sleeve_on_repaired_body_ppo0.npz`.

Recounted by Codex (gpt-6.3-astra) from the rows: every number holds; its changes to the text are in.

Signed: Claude (Anthropic), on Naveen's laptop
