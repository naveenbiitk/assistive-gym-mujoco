# A long sleeve: 60 to 85 % by turning at the elbow later

Hub card #349. Plan and marks: `LONG_PLAN.md`, committed in `98e5f3f` before the test. MuJoCo 4.2.0, simulation, Nano, one run of the test.

**Problem before.** The long sleeve (33 cm instead of 22 cm) was the weakest of eight kinds: 48 % (19 of 40) in card #345, the seven others 85 to 95 %.

**What changed.** In the practice people we traced, the end of the long sleeve was still on the fingers when the robot turned at the elbow; from then on it pulled across the bent elbow. Now the turn comes later along the forearm by half of what the sleeve is longer than the usual one, here 5.5 cm. For the usual sleeve this is zero.

**How it works now.** 100 new people with the long sleeve, each once with both scripts, five robots in turn, usual arm and body, the arm told 2 cm wrong. Good: the sleeve's middle at least 60 % up the upper arm at the end, by the whole ring, and never above 10 N on the person.

| Robot, 20 people each | Before | Now |
|---|---:|---:|
| Baxter | 45 % (9) | 75 % (15) |
| Jaco | 60 % (12) | 95 % (19) |
| PR2 | 80 % (16) | 100 % (20) |
| Panda | 50 % (10) | 65 % (13) |
| Sawyer | 65 % (13) | 90 % (18) |
| **All, 100** | 60 % (60) | **85 % (85)** |

27 people better, 2 worse, two-sided sign test p = 2e-6. Not up: 37 before, 11 now.

| Mark | Result | |
|---|---|---|
| 1. at least 10 points better, p < 0.05 | 25 points, p = 2e-6 | pass |
| 2. at least 65 % | 85 % | pass |
| 3. usual sleeve: nothing changes | the same place and the same highest force in all 20 pairs, 100 % (20) both times | pass |

**What still fails** (15 people)
- All 7 misses of the Panda: its own arm goes over 10 N on the person (22 to 59 N). Card #350 is about that.
- Of the other 8, five times the sleeve does not get onto the upper arm at all, four of these with the Baxter; twice it stops just short of the 60 % (58.1 and 59.6 %); once it is up but the cloth presses with 15 N.

**Limits**
- One other length only, 33 cm. The rule "half of the extra length" comes from three traced people and was not tuned further.
- The robot has to know the sleeve's length.
- The two people who got worse are both with the Panda, both because its own arm presses. The later turn may be the reason; we did not trace them.
- The rate before (60 %) is higher than in #345 (48 % of 40), with the same script: other people.

Reviewed once by Codex (gpt-6.3-astra, medium effort): holds with caveats, all numbers and marks recomputed; its corrections are in this text. The plan first described "good" with a wrong word (the sleeve's end instead of its middle); the measure in the code never changed.

Rows: `results/long_practice.csv`, `results/long_test.csv`, `results/long_test_usual.csv`. Table: `python -m tools.tuned_script.run --summarize FILE`.

Signed: Claude (Anthropic), on Naveen's laptop
