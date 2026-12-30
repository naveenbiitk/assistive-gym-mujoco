# Take one sleeve off after the person has moved the arm: plan and marks

Hub card #339. MuJoCo 4.2.0, simulation. Written after practice and before the test.

**Scene.** Our script puts the sleeve on (cards 342 and 343) and lets go. The person then keeps the arm as it was, bends the elbow 30 degrees more, lowers the upper arm by 25 degrees, or both. Then the robot takes the sleeve off. Five robots, usual body, one limit of 10 N.

**Counted:** every run in which the sleeve's middle is at least 40 % up the upper arm after the arm has moved. **Good:** the arm goes through none of the sleeve's rings any more, and the force was never above 10 N while taking it off.

**Three ways, the same people**

| Way | What it does |
|---|---|
| `ours` | pushes the shoulder end down to the elbow; then takes the cuff with the whole hand, or with its finger tips when the arm trembles (wrist moves more than 1 cm in 1.5 s), and pulls it off slowly; its own arm stays away from the person |
| `top` | takes the shoulder end and pulls it back the way the sleeve went on |
| `cuff` | takes the cuff and pulls it along the forearm |

**Practice** (`results/practice_10.csv`, 8 people, 156 runs per way counted): `ours` 78 % (122), `top` 37 % (57), `cuff` 12 % (18). By arm for `ours`: as it was 87 % (34 of 39), bent 92 % (36), low 62 % (24), bent and low 72 % (28). In the practice before (16 people, 80 runs per arm, `results/practice_8.csv`): 85, 85, 81 and 59 %.

**Test.** 240 new people (421000 to 421239), each once per way, robots and arm positions in turn, 60 per arm position. Marks:

1. `ours` good for at least 70 %.
2. At least 25 points better than the better of the two simple ways; sign test p < 0.001.
3. With the arm as it was, at most 10 points worse than `top`, which is good there.
4. With the arm bent and lowered at least 50 %.

    python -m tools.sleeve_off.run --people 421000-421239 --each --arms "same,low,bent,bent and low" --ways "ours;top;cuff" --out test.csv

**Not real.** The robot is told exactly where the arm and the sleeve are. Between putting on and taking off, the sleeve is held in place by a stand-in for the rest of the garment. A grip is a tie between hand and cloth, no finger friction.

Signed: Claude (Anthropic), on Naveen's laptop
