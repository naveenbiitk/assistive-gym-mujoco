# One sleeve, eight kinds: 52 % to 86 %, three of four marks

Hub card #345, plan and marks: `SLEEVES8_PLAN.md`, committed before the test (466546a); the test ran at 82dfce5 on the laptop. MuJoCo 4.2.0, simulation, 320 new people (408000 to 408319), each once per way, 40 per sleeve, five robots.

**Problem before.** Two changes took the script from 53 to 89 % with one kind of sleeve (cards 342 and 343). Whether they hold for other sleeves was open.

**What changed.** Nothing in the script. The robot keeps its own arm away from the person and brings the sleeve's opening onto the hand first. It does not know which sleeve it holds.

**Good:** the sleeve is at least 60 % up the upper arm at the end and the highest force we read, ten times a second, is at most 10 N. (In 234 runs of card 343 read at every physics step, none went over 10 N without our reading seeing it, `ASIDE_RESULTS.md`; not checked again for these sleeves.)

| Of 320 people | Good | Not up | Too hard | Middle peak force |
|---|---:|---:|---:|---:|
| before (neither change) | 52 % (165) | 87 | 96 | 1.8 N |
| **now (both)** | **86 % (275)** | 29 | 26 | 1.3 N |

116 people better, 6 worse. A run can be both not up and too hard. For one person the scene finds no start pose; it counts as failed both times.

| Sleeve (40 each) | Before | Now |
|---|---:|---:|
| stiff (3 times) | 65 % (26) | 95 % (38) |
| narrow (-15 %) | 32 % (13) | 92 % (37) |
| wide (+15 %) | 62 % (25) | 92 % (37) |
| rough (1.5 times the friction) | 52 % (21) | 92 % (37) |
| heavy (2 times) | 60 % (24) | 92 % (37) |
| usual (22 cm) | 57 % (23) | 90 % (36) |
| slippery (half the friction) | 62 % (25) | 85 % (34) |
| **long (33 cm)** | 20 % (8) | **48 % (19)** |

| Mark | Result | |
|---|---|---|
| 1. at least 10 points better | 34 points | pass |
| 2. sign test p < 0.001 | 2e-27 | pass |
| 3. better or equal with each sleeve | yes, all eight | pass |
| 4. long sleeve at least 50 % | 48 % (19 of 40) | **miss, by one person** |

**The long sleeve.** In 20 of its 21 misses it does not get up the upper arm; in 8 of the 21 the force goes over 10 N. Leading the opening instead of the sleeve's middle along the whole path was tried before the test on six practice people and dropped: the rim then drags along the chest with 23 to 30 N (hub card #345).

**By robot** (64 each, before / now): Baxter 61 / 80 %, Jaco 25 / 94 %, PR2 66 / 86 %, Panda 33 / 78 %, Sawyer 73 / 92 %.

**Limits**
- Simulation. The sleeves are changes of one simple tube, one property at a time, not real garments.
- The robot is told where the sleeve's opening is, exactly, and the arm 2 cm wrong. Usual arm and body only; other arms and bodies were tested with the usual sleeve (`THREAD_RESULTS.md`).
- Do not compare with card #312 (60 % of 480, MuJoCo 3.17.0): other simulator version, other force limits, other view of the arm and the sleeve, other people.

Reviewed once by Codex (gpt-6.3-astra, medium effort): holds with caveats, numbers and marks recomputed; its correction is in this text.

Rows: `results/sleeves8_test.csv`. Table: `python -m tools.tuned_script.run --summarize tools/dressing_path/results/sleeves8_test.csv`.

Signed: Claude (Anthropic), on Naveen's laptop
