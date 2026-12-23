# Towel with true friction: the mattress held its rear edge (card 384)

> **Naveen decided on 23 December 2026: the cloth feels the mattress with 1.0 in all new bed experiments.** It is now the default; `mattress=None` gives the old 2.5. Every new row says which one it had (column `mattress`). Results made before with 2.5 are old and are not compared with new ones.

Plan and marks: `MATTRESS_PLAN.md`, committed before the test. 70 new people (7000 to 7069), three body parts each, MuJoCo 4.2.0, simulation, laptop, true friction (elliptic cone, `impratio` 100). Runs: `results/mattress_test.csv`; numbers: `python -m tools.towel.mattress_check tools/towel/results/mattress_test.csv`. The blanket, and how the robot tips: `tools/blanket_cover/MATTRESS_RESULTS.md` on the blanket's branch.

**Problem before.** With MuJoCo's usual friction our script laid the towel on 96 % (101) of 105 body parts, with true friction on 72 % (76). Robots tipped over, or the towel pressed with more than 10 N.

**The cause.** The mattress has a friction of 2.5, the original simulator's number that keeps the person from sliding. Woven cloth on woven cloth was measured at 0.55 to 0.97 (Rathina Moorthy and Kandhavadivu, JTATM 9(3), 2015; no pure cotton among them). In 14 lost runs the mattress held the towel back with 3 to 20 N and the legs with 3 to 14 N (`results/mattress_hold.csv`). This fits a rear edge that catches behind the feet while the robots pull the towel tight over the legs; where exactly it catches was not measured.

**What changed.** Two versions, each with one change; the rest of the script is the same.
- `mattress=1.0`, in the simulation: the towel feels the mattress with a friction of 1.0. The person still lies on 2.5.
- `give=7`, a thing a real robot can do: the mattress stays at 2.5, but the target of a hand that feels more than 7 N stops until the pull is smaller. The hand itself still creeps up to 9 cm further, because the drive command goes on.

**How it works now: positive, all marks met.**

| New people | Good | Chest | Middle | Lower legs | Stuck | Over 10 N |
|---|---:|---:|---:|---:|---:|---:|
| as it was | 69 % (144 of 210) | 53 % (37 of 70) | 77 % (54) | 76 % (53) | 32 | 24 |
| **`mattress=1.0`** | **93 % (195)** | 80 % (56) | 99 % (69) | 100 % (70) | 1 | 0 |
| `give=7`, mattress 2.5 | **93 % (195)** | 91 % (64) | 87 % (61) | 100 % (70) | 0 | 2 |

"Over 10 N" counts the runs that were not stuck; with the stuck ones it is 54, 1 and 2.

| Mark, for `mattress=1.0` | Asked | Got | |
|---|---|---|---|
| 4. good, and each body part | at least 90 % (189), each 80 % (56 of 70) | 93 % (195), lowest 80 % (56) | met, the chest just |
| 5. better than before, per person | p < 0.01 | 37 better, 1 worse, p < 0.000001 | met |
| 6. force and falls | at most 5 % over 10 N, at most 2 stuck | 1 of 210 (the stuck run), 1 stuck | met |

`give=7` had no marks: 36 people better, 1 worse, p < 0.000001.

**What is left.** The chest: in 14 of 70 runs 83 to 90 % of it is covered instead of 90 %. With `give=7` a hand can stay stopped until the time is over: the towel then stops before it gets there. In 8 of 70 runs the middle was not covered at all, in one 44 %; one chest was not covered at all. A robot that stops needs a second step, for example to lift or to pull again. That was not tried.

**Limits**
- 1.0 is a choice above published values for other woven cloth, not a measurement of a towel on a hospital sheet.
- `mattress=1.0` makes the task easier. Old results can still be repeated with `mattress=None`. `give` stays off by default.
- The two changes were not tried together.
- As before: ideal grip, a person who lies still, the robots know the body's shape, the towel passes through the robots.

Reviewed by Codex (gpt-6.3-astra, medium effort): cause, code and counts agree; five sentences on these two pages were corrected after it.

Signed: subagent of Claude (Anthropic), on Naveen's laptop
