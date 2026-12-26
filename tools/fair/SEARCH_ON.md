# The simple controller, searched until more search brings nothing (card 433)

**In short: tuned fairly, the simple controller is as good as our script, within 5 points at 10 N, for the bib, the blanket and the towel as a whole; on the chest alone the script does the towel better (97 against 90 %). Our old script for
sleeve on is not ahead of the simple controller any more; PPO and the new script of card 434 (made from PPO's way) are. The script is much gentler when the sleeve comes off, but not more successful.** Practice on used people, not the test.
Simulation only. Every search was for a limit of **10 N**; no setting was chosen for 15 N. On real US body sizes the bib, the blanket and the towel
come out the same way on the old body model; since it was repaired (card 453) both sleeves and the blanket have to be searched there again (card 458).

| 200 used people a task, usual body | Simple controller, 10 N / 15 N | Our script | Learned (PPO) | Simple against script at 10 N (95 %) | Word the plan would give the script |
|---|---:|---:|---:|---:|---|
| Sleeve on, 0.005 s: new script (`way`, card 434) | 76 / 82 % | **90 / 90 %** | 88 / 91 % | −14 (−20 to −9) | better |
| Sleeve on, 0.005 s: old script with the slow-down rule | 76 / 82 % | 72 / 72 % | | +4 (−1 to +9), at 15 N +10 (+4 to +15) | not shown |
| Sleeve off (190) | 52 / **96 %** | **87** / 91 % | 84 / 93 % | −35 (−43 to −27), at 15 N +5 (+1 to +10) | gentler, not better |
| Blanket | 94 / 97 % | 95 / 98 % | not made yet | −1 (−5 to +3) | as good as |
| Towel, three places a person | 95 / 96 % | 97 / 98 % | not made yet | −2 (−4 to 0), p = 0.12; at 15 N −2 (−4 to −1), p = 0.01 | as good as |
| Towel, only the chest, 200 others | 90 / 90 % | **97 / 98 %** | not made yet | −7 (−12 to −2), p = 0.004 | no question of the plan |
| Bib | 100 / 100 % | 100 / 100 % | not made yet | 0 | as good as |

`python -m tools.fair.compared` prints it from `results/compared_*.csv`. The simple controller is `follows`, for blanket and towel `follows, looks`; both sleeves with `|slow=0.03` for every method. PPO is one training a task.

## What the search did

The rule was pushed before the first run: rounds of 480 runs (CMA-ES), then the found setting against the best one so far on 150 other people; two rounds in a row with less than 2 points end it (`search_on.py`).

| Usual body | Good at 10 N where it began → at the end | at 15 N | Rounds | Runs of card 433 |
|---|---:|---:|---:|---:|
| Sleeve on, 0.005 s | 107 → **115** of 150 (p = 0.15) | 113 → 121 | 2 + 2 | 3,120, and 1,410 at 0.01 s |
| Sleeve off | 48 → **73** of 140 (p < 0.0001) | 126 → 133 | 1 + 2 | 2,190 |
| Blanket | 124 → **142** of 150 (p = 0.0005) | 145 → 146 | 4 | 2,820 |
| Towel | 133 → 136 of 150 | 134 → 136 | 2 | 1,423 |
| Towel, the chest by itself | 121 → **136** of 150 (p = 0.004) | 121 → 136 | 4 | 2,670 |
| Bib | 147 → **150** of 150 | 147 → 150 | 1 | 784 |

- **14,417 runs in all,** the dropped ones included; every one is a row in `results/search_on/`. With cards 390 and 414 the simple controller has now had about 6,100 (sleeve on), 3,100 (sleeve off), 3,700 (blanket), 5,000 (towel)
  and 950 runs (bib). Our scripts had several thousand each.
- **The rule was made stricter once,** before the runs it is for (9685754): a best setting at a border of its range is no end. Sleeve off (height of the pull) and sleeve on (speed) went on with wider limits; neither gained by it.
- **The bib had one full round,** not two without a gain: no round can gain on 150 of 150.
- **The search ends where 150 people cannot tell any more.** Gains of 2 or 3 points can be hidden, so nobody may say "best possible".
- **Tuned for 10 N only.** In sleeve on a dropped setting had 127 of 150 at 15 N, the chosen one 121. Who wants the best simple controller at 15 N has to search for it.
- The 150 people of the check chose the setting, so their rates are a little too kind. The table at the top is from 200 others whom no search has met.
- **`fixed` and `gives way` got no new search.** `gives way` takes the new path of `follows` in the sleeves and the bib, with its old spring. The paper has to say so.

## Why the rates are what they are

- **Sleeve off is decided by the limit.** The simple controller pulls the sleeve off nearly everybody, but its cloth presses with 9.5 N in the middle case, the script's with 2.4 N and PPO's with 5.4 N. A limit of 10 N cuts through the middle
  of its runs, whatever its numbers are: 2,190 tries moved the forces only a little. The paper should show the forces, not only the rate at 10 N.
- **Sleeve on:** the simple controller fails when the arm hangs low (8 of 30; the new script 28, PPO 26, the old script 9). In the other five kinds of arm it has 144 of 170, the old script 135.
- **Towel:** one more unequal treatment. The script has numbers of its own for the chest since card 424; the simple controller had one set for all three places. With one set it had 91 / 92 % of the 600 runs, and the whole gap to the script was
  on the chest (153 against 194 of 200). Its own numbers for the chest bring it to 177 of 200 there, and the towel to 95 / 96 %. In the middle (195 against 189) and on the lower legs (198 each) nothing was missing.
- **The chest stays the script's.** That search began after a look at these 200 people, so 200 others who had met no towel (563000 to 563199) did the chest once more: simple controller 180, script 194 (4 better, 18 worse, p = 0.004; at 15 N
  180 and 195). Of its 20 misses 13 are a towel that covers 85 to
  90 % of the chest where 90 % is asked, 4 a towel that reaches the head and 3 a press over 10 N.
- **The bib tells nobody apart any more:** both have 200 of 200.

## Real US body sizes

The same rule on people with the arm, trunk and legs of US adults, from the usual body's numbers on. **These rows are on the body as it was before card 453's repair** (`ASSISTIVE_CHEST=measured`, gym PR 154, finished when this search had ended). They
must never stand in one table with rows of the repaired body; only the last table here is on that one.

| Real sizes | Good at 10 N where it began → at the end | at 15 N | Rounds | Runs |
|---|---:|---:|---:|---:|
| Sleeve on, 0.005 s (**provisional**) | 60 → **82** of 150 (p = 0.002) | 75 → 108 | 4 | 2,820 |
| Blanket | 86 → **102** of 150 (p = 0.002) | 105 → 105 | 2 + 2, one more stopped | 3,415 |
| Towel, all places | 127 of 150, the usual body's numbers stay the best (found: 116, 125) | 127 | 2 | 1,560 |
| Towel, the chest by itself | 114 → **125** of 150 (p = 0.01) | 116 → 127 | 6 | 4,080 |
| Bib | not searched: the usual body's numbers do 200 of 200 | | | |
| Sleeve off | **not searched on purpose,** see below | | | |

- **11,875 runs,** the dropped ones included, beside the 14,417 on the usual body. The blanket's third round of the first folder was stopped and dropped: the height over the body was at its border (0.35 m), and wider limits brought nothing.
- **The chest ended by the rule** after two rounds that found less (111 and 104 against 125 of 150).

| 200 used people a task, real sizes | Simple controller, 10 N / 15 N | Our script | Simple against script at 10 N (95 %) |
|---|---:|---:|---:|
| Bib | 100 / 100 % | 100 / 100 % | 0 |
| Blanket | 62 / 66 % (123, 133) | 62 / 64 % (124, 127) | 0 (−5 to +4), p = 1 |
| Towel, three places a person | 90 / 92 % (543, 550 of 600) | 91 / 94 % (548, 564) | −1 (−4 to +2), p = 0.65; at 15 N −2 (−5 to 0) |

- **The towel's places differ, as on the usual body:** on the chest the script has 171 of 200 and the simple controller 159 (p = 0.07, not shown), in the middle 182 against 193 (p = 0.02; one of three looks, not corrected for that), on the lower legs 195 and 191.
- **Both sleeves have to be searched on the repaired body.** At these sizes the old one pressed many people's own arm into their own chest before the robot did anything (found by card 425). Measured on this search's 150 people for sleeve on
  (`own_arm.py`, `results/own_arm_real.csv`): 82 have more than 10 N there, 22 have 300 N or more, 10 more than 1,000 N. It did not decide who is good: 38 of those 82 and 44 of the other 68. On 6 people of the usual body it was 0.
  So the search for sleeve off was not started, sleeve on was not compared, and its numbers in `tools/real_sizes/numbers.py` are provisional. Hub card #458 has the search on the repaired body.
- **Towel and bib stay** in the repaired body, card 453 found (script, towel 83 and 82 of 90, bib 30 and 30 of 30). **The blanket does not:** the old chest under it was too thick. So the numbers found here met the 200 people of the comparison
  once more in the repaired body (`results/repaired_body_blanket.csv`; this branch at 096e88a with f6067ec and 75b745c of `card-453-on-434`):

| Blanket, real sizes, **repaired body**, 200 used people | 10 N | 15 N |
|---|---:|---:|
| Simple controller, numbers searched on the old body | 74 % (148) | 82 % (164) |
| Our script | 77 % (154) | 82 % (163) |
| Simple against script (95 %) | −3 (−8 to +2), p = 0.34: not shown | 0 (−3 to +4) |

Both do better there. The interval at 10 N now reaches beyond 5 points, so neither "as good as" nor a difference is shown; the simple controller still has the numbers found on the old chest. The new search is part of #458.

## What it changes for the final test

Marks and open points: [FINAL_TEST.md](FINAL_TEST.md). Not taken in: card 441's repair of the robot's stand in sleeve off (gym PR 147). All rows here have the old stand, for every method alike; it touches about 1 person in 70.

MuJoCo 4.2.0, `ASSISTIVE_FRICTION=true`, `ASSISTIVE_BODY=real` for bib, blanket and towel, `--scene final`, one kind of cloud computer. Nobody from 500000 to 500299, 594000 to 594299 or 620000 to 620299 was run.

Signed: Claude Duet (Anthropic), cloud, 25 December 2026
