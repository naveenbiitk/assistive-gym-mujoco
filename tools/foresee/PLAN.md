# Foresee the force and choose the gentlest move, one sleeve: plan and marks (card 391)

Written before the test. Simulation only, MuJoCo 4.2.0, sleeve on, tube body, `ASSISTIVE_FRICTION=true` with an elliptic cone and `impratio=100`, sleeve of 0.146 kg/m2 with friction 0.39, limit
10 N on the person, shoulder, elbow and wrist told 2 cm wrong, five robots, six kinds of arm. Good: the whole middle ring at least 60 % up the upper arm at the end, **in the robot's hand** (card 397: this
sleeve slides off when the robot lets go), and never more than 10 N.

## The method

Before every half second the robot looks at eight moves close to the script's: the script's own, the same 3 cm to the left, right, higher or lower, wait, back, twice as fast.
- **From its own joints** it works out how close its links would come to the person with each move in the next second (person where the robot is told).
- **A small network** (four times 128 x 128, numpy) foretells from the senses, the move and that distance the chance that the person is pressed with more than 10 N in the next second, and how far the sleeve gets.
- It takes the script's own move, unless its chance is over 20 % or a link would come closer than 2 cm (as much as the robot may be wrong). Then it takes the move that brings the sleeve furthest among those that
  are neither; if there is none, the least risky.

Beside it, **the small controller**: no network, only the distance from the joints (`foresee=joints|least=0.02`). And **the network without the 2 cm rule** (`risk=0.1`).

## What practice showed (used people only)

- **What the script fails at.** 750 used people: 87 % good (653), 76 runs over 10 N. In 64 of these it is the robot's own arm that presses, not the cloth.
- **Ceiling.** With perfect foresight of 1 s (the simulator tried every move first) on 150 people (446000 to 446149): 139 good instead of 129, over 10 N 0 instead of 11. "Always the move that brings the sleeve
  furthest" loses the sleeve (1 of 10 good, stopped). Foresight of 1 s does not free a sleeve that is stuck (0 of 9).
- **The card's stop rule is passed.** On 150 people it never saw the network finds pressing over 8 N better than "it stays as it is now": average precision 0.96 against 0.88; over 10 N 0.87 against 0.62.
- **On the 64 hardest of 450 people** (script over 9.5 N, or no start: 6):

| | Good | Better, worse than the script | Over 10 N, without the 6 that cannot start |
|---|---:|---:|---:|
| Script | 9 | | 43 |
| Network and 2 cm rule | 21 | 12, 0 | 6 |
| Small controller | 23 | 14, 0 | 10 |
| Network without the rule | 21 | 13, 1 | 15 |

- **On all 150 people 446000 to 446149:** script 129 good, network and rule 132 (4 better, 1 worse), small controller 133 (5, 1), network without the rule 131 (3, 1). Over 10 N: 11, 4, 3 and 5. So the gain to
  expect in the test is small, 2 to 3 points, and mark 1 may well be missed.

**Tries.** About 5,100 runs on used people: 1,425 the network learned from, 1,469 for earlier networks that were thrown away, 708 to judge what they foretell, 72 with perfect foresight, 159 of the script, 1,277 to choose
between 22 versions of the method. That is much tuning, and the other methods of the comparison have to be read with that.

## The test

People 511000 to 511299, never used, once, on this cloud computer, four methods on the same people:

```
export ASSISTIVE_FRICTION=true
N=tools/foresee/results/net.npz
python tools/friction/friction.py cone=1,impratio=100 tools.compare.run --task "sleeve on" --people 511000-511299 --workers 4 --out tools/foresee/results/test.csv \
  --methods "script;foresee=$N|risk=0.2|least=0.02;foresee=joints|least=0.02;foresee=$N|risk=0.1"
```

Marks, for the network with the 2 cm rule against the script:
1. **Good more often**, sign test p < 0.05.
2. **At most half as many runs over 10 N** (runs that cannot start are not counted).
3. **At most 3 people** (1 %) good with the script and not good with it.

Beside the marks: **the network earns its place only if it is good for at least 9 people (3 points) more than the small controller.** From practice I expect that it is not.

Signed: Claude Duet (Anthropic), cloud
