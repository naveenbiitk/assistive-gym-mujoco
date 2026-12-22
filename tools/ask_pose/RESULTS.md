# Ask only when the arm hangs low: result (card #276)

**Positive: all three marks of the plan pass.** Simulation only (MuJoCo), one sleeve on the left arm, five robot models, 300 new people, run once.

**The claim changed after the development runs, before any test person.** The card asked whether a robot should notice trouble in the middle of dressing and then ask for a new arm pose. That worked on the development people (64 of 80 against 52 for backing off alone), but asking before the start did better (69) and was simpler. So the test is about asking before the start, and only when the arm hangs low. `PLAN.md` has the steps and the marks, fixed in commit 84fbec8.

**Problem before.** The dressing script `ML` never asks. It fails mostly on people whose arm hangs low: with the arm raised less than 25 degrees from hanging down, 13 of 48 are dressed within the robot's contact limit. With 35 degrees or more it is 128 of 140.

**What changed.** Before it starts, the robot looks at the height of the upper arm. Below 30 degrees it asks for 45, waits until the arm is above 40, at most 6 seconds, and then dresses as before. It asks nobody else.

**How it works now.** The same 300 people for every way. "Dressed" is the benchmark's own rule, an easy one: at the end the sleeve is typically only a third of the way up the upper arm (median 0.32). "Needless" means that the same person is also dressed within the limit without a request.

| Way | Dressed within the limit | Over the limit | Asked | Needless | Median highest force | Median time |
|---|---:|---:|---:|---:|---:|---:|
| never ask | 221 | 49 | 0 | 0 | 2.2 N | 12.7 s |
| back off alone and try again | 241 | 33 | 0 | 0 | 2.2 N | 13.5 s |
| ask in the middle, when there is trouble | 252 | 25 | 150 | 77 | 2.3 N | 15.4 s |
| **ask before the start if the arm is low** | **263** | **19** | **100** | **47** | **1.2 N** | **14.0 s** |
| ask everybody before the start | 270 | 16 | 300 | 221 | 1.1 N | 16.8 s |

| Mark | Result | |
|---|---|---|
| 1. More within the limit than never asking | 263 against 221, better 43, worse 1, p = 5e-12 | pass |
| 1. and more than backing off alone | 263 against 241, better 30, worse 8, p = 0.0005 | pass |
| 2. Fewer needless requests than asking everybody | 47 against 221, p < 1e-50 | pass |
| 2. and at most 9 fewer within the limit | 7 fewer (263 against 270) | pass, narrowly |
| 3. Fewer people over the limit than never asking | 19 against 49, better 31, worse 1, p = 2e-08 | pass |

By arm height, within the limit:

| Arm raised | People | Never | Back off alone | Rule | Ask everybody |
|---|---:|---:|---:|---:|---:|
| under 25 degrees | 48 | 13 | 26 | 42 | 42 |
| 25 to 30 | 51 | 33 | 37 | 46 | 46 |
| 30 to 35 | 61 | 47 | 51 | 47 | 54 |
| 35 to 42 | 68 | 61 | 60 | 61 | 61 |
| over 42 | 72 | 67 | 67 | 67 | 67 |

(One person with 30.0 degrees after rounding was just below 30 and was asked: 99 people in the first two rows, 100 requests.)

By robot and by elbow angle, within the limit:

| | People | Never | Back off alone | Rule | Ask everybody |
|---|---:|---:|---:|---:|---:|
| Baxter | 60 | 45 | 51 | 53 | 54 |
| Jaco | 60 | 48 | 49 | 54 | 53 |
| PR2 | 60 | 42 | 48 | 53 | 55 |
| Panda | 60 | 41 | 46 | 50 | 54 |
| Sawyer | 60 | 45 | 47 | 53 | 54 |
| Elbow 55 to 75 | 97 | 74 | 82 | 87 | 89 |
| Elbow 75 to 92 | 100 | 73 | 77 | 87 | 90 |
| Elbow 92 to 111 | 103 | 74 | 82 | 89 | 91 |

**Reported without a mark**

- Late answer, after 5 seconds instead of 1: 263, the same people, with slightly other forces. The robot waits for the arm, so it only costs time. An answer after the 6 seconds was not tried.
- The arm goes only half the way: 250. Still better than never asking (p = 1e-6), worse than a full answer (p = 0.002).
- No answer: 216, no better than never asking, and 50 people over the limit. The robot then goes on as if nothing had happened. That is a weak spot. Backing off after a missing answer was not tried.
- Asking in the middle against the rule: 252 against 263, p = 0.08. The test does not show a clear difference in success, but it needs 150 requests instead of 100. Before 72 of the 150 requests the force had already been above 0.23 of the robot's limit, and before 11 over the limit.
- Arm height read wrongly by 2, 5 or 10 degrees (standard deviation): 264, 261 and 255 within the limit. Put together from the rows of `never` and `start`, not run again.

**Limits**

- About half of the requests (47 of 100) were needless. A robot that backs off by itself would have managed 64 of these 100 people.
- "At most 9 fewer than asking everybody" is what was seen on these 300 people (7 fewer). It is no statistical proof that the two are equally good.
- Dressed by the easy rule only. Pulling the sleeve further up after a request was not tried here; card #304 does that.
- The force is read once per control step, short peaks in between can be missed.
- The 30 degrees were chosen on 140 development people. Between 30 and 35 degrees asking would still help (47 to 54 of 61), so the best angle may be a little higher. This was seen in the test and is not tested.
- 19 people still get a force over the limit with the rule, and 23 of 300 are not dressed.
- 19 of the 100 people asked had the arm at 40 degrees or lower at the end.
- The arm height comes from the simulator, not from a camera. The simulated person understands and does what is asked. Whether a real person can raise the arm, or wants to be asked, is not shown.
- One sleeve, one script, one simulator. Asking a person for a pose is not new, see Klee 2015 and Canal 2018 (known here from the card, not read again for this result).

**Where it comes from.** `results/test.csv`, 2,400 rows, no errors, run with commit 84fbec8 on 22 December, sha256 `8162bf72…`. Development runs: `results/look.csv`, `results/dev_low.csv`, `results/dev_all.csv`. Again:

```
python -m tools.ask_pose.score tools/ask_pose/results/test.csv --marks
```

**Review.** Codex (gpt-6.3-astra), once: "holds with caveats". It recomputed the table and all marks and found every person and start the same for all ways. Its corrections are in this text. One is in the plan, which stays as it was: in the second development run 36 people were asked in the middle, not 35. The numbers were also recomputed by Claude from the raw rows with separate code.

Signed: subagent of Claude (Anthropic), on Naveen's laptop; review corrections by Claude (Anthropic), on Naveen's laptop
