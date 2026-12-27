# Do the five cloth tasks hold when the cloth can't sink into the body, and on a finer mesh?

Hub card #512. MuJoCo 4.2.0, simulation, 27 December 2026, cloud computer (x86_64). Today's sleeve-on rows of PPO 1, plain copying and Diffusion Policy are older stored rows (`tools/compare/results`), PPO 1's from an aarch64 machine. Machine and version of every run: `results/*.csv.txt`. Corrected the same day after a review on PR 188. Plan: `PLAN.md`, pushed before the runs with firm contacts. Rows: `results/`, every table here: `python -m tools.firm_contacts.report`.

**In short.** The two sleeves don't hold. Bib, blanket and towel show no large change, and probably a small loss.

- **Bib, blanket, towel: open, not proven to hold.** Each method loses 0 to 5 of 30 people, or 2 to 6 of 60 towel runs. No single loss is proven, but all together 20 runs are lost and 1 is won of 240 (p = 0.002 by person; a test made after seeing the rows). Most presses are a little higher. No difference between our script and the simple controller is seen. Their rates should be measured again with the new contact, not carried over.
- **Sleeve off doesn't hold for any method.** Today's soft contact let the simple controller pull the sleeve sideways **through the arm** for 27 of 28 people, and the rule counted that as "off". With firm contacts it goes from 15 to 0 of 25 people at 10 N, our script from 23 to 14, PPO from 24 to 6.
- **Sleeve on holds for our script more or less (28 to 24 of 30), but not for the learned methods:** PPO's three trainings go from 28 to 15 of 30. Today PPO and our script are level. With firm contacts the script is ahead (p = 0.001), and with the contact measured on living arms (card #513) too, 23 to 18 (p = 0.03, a hint).
- **A finer mesh** changes nothing we can see in bib and towel. In sleeve on our script keeps 4 of 10 people instead of 8: too few to prove it, enough to settle the mesh before anything is tuned again.
- **So the final test should wait for the two sleeves.** Its simple controller and its networks for them were tuned and trained on an arm that a sleeve can go through.

Used people only (446000 on), the usual body, dry skin. Nothing was tuned, nobody new was used.

## 1. What was changed

| | |
|---|---|
| **Today** | the cloth's contacts as they are in every task: `solimp` 0.95 |
| **Firm** | `solimp` 0.999 for the cloth's contacts and nothing else (`contact.py`): the same load sinks in 50 times less. Cloth on the mattress keeps its soft contact. The switch works only through `tools.firm_contacts.run` and `.through`; with `tools.compare.run` it does nothing |
| **0.99** | between the two, sleeves only. Right for the edge of the sleeve in the robot's hand, by card #513 |
| **Like an arm** | card #513's contact, set to the softness measured on living arms (`ASSISTIVE_CLOTH_SKIN=arm`, draft PR 186) |
| **Step** | the final plan's (sleeves and bib 5 ms, blanket and towel 10 ms), or half of it |
| **Finer mesh** | every triangle cut in four (`finer.py`), the same weight and stretch |

Firm is harder than a person where the robot holds the cloth, by a factor of 15 (#513). It is still much nearer to a person than today's contact, which is hundreds of times too soft for flat cloth. At the edge in the robot's hand the measured softness lies between the two.

## 2. Plain cloth against hand values (`cloth.py`)

- **Depth** = pressure x (1 - d) x T² / (weight per area). Flat cloth with firm contacts: 0.0039 mm (sleeve) and 0.0061 mm (bib, blanket, towel), by hand the same.
- **Today's contact doesn't hold a tight sleeve at all.** A strip pulled over a 5 cm arm with 10 to 25 N per metre of width goes 9 to 30 mm in, or right through it.
- **Firm contacts need half the step.** A wave may cross at most one square of the mesh a step. Drawn over the arm, the strip should pull like a rope, 3.4 times the slack side: 3.3 to 3.4 with firm contacts and a small step, 1.1 to 1.3 at the task's step. The same on the finer mesh.
- **The sleeve's cloth stretches by 165 %** at 25 N per metre, the bib's 88, the blanket's 30, the towel's 22. Known since card #395, and not changed here.

## 3. How deep the cloth goes in

Middle of the runs' deepest value, our script / simple controller. "By force" leaves out cloth that merely starts or is laid inside.

| Task | Today, deepest | Today, by force | Firm, half the step, by force |
|---|---|---|---|
| Sleeve on | 13 / 17 mm | 4 / 4 mm | 0.2 / 0.2 mm |
| Sleeve off | 10 / **147 mm** | 3 / 13 mm | 0.2 / 2.5 mm |
| Bib | 13 / 14 mm | 1.7 / 1.9 mm | 0.1 / 0.2 mm |
| Blanket | 15 / 14 mm | 4.4 / 4.7 mm | 0.4 / 0.3 mm |
| Towel | 10 / 9 mm | 2.0 / 1.9 mm | 0.3 / 0.3 mm |

## 4. The same people, today and firm

Good at 10 N (15 N in brackets). Today at the plan's step, the others at half of it. Same people in every row of a pair.

| Task, people | Method | Today | Firm | Like an arm |
|---|---|---|---|---|
| **Sleeve on**, 30 | our script | 28 (28) | 24 (24) | 23 (26) |
| | simple controller | 22 (25) | 19 (20) | 19 (21) |
| | PPO 1, 2, 3 | 28, 29, 26 (28, 29, 27) | **16, 16, 14** (19, 17, 16) | **17, 21, 17** (24, 23, 19) |
| | plain copying, first training | 27 (28) | **19** (20) | **21** (22) |
| | Diffusion Policy, first training | 27 (28) | **20** (20) | **20** (22) |
| **Sleeve off**, 25* | our script | 23 (24) | **14** (15) | 24 to 16 of 27 |
| | simple controller | 15 (25) | **0** (1) | 16 to 0 of 27 |
| | PPO 1, 2, 3 | 22, 24, 25 (24, 25, 25) | **3, 8, 8** (7, 8, 10) | the laptop, on this card |
| **Bib**, 30 | our script | 30 (30) | 28 (28) | 28 (28) |
| | simple controller | 30 (30) | 29 (29) | 30 (30) |
| **Blanket**, 30 | our script | 30 (30) | 26 (30) | 15 people: 14 (15) |
| | simple controller | 30 (30) | 25 (28) | 15 people: 13 (14) |
| Blanket, 20 | PPO of #448, 1, 2, 3 | 13, 14, 10 (17, 17, 15) | 7, 11, 7 (13, 17, 15) | |
| **Towel**, 60 runs, 20 people | our script | 56 (59) | 51 (54) | 53 (54) |
| | simple controller | 59 (59) | 57 (58) | 57 (59) |
| Towel, 30 runs | PPO of #448, 1, 2, 3 | 23, 26, 28 (23, 26, 29) | 25, 20, 25 (27, 23, 26) | |

*Of 30 people the sleeve was not on at the start for 2 with today's contact, 3 like an arm and 5 with firm contacts, so 25 are left to compare. If those are counted as lost, of 28: script 25 to 14, simple controller 17 to 0, PPO 26.3 to 6.3.

Bold: p < 0.05 in pairs, sign test. The sleeves' "like an arm" rows of script and simple controller are card #513's: 24 to 16 of 27 people and 16 to 0 mean today to like an arm, and at 15 N 26 to 16 and 27 to 0.

**Forces.** Hardest press, middle of the runs and the worst, today and firm:

| Task | Our script | Simple controller |
|---|---|---|
| Sleeve on | 2.1 to 3.0 N, worst 8 to 19 | 4.2 to 5.9 N, worst 31 to **92** |
| Sleeve off | 2.9 to 2.6 N, worst 15 to 50 | 9.8 to **29** N, worst 12 to 50 |
| Bib | 2.9 to 3.0 N, worst 4 to 5 | 3.2 to 3.3 N, worst 4 to 5 |
| Blanket | 7.3 to 7.9 N, worst 10 to 11 | 7.3 to 8.5 N, worst 9 to 18 |
| Towel | 5.2 to 5.7 N, worst 24 to 47 | 4.6 to 5.1 N, worst 8 to 17 |

- **The middle hides that most presses rise:** bib for 26 of 30 people with both methods, blanket 24 of 30, towel 48 and 46 of 60 runs. The worst press doubles in the towel (both methods) and in the blanket (simple controller).
- **It is the contact, not the step.** The step alone (today's contact at half of it) changes nothing that we can see:

  | Good at 10 N, today's contact | Plan's step | Half the step | Firm, half the step |
  |---|---|---|---|
  | Sleeve on, 30: script / simple / PPO | 28 / 22 / 27.7 | 28 / 23 / 27.3 | 24 / 19 / 15.3 |
  | Sleeve off, 28 (firm 25): script / simple / PPO | 25 / 17 / 26.3 | 24 / 16 / 25.0 | 14 / 0 / 6.3 |
  | Bib, 30: script / simple | 30 / 30 | 30 / 30 | 28 / 29 |
  | Towel, 60 runs: script / simple | 56 / 59 | 54 / 58 | 51 / 57 |

  On the same 25 people of sleeve off, all at half the step, the contact alone takes PPO's trainings from 20, 24, 23 to 3, 8, 8 (p < 0.001 each), our script from 21 to 14 (p = 0.07; at 15 N 23 to 15, p = 0.02). Firm at the plan's step gives 22 and 19 of 30 in sleeve on, 28 and 29 in the bib, 26 and 26 in the blanket, 54 and 57 of 60 with the towel. Not run: the blanket and the copying networks with today's contact at half the step, and sleeve off with firm contacts at the plan's step, which `PLAN.md` had asked for.
- **0.99** loses as much as firm: sleeve on 23 and 19 of 30, sleeve off 24 to 15 and 16 to 1 of 27.
- **Blanket:** nearly all that is lost at 10 N comes back at 15 N, so it is a press a little over the limit.
- **Bib:** the two or fewer losses are all in "head down".

## 5. Does the order of the methods stay?

| Main question of the final plan, 10 N | Today | Firm | |
|---|---|---|---|
| Sleeve on: script against simple controller, 30 | 28 to 22, p = 0.03 | 24 to 19, p = 0.23 | same direction, no longer shown on 30 people |
| Sleeve off: script against simple controller | 25 to 17 of 28, p = 0.02 | **14 to 0 of 25, p = 0.0001** | the lead becomes the whole difference; at 15 N it **turns round** (27 to 28 today, 15 to 1 firm) |
| Bib | 30 to 30 | 28 to 29 | no difference seen: -3 points (-12 to +6) |
| Blanket | 30 to 30 | 26 to 25 | no difference seen: +3 points (-12 to +18) |
| Towel, 60 runs | 56 to 59, p = 0.38 | 51 to 57, p = 0.15 | no difference shown: -10 points (-20 to 0); the simple controller is never behind |
| Sleeve on: PPO against script, 30 | 27.7 to 28, p = 1 | **15.3 to 24, p = 0.001** | **changes: level becomes script ahead**; like an arm 18.3 to 23, p = 0.03, but at 15 N 22 to 26, p = 0.06, so not shown there |
| Sleeve off: PPO against script | 26.3 to 25 of 28, p = 0.6 | **6.3 to 14 of 25, p = 0.0005** | **changes by the old count.** Counted over the hand (at most one ring lost more than 5 cm from the finger tips) the script is ahead today already: 24 to 13 of 28, p = 0.0006 |

PPO is a person's average over its three trainings, as in the plan. Bib was run with no network, blanket and towel only with PPO. The points in brackets are 95 % intervals of script minus simple controller with firm contacts.

## 6. The sleeve that goes through the arm (`through.py`)

Sleeve off, today's contacts. The sleeve has nine rings. For each one the place was taken where it loses the arm for good; more than 12 cm from the finger tips is above the hand, so through the arm.

| Method | People | Five or more rings lost the arm above the hand | Good at 10 N | of those, over the hand |
|---|---|---|---|---|
| Simple controller of the plan (`follows`, slow=0.03) | 28 | **27** | 17 | **1** |
| `gives way` | 12 | **12** | 7 | **0** |
| `fixed` | 12 | **8** | 5 | **0** |
| **Our script** | 28 | **0** | 25 | 24 |
| PPO 1, 2, 3 | 28 each | 4, 1, 1 | 25, 27, 27 | 21, 26, 26 |
| Plain copying, Diffusion Policy (first trainings) | 12 each | 1, 1 | 10, 11 | 10, 10 |

- **With firm contacts every good sleeve leaves over the hand** (at most one ring lost more than 5 cm from the finger tips): our script 14 of 14, PPO 3, 8 and 8 of 3, 8 and 8. At half the step with today's contact the picture is as above: simple controller 1 of 16, script 23 of 24, PPO 11, 14, 15 of 23, 27, 25.
- The search of card #433 chose the simple controller by its rate, and so it chose the way through the arm.
- PPO's three trainings lose rings between 5 and 12 cm from the finger tips, at the wrist and the hand, for 16, 12 and 11 of 28 people. The laptop's stricter count, at most one ring more than 5 cm away, is the better rule for a new test.
- The laptop found the same on real sizes (its comments on this card), and why the networks lose rings at the wrist: **the simulated person has none**. Forearm and hand touch in one point, and cloth slips between them (card #517, `ASSISTIVE_WRIST=measured`).
- Sleeve **on**, 15 people: some ring gets the arm above the hand in 2 runs of the simple controller, in none of our script or PPO.

**What a firm arm changes for our script in sleeve off** was found by card #516 on these rows: the people who are lost have the arm **on the wheelchair's armrest**. The sleeve's cloth can't get out under it, whoever pulls. Firm, our script: 0 of 6 on the armrest, 14 of 19 others; PPO 0 of 18 and 19 of 57 runs. So part of sleeve off's loss is a fault of the scene and not of any method.

## 7. The held edge at the elbow (`edge.py`, `trace.py`)

In sleeve on the robot holds the sleeve's opening. With the **simple controller** that edge goes more than 13 mm into the person for **6 of 30 people** (29, 25, 19 and 14 mm in the upper arm at the elbow, 51 and 40 mm in the chest muscle). 13 mm is the most that a soft arm gives way under such an edge (#513). With **our script** it is 0 of 30, 10 mm at the most.

With today's contact such a press reads about 9 N, with a firm one 46 N (person 446002). So the simple controller's path goes through the elbow, and the soft contact hid it. At the elbow the worst press is 78 N with firm contacts (446003). The very worst, 92 N, is a person whose edge goes into the chest muscle (446009), as with 80 N (446024).

## 8. A finer mesh, firm contacts

Few people, because one run takes 5 to 20 minutes. Good at 10 N, the same people:

| Task | People | Method | Today, usual mesh | Firm, usual mesh | Firm, finer mesh | Today, finer mesh |
|---|---|---|---|---|---|---|
| Bib | 4 | our script | 4 | 4 | 4 | |
| | 5 | simple controller | 5 | 5 | 5 | |
| Towel, three places | 5 | our script | 13 of 15 | 12 of 15 | 13 of 15 | |
| | 5 | simple controller | 14 of 15 | 14 of 15 | 12 of 15 | |
| **Sleeve on** | 10 | our script | 10 | 8 | **4** | 8 |
| | 3 | simple controller | 1 | 0 | 0 | |
| Blanket | 1; 2 | script; simple | 1; 2 | 1; 1 | 1; 0 | |

- **Bib and towel: no change seen.** Presses in the bib go from 3.0 to 3.8 N (script) and 3.3 to 3.9 N.
- **Sleeve on: a warning, not a proof** (firm contact, usual to finer mesh: 4 people lost, none won, p = 0.12). The finer sleeve presses on the end of the upper arm at the elbow with 7 to 9 N, the script stops at 8 N, goes back and pulls again, until the time is up (`trace.py`, 446001). One of the four ends at 0.599 of the way, where 0.6 is good.
- **The finer sleeve itself is right:** by itself it opens and stretches as the usual one, to within 5 mm of radius and 3 mm of length up to 5 N (`sleeve_alone.py`). At 15 N 6 mm shorter of 474, at a wide pull of 6 N 19 mm longer of 142.
- **Half the step looks small enough, in sleeve on, on ten people:** firm contacts at a quarter of the plan's step give 7 of 10 people with our script and 4 with the simple controller, at half the step 8 and 4 of the same ten.
- Sleeve on with firm contacts ran on 446001 to 446003 at 1.25 ms and on 446004 to 446010 at 2.5 ms. The blanket was stopped after 3 runs. Sleeve off was not run on the finer mesh.

## 9. What is the cloth's fault and what the scripts'

| | |
|---|---|
| **The cloth's contact** | sleeve off "good" with the simple methods (through the arm); forces at the elbow that read 9 N where firm contacts give 46; tight sleeve strips that slip through a 5 cm arm |
| **The methods, tuned or trained on it** | the simple controller's path in both sleeves; all of PPO's, copying's and Diffusion Policy's losses in sleeve on, on people whom our script still dresses with the same contact |
| **The scene** | the arm on the armrest in sleeve off (#516); the missing wrist (#517) |
| **Not told apart** | our script's 4 people in sleeve on; the few in blanket, bib and towel |

A lost person isn't proof that a task can't be done with firm contacts. Nobody has tuned anything on them yet.

## 10. The final test

**Hold it.** Two of its seven main questions (PPO against our script in both sleeves) change their answer with the contact, and a third (sleeve off, script against simple controller) compares with a controller that wins through the arm.

What would change, in this order:

1. **One scene, settled before anything is tuned:** the contact like an arm (#513) at half the plan's step; a wrist (#517); no arm on the armrest in sleeve off (#516); and which mesh the sleeve needs (open, section 8).
2. **Sleeve off counts only a sleeve that leaves over the hand.**
3. **Search the simple controller again in both sleeves,** as fairly as card #433: about 960 runs a task and body, about an hour each on 12 cores.
4. **Our scripts:** sleeve off is card #516's. Sleeve on loses 5 of 30 people at 10 N and 2 at 15 N; it needs no search if that is accepted.
5. **Train PPO again for both sleeves,** three trainings each: about 6 hours a training by an estimate (2.4 hours before, times 2.5), so about 36 hours for the usual body, and the same again for real sizes. Then copying and Diffusion Policy from the new scripts' runs.
6. **Bib, blanket, towel:** nothing here says that they need tuning, but their rates need measuring again: 100 used people each with the contact like an arm at half the step would find a loss of about 8 points.

**Computing for the test itself:** 1.4 to 2.5 times today's in the sleeves (#513), about 3 to 5 times in bib, towel and blanket (middle times of a run here, on a busy machine). A finer mesh would cost another 10 to 20 times.

Cheaper and still honest: keep bib, blanket, towel and sleeve on as main questions for script and simple controller, and take PPO in the sleeves out of the main questions, with the reason written beside it. That is Naveen's choice, not ours.

## 11. Sentences for the paper

**Can stay, with the contact named beside them**
- On bib, blanket and towel no difference between script and simple controller was seen, and both do most people there. "Level" needs the 100 people below.
- Our script beats the simple controller in sleeve on (direction; 30 people don't show it with firm contacts).

**Have to go, or wait for new runs**
- Every rate of the simple controller in sleeve off, and "as good as our script, or better at 15 N".
- "PPO is level with our script", in both sleeves.
- The rates of bib, blanket and towel with today's contact: probably a few points too high. Measure them again.
- Any rate or force in the sleeves without the contact it was measured with. Forces at the elbow above all.

I didn't read the paper's draft page itself: the wiki it is on can't be reached from here. This list goes by the claims in the cards and in the final plan.

## 12. Not shown

- **Used people only.** 25 to 30 people see a change of 20 points, not one of 5. 30 people find a true loss of 20 points in 57 % of tests, of 25 points in 80 %. By `PLAN.md`, "no change seen" needs 100 people a cell, so bib, blanket and towel are open.
- **Usual body, dry skin.** Real sizes are the laptop's; moist skin was not run.
- **The second and third trainings** of copying and Diffusion Policy, and both in sleeve off with firm contacts.
- **The missing wrist** (#517) is in every run here. It was found while this ran.
- **Real fabric.** The sleeve's cloth is far softer than real cloth (#395); a stiffer one could go either way.
- **The card's plan said up to 100 people a cell.** They stopped at 25 to 30 for time, as the plan allows. Smaller still: towel 20 people, PPO 20 in the blanket and 10 in the towel, blanket like an arm 15, finer mesh 1 to 10 (planned: 30).
