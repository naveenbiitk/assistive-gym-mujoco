# The robot fell over because the mattress gripped the blanket like rubber (card 384)

> **Naveen decided on 23 December 2026: the cloth feels the mattress with 1.0 in all new bed experiments.** It is now the default; `mattress=None` gives the old 2.5. Every new row says which one it had (column `mattress`). Results made before with 2.5 are old and are not compared with new ones.

Plan and marks: `MATTRESS_PLAN.md`, committed before the test. 70 new people (7000 to 7069), MuJoCo 4.2.0, simulation, laptop, true friction (elliptic cone, `impratio` 100). Runs: `results/mattress_test.csv`; numbers: `python -m tools.blanket_cover.mattress_check tools/blanket_cover/results/mattress_test.csv`. The towel, same cause and same test: `tools/towel/MATTRESS_RESULTS.md` on the towel's branch.

**Problem before.** With MuJoCo's usual friction our script covered 97 % (68) of 70 people. With true friction it covered 70 % (49): the robot on the person's left tipped over.

**The cause.** Our mattress has a friction of 2.5. That is the original Assistive Gym's number, meant to keep the person from sliding. The blanket felt it too. Woven cloth on woven cloth was measured at 0.55 to 0.97 (Rathina Moorthy and Kandhavadivu, *Surface Friction Characteristics of Woven Fabrics with Nonconventional Fibers and their Blends*, JTATM 9(3), 2015; no pure cotton among them). The usual friction gave way under load and hid this. In all 21 lost runs of the used people the pull just before the fall came from (`results/mattress_hold.csv`):

| | Mattress | Legs | Trunk | Arms | Tray |
|---|---:|---:|---:|---:|---:|
| holds the blanket back with | **7 to 13 N** | 4 to 7 N | 0 to 2 N | 0 to 1 N | 0 to 1 N |

**What changed, only one thing, in the simulation and not in the robots.** The blanket feels the mattress with a friction of 1.0 (option `mattress=1.0`), a little more than every value of that source. The person still lies on 2.5. The robots' script is the same.

**How it works now: positive, two of three marks met.**

| New people | Good | Better / worse than before | Stuck | Under 90 % covered | Other |
|---|---:|---:|---:|---:|---:|
| as it was, mattress 2.5 | 70 % (49 of 70) | | 21 | 0 | 0 |
| **mattress 1.0** | **93 % (65)** | 16 / 0, p 0.00003 | 3 | 0 | 2 |
| mattress 2.5, target stops above 7 N (`give=7`) | 79 % (55) | 6 / 0, p 0.03 | 7 | 7 | 1 |

| Mark | Asked | Got | |
|---|---|---|---|
| 1. good | at least 88 % (62) | 93 % (65) | met |
| 2. better than before | p < 0.01 | p 0.00003 | met |
| 3. stuck runs, largest pull on a hand | at most 1 stuck; pull under 11.5 N in at least 67 | 3 stuck; 66 | **missed** |

**Which force limit.** "Good" in this table allows the blanket up to 20 N on the person, as in all blanket tests here. Our other cloth tasks allow 10 N. With 10 N (counted after the test, no mark):
as it was 47 % (33 of 70), **mattress 1.0 77 % (54)**, `give=7` 54 % (38). The gain is the same, but the blanket is not yet a 10 N task: 11 of the 16 misses with mattress 1.0 lie between 10 and 11 N.

**What is left.** The three stuck runs have another cause: the blanket catches on the arm of a person who lies on the side (11 to 14 N there, 0 to 3 N on the mattress). The other two went over the chin on the way, one of them also with more than 20 N.

**How much does the number matter?** Used people 3100 to 3169, same script (`results/mattress_practice.csv`): friction 2.5 gives 70 % (49 of 70), 1.5 gives 94 % (66), 1.0 and 0.6 give 100 % (70). The new people are harder than the used ones.

**Is the falling itself real?** Yes, but ours falls a little too early (`results/mattress_tip.txt`). Pulled forward at a hand height of 1.1 m it tips at 11.5 N; the friction setting hardly matters (10.7 N before). In other directions it takes 31 N or more. For the published Stretch the paper's model gives 16.4 N at this height: 23 kg, balance point 8 cm behind the drive axle (Kemp et al., *The Design of Stretch*, arXiv 2109.10892, section III-D: 18.04 Nm). Our simulation with that weight and balance tips at 17.3 N. "Tips" means a lean of 5 degrees while the pull grows by 1 N per second. Ours weighs 32.5 kg, but its balance point is only 3.6 cm behind the axle, because the original simulator gives the base and each wheel 10 kg. The robot on the person's left has to drive backwards, so the blanket pulls it exactly in its weak direction. With the published weight and balance the script as it was reached 80 % (56 of 70 used people, 9 stuck); so the balance is a part of it, the mattress is the main part.

**A thing a real robot could do** was tried too: stop the hand's target while it feels more than 6, 7 or 8 N (the hand itself still creeps up to 9 cm further, because the drive command goes on). At 6 N no run ends as stuck any more, but 17 of 70 people stay partly bare (76 %, 53). It is no repair for the blanket. For the towel it is one.

**Limits**
- 1.0 is a choice above published values for other woven cloth, not a measurement of a blanket on a hospital sheet.
- The change makes the task easier. Old results can still be repeated with `mattress=None`.
- The weights of the robot were not changed.
- As before: ideal grip, a person who lies still, no real camera picture, the blanket passes through the robots.

"Stuck" means that the run was stopped because a robot pressed on the bed, or the blanket on the person, with more than 60 N. In all 21 lost runs that were traced the robot had tipped over.

Reviewed by Codex (gpt-6.3-astra, medium effort): cause, code and counts agree; five sentences on these two pages were corrected after it.

Signed: subagent of Claude (Anthropic), on Naveen's laptop
