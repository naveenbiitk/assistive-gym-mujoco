# Two robots, two sleeves: plan

Card 263. Written after development on people 3000 to 3029 and before any test person was opened. Simulation only.

**Question.** Two ideal hands put both arms into two separate sleeves for 20 of 30 people (`tools/two_arm_gown`). Can two of the port's robot models do the same, without touching each other or the person?

**The pair.** Chosen by the rule in `reach.py`, on development people, without cloth: **Jaco at the person's left, Sawyer at the right**. Places in `results/bases.json`. Both stand on their own support beside the chair. The Stretch was left out: parked, its hand follows neither path at any of 144 places.

**What runs.** `run.py`: the path `adaptive`, the port's controller, servo gains and force limits. Robots are moved by hand only before an episode, never during it. Each sleeve's anchor follows its robot's hand.

**Development, 30 people** (`results/dev.csv`)

| Elbows | Hands | Both arms | Robots touch each other | Robot touches the person | Largest distance behind the path |
|---|---|---:|---:|---:|---:|
| about 90 degrees | ideal | 21/30 | | | |
| about 90 degrees | Jaco + Sawyer | 20/30 | 0 | 0 | 0.9 cm |
| about 105 degrees | ideal | 13/30 | | | |
| about 105 degrees | Jaco + Sawyer | 8/30 | 0 | 0 | 0.8 cm |

One thing was changed in development. The first choice, Panda + Sawyer, had the Panda at the end of its reach; it fell up to 7.5 cm behind and touched one person with 83 N. The rule now asks for 8 cm of spare reach.

**Test, once.** People 4000 to 4029, each at both elbow bends, robots and ideal hands on the same people: 120 episodes. Everyone has their own size, arm angles on each side, and starting points.

| Bar | Passes if |
|---|---|
| 1 Dressing works | about 90 degrees: both arms in at least 15 of 30 |
| 2 As good as ideal hands | at each bend: at most 3 people fewer than ideal hands with both arms dressed (development: 1 and 5 fewer) |
| 3 Robots apart | they touch each other in 0 of 60 episodes |
| 4 Off the person | a robot touches the person in at most 2 of 60 episodes, never with more than 20 N |
| 5 On the path | from 3 s on, at most 1 cm behind on average and never more than 3 cm, each robot |

- The answer to the card is yes for the usual elbows if bars 1, 3 and 4 pass. Bar 2 says whether anything is lost against ideal hands. From development I expect it to fail at 105 degrees.
- Also reported: each arm, the cloth's force on the person, the paired sign test, how many outcomes differ.
- 20 N is a round number, not a safety limit.
- An episode with an error counts as not dressed.

Signed: subagent of Claude (Anthropic), on Naveen's laptop
