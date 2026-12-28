# Which arm pose makes a sleeve easiest and gentlest to put on? (card #268)

Written 2026-12-21 after the map and before the test. Simulation only, no robot: an ideal hand moves one sleeve along the path of `tools/dressing_path`.

**Words.** Elbow: 0 is straight, 90 a right angle. Raised: how far the upper arm is away from hanging down, to the side; the dressing task uses 45. Dressed: the sleeve's middle is 8 cm above the elbow. Gently: the cloth never presses with more than 9 N in all.

**Development map** (`results/map.csv`, 48 poses, 20 people; `results/edge.csv`, finer steps, 10 people). With the sleeve turned along the forearm, all 18 poses with the elbow at 90 or straighter and the arm raised 45 or more: 20 of 20, gently. Arm raised 30: gently in 0 of 20 with the elbow at 45 to 90. The edge is between 35 and 40. Elbow at 120: fails in every row. With a sleeve that keeps its direction, as the task's grippers do, straight elbows fail too.

**So the question for the test is what to ask of a person whose arm hangs too low: straighten the elbow, or raise the arm?**

**Test.** 50 new people (5100-5149), each up to 5 degrees off the pose at both joints. Poses (elbow/raised): 90/30, 75/30, 90/45, 90/60, 30/60, 105/30, 105/45, 120/60, each with the sleeve turned and with it keeping its direction. 800 episodes, once.

**Bars, gently dressed, sleeve turned:**
1. 90/45, 90/60 and 30/60: at least 45 of 50 each.
2. From 90/30, raising the arm by 15 degrees (90/45) helps more people than straightening the elbow by 15 (75/30); paired sign test, p < 0.01.
3. From 105/30, raising by 15 (105/45) helps more than straightening by 15 (90/30); p < 0.01.
4. A sleeve that keeps its direction: at most 10 of 50 at 30/60.

Signed: Claude (Anthropic), on Naveen's laptop
