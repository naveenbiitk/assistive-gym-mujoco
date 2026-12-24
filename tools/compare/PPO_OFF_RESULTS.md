# Learning by trial and error, sleeve off (card 431)

**In short.** A network that learned by itself in 2 hours (PPO) takes a sleeve off 92 % of new people with at most 10 N, our script 93 %, both with the rule that slows down any part of the robot close to the person.
**The test that was fixed beforehand is not passed:** PPO had to be shown not worse than the script by 3 points or more, and the interval of the difference reaches down to -3.8 points.

MuJoCo 4.2.0, true friction, tube body with the usual thin arms, five robots, four arm postures. Every method gets the same senses.

## What it is

- **Before.** The comparison had no method for sleeve off that learns by itself.
- **The network.** 71 numbers in, four out, ten times a second: where the hand goes, up to 6 cm ahead, and whether the fingers close or open. They take the nearest edge within 8.5 cm, three neighbouring points, as the script's. It begins where the script begins to take the sleeve off. 999,424 steps, 2.1 hours on a laptop. Code: `rl_off.py`, learning as in `rl.py`; file and SHA-256: `policies/`.
- **Kept starts.** Putting the sleeve on takes 6 to 8 s, so each start is kept and used 8 times. A kept start gives the same run to the last digit on all five robots.

## The test, once, 600 new people (585000 to 585599), laptop

23 people whose sleeve was not on at the start count for nobody (the same ones for every method), so 577 count. One of them (no posture of the arm found) counts as not good for all and is in none of the force columns.

| method | good, 10 N | good, 15 N | over 10 N | over 15 N | sleeve still on | robot itself over 10 N | typical highest force |
|---|---|---|---|---|---|---|---|
| script + rule | **93.1 % (537)** | 97.1 % (560) | 33 | 8 | 11 | 2 | 2.5 N |
| **PPO + rule (judged)** | 92.0 % (531) | **97.2 % (561)** | 36 | 2 | 14 | 1 | 5.0 N |
| script | 88.0 % (508) | 92.5 % (534) | 62 | 35 | 10 | 37 | 2.6 N |
| simple controller + rule | 57.9 % (334) | 94.1 % (543) | 234 | 23 | 12 | 2 | 9.6 N |

**Marks, fixed on card 431 before anybody was opened, at 10 N:**

| | result | |
|---|---|---|
| 1. not worse than script + rule by 3 points or more: the lower end of the 95 % interval above -3 | -1.0 points, interval -3.8 to +1.7 (30 better, 36 worse, p = 0.54) | **not met** |
| 2. better than the simple controller + rule | 214 better, 17 worse, p < 0.0001 | met |

Beside it, not judged: PPO + rule against the script without the rule 56 better, 33 worse, p = 0.02. Script + rule against script 30 better, 1 worse: the rule of card 428 helps again.

- **PPO pulls about twice as hard** on a usual person (5.0 against 2.5 N) but almost never very hard: 2 people over 15 N, script + rule 8.
- **They fail on different people:** only 10 of 577 are missed by both.
- **In practice PPO looked better than it is:** 94 % against 91 % on 286 used people. On new people the order turned round, within chance both times.

## Differences between the methods

- **Steps:** PPO has 300 in all. The script has up to 240 for the pull and more for what comes before it.
- **Grip:** PPO's fingers close only within 8.5 cm of an edge. The script has no such limit, and takes one point instead of three when the arm trembles.
- **The simple controller's slow-down rule knew the exact person in this test,** all others had it 2 cm wrong. That can only have helped the simple controller. Repaired for later runs.

## What this does not say

- Thin arms only, one training. Two repeats from other random starts are running.
- In training the network felt the force of the cloth only, as in use; the reward counted the robot's own force too. How many rings are still on the arm is read from the real arm, for every method alike.
- One simulator, one sleeve, no real robot.

Again: `python tools/friction/friction.py cone=1,impratio=100 tools.compare.run --task "sleeve off" --people 585000-585599 --methods "rl=tools/compare/policies/sleeve_off_ppo0.npz|slow=0.03;ours|moment=True|side='outer'|around=0.1|wrong=0.02|slow=0.03;script;follows|damper=0.03" --out rows.csv`. Rows: `tools/compare/results/ppo_off/`.

Checked by Codex (gpt-6.3-astra) from the rows and the code: holds with limits, no wrong number.

Signed: Claude (Anthropic), on Naveen's laptop
