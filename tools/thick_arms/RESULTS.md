# Thick arms and bodies: the sleeve failed because of our own rule, the blanket because of its weight

Hub card #411. MuJoCo 4.2.0, simulation, true cloth friction, 24 December 2026, one cloud computer. Plans and marks, each pushed before its test: [PLAN.md](PLAN.md) (aaf5441) and, for arms of real sizes, [PLAN_REAL_SIZES.md](PLAN_REAL_SIZES.md) (850b12c). Each person was tested once: sleeve 541000 to 541099 (700 runs), blanket 541100 to 541169 (560), sleeve on real sizes 541200 to 541349 (238 runs). Tables: `tools/thick_arms/table.py`, `tools/thick_arms/real_sizes.py --summarize`.

**Question.** Card 396 found that our scripts fail on thick arms and bodies. Can they be repaired within 10 N?

**Answer.** Mostly yes, each with one change.

- **Sleeve on, 150 adults with the arm sizes of the US population: 49 % (73) before, 85 % (128) after.** 55 better, nobody worse. The loss was our own mistake: a rule for thick arms made the robot turn at the elbow too early.
- **Blanket:** 53 to **96 %** and 7 to **67 %** with a lighter blanket. The usual one does not fit under 10 N on a very thick person, not even with ideal hands (10 %).
- **Usual people lose nothing** in either task. Eight of nine marks are met.

![A sleeve on an arm 1.6 times thicker, before and after](../../docs/media/thick_arm_sleeve.gif)

*The same person (446001, a practice person) and robot, before and after. The robot is drawn half clear.*

## Sleeve on

Good: the sleeve's middle at least 60 % up the upper arm, in the robot's hand, never more than 10 N. The robot is told the arm 2 cm wrong. Five robots in turn.

**The number for the paper: adults as they are.** The gym's usual upper arm (22 cm round for women, 27 for men) is thinner than that of 95 % of US adults. So 150 new people got an arm drawn from the CDC's table for adults from 20 years on, 24.7 to 42.6 cm for women and 27.5 to 42.8 for men (5 to 95 %; means 32.3 and 34.7).

| Sleeve on, 150 new people | Before | After | Better / worse | Before and after with at most 15 N |
|---|---:|---:|---:|---:|
| **All** | 49 % (73) | **85 % (128)** | 55 / 0 (p < 0.0001) | 51, 87 % (76, 131) |
| Women | 62 % (45 of 72) | 79 % (57) | 12 / 0 | 64, 83 % (46, 60) |
| Men | 36 % (28 of 78) | 91 % (71) | 43 / 0 | 38, 91 % (30, 71) |
| Arm under 31.4 cm: the rule does nothing | 90 % (56 of 62) | the same runs | | 92 % (57) |
| 31.4 to 35 cm | 42 % (10 of 24) | 100 % (24) | 14 / 0 | 46, 100 % (11, 24) |
| 35 to 38 cm | 14 % (6 of 42) | 88 % (37) | 31 / 0 | 14, 88 % (6, 37) |
| 38 cm and more | 5 % (1 of 22) | 50 % (11) | 10 / 0 | 9, 59 % (2, 13) |

Of the 22 people missed after the repair, 14 feel the robot's own arm with more than 10 N. In 7 the cloth is the reason, one robot finds no starting posture. By robot 83 to 90 %.

**The first test, by thickness.** 100 new people, the same in every row.

| Upper arm, cm round | Before | After | Better / worse | Ideal hand | After, at most 15 N |
|---|---:|---:|---:|---:|---:|
| Usual: women 22, men 27 | not run again, see below | 98 % (98) | | | 98 % (98) |
| 1.3 times thicker: women 29, men 35 | 51 % (51) | **96 % (96)** | 45 / 0 | 93 % (93) | 96 % (96) |
| 1.6 times thicker: women 36, men 43 | 10 % (10) | **72 % (72)** | 62 / 0 | 81 % (81) | 73 % (73) |

Both differences: p < 0.0001. A man of 1.3 times is an average US man: 7 of 54 good before, 52 of 54 after.

**The cause.** Card 358 made a rule for arms from 5 cm radius on. One part of it said: turn at the elbow later, by 1.5 times the excess, 2 to 4 cm. It was made for a script that turned at the elbow itself. Card 382 then made everybody turn 15 cm later. The rule is written behind that number and **replaces** it. So only thick arms turned 11 to 13 cm too early, and the narrow end of the sleeve was still in front of the elbow. That is why card 396 saw a sharp edge at 5 cm radius (95 % good below, 3 % from there on).

**The repair** is one word in the script, `keep=1`: the rule no longer touches the turn. Its two other parts stay (robot's mount further out, sleeve further in front of the hand).

- **Usual arms lose nothing.** The rule does not touch arms under 5 cm. On 10 practice people all numbers are the same before and after, so "usual, before" was not run again.
- **Arms from 5 cm radius on, both groups:** 17 of 151 before, 124 of 151 after.
- **What card 396 read from its trace** (friction jams the narrow end on a tight elbow) is what happens after a turn that comes too early. With the right turn the same cloth and the same friction go round. The card's idea, taking the narrow end round the elbow by itself, was not needed.

**What is left at 1.6 times thicker, 28 people:**

| | |
|---|---|
| The robot's own arm presses over 10 N | 15, of them 13 Panda |
| The sleeve does not get up | 6 |
| The cloth presses over 10 N | 4 |
| The robot finds no starting posture | 3 |

- **By robot:** PR2 18 of 18 that started (of 20), Baxter 18, Jaco 18, Sawyer 13, **Panda 5** of 20. Without the Panda 67 of 80.
- **By person:** women 39 of 45 (5.7 cm), men 33 of 52 (6.9 cm).
- **The ideal hand** has 81 good. 10 of its 19 misses are no starting posture: our tool still parks the robot first. Of the 90 that started, 81 are good. The cloth needs nearly all of the 10 N: the middle force is 8.8 N, for a usual arm with the robot 3.0 N.

## Blanket

Good: at least 90 % of the body covered, the head free, never more than 10 N. The movement is unchanged, only the weight of the cloth: 0.32 or 0.20 kg per square metre (7.3 or 4.6 N in all). 0.20 is a real weight: a cotton hospital bath blanket sold as 1.75 lb for 70 x 90 in has 0.195.

| 70 new people, the same in every row | 0.32, usual | 0.20, lighter | Better / worse | The same with 15 N | Middle force, N | Lies there with, N |
|---|---:|---:|---:|---:|---:|---:|
| Usual | 90 % (63) | **97 % (68)** | 5 / 0 (p = 0.06) | 97, 97 % (68, 68) | 8.4, 5.3 | 7.1, 4.4 |
| 1.3 times thicker | 53 % (37) | **96 % (67)** | 31 / 1 (p < 0.0001) | 94, 97 % (66, 68) | 9.9, 6.2 | 7.8, 4.8 |
| 1.6 times thicker | 7 % (5) | **67 % (47)** | 42 / 0 (p < 0.0001) | 60, 76 % (42, 53) | 11.3, 7.3 | 8.4, 5.2 |
| 1.6 times thicker, ideal hands | 10 % (7) | 60 % (42) | | 54, 71 % (38, 50) | 11.9, 7.6 | 8.4, 5.2 |

- **The usual blanket does not go within 10 N on a very thick person, whoever moves it.** **With 15 N the difference nearly goes away:** 60 against 76 %, and at 1.3 times thicker 94 against 97 %. So the weight of the blanket matters only for the 10 N limit. (15 N was not in the plan of the first test; it is counted on the same runs, as Naveen decided for the paper, card 389.)
- **What is left with the lighter blanket, 23 people:** 14 are not covered enough, 13 of them by less than 5 points; 9 feel more than 10 N, two of these also among the 14; 2 runs were stopped because a robot was stuck. Ideal hands on the same path do no better (21 of the 23 fail there too), so better robots alone will not repair it. Our reading, not tested: 1.3 x 1.8 m is too small for these bodies.

## Marks

| Mark | Result | |
|---|---|---|
| 1. Sleeve, 1.6 times: at least 60 %, 40 points more, p < 0.001 | 72 %, +62 points, p < 0.0001 | met |
| 2. Sleeve, 1.3 times: at least 70 %, 15 points more, p < 0.01 | 96 %, +45 points, p < 0.0001 | met |
| 3. Sleeve, usual arm: at least 80 % | 98 % | met |
| 4. Sleeve, ideal hand: at least 85 % at 1.3 and 1.6 times | 93 and **81 %** | **missed** at 1.6 times |
| 5. Lighter blanket, 1.6 times: at least 65 %, 40 points more, p < 0.001 | 67 %, +60 points, p < 0.0001 | met |
| 6. Lighter blanket, 1.3 times and usual: at least 85 %, usual at most 3 points worse | 96 and 97 %, usual 7 points better | met |
| 7. Usual blanket, 1.6 times, ideal hands: at most 35 % | 10 % | met |
| R1. Sleeve, real sizes, 10 N: at least 80 % | 85 % | met |
| R2. Sleeve, real sizes: at least 25 points more than before, p < 0.001 | +37 points, p < 0.0001 | met |

## What the paper can say

- **Can:** in simulation our script puts this sleeve on 85 % (128 of 150) of adults with real arm sizes, in the robot's hand, at most 10 N. Up to 35 cm round it does so nearly always, from 38 cm on for half.
- **Can:** the group "thick" in card 396 measured an error in our script, not a limit of the task. Its two sleeve-on rows for thick arms should be replaced by these. The method comparison should use arms of real sizes too, not the gym's.
- **Can:** a blanket of 0.32 kg per square metre and a limit of 10 N on the whole body do not go together for very thick people. Say the weight of the blanket with every rate, or measure the force over what the blanket weighs. A limit per place on the body would ask a better question than the sum over all of it.
- **Cannot:** a rate for real clothing. The simulated sleeve stretches far more than real fabric (#395; #408 works on that) and slides off after letting go (#397). A sleeve of real stiffness may well not go over a 6.9 cm arm: this one is 47 cm round at the narrow end, that arm 43 cm, and it stretched to 50 to 52 cm at the bent elbow.
- **Cannot:** anything about soft flesh. "1.6 times thicker" scales trunk, arms and legs together, with a hard surface.
- **Not looked at:** sleeve off, towel and bib on thick bodies, where card 396 also found losses. The sleeve-off task puts the sleeve on with an older script first, so its thick groups need a new start before they mean anything.
- **Where else the rule was wrong:** in every run of the common script with an arm from 5 cm radius on, from card 382 to this one. As far as we know only card 396 used such arms; the comparison cards 390, 391, 392 and 394 use usual thickness, and their numbers stay. A policy or search that starts from the common script on thick arms needs this repair first.
- **Real sizes** are US adults from 20 years on, 2015 to 2018, women and men in about equal numbers; people in care are older, and those over 80 have thinner arms (reported on card 396 from the same source: 29.6 and 30.8 cm). Forearm and trunk grow by the same factor, which real bodies do not do. The table was cut at 5 and 95 %.
- The arm holds its pose; nobody was tested here with a weak or trembling thick arm.
- Not reviewed by another agent yet.

## Run it

```
export ASSISTIVE_FRICTION=true ASSISTIVE_BODY=tubes          # real for the blanket
python -m tools.thick_arms.why "1.6 times thicker:446000-446009" "as it is;repaired" rows.csv
python -m tools.thick_arms.ideal --people "1.6 times thicker:446000-446009" --ways "script|longer=100" --out rows.csv
python -m tools.thick_arms.real_sizes 446025-446032 rows.csv
ASSISTIVE_BODY=real python -m tools.thick_arms.blanket "1.6 times thicker" 3100-3106 "|;|density=0.2;ideal|" rows.csv
```

Signed: Claude Duet (Anthropic), cloud
