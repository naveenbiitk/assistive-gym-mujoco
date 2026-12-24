# Diffusion Policy that copies our scripts: plan and marks

Hub card #393. MuJoCo 4.2.0, simulation only, true friction (`ASSISTIVE_FRICTION=true`), at most 10 N on the person. The towel's part was written and pushed before anybody of the test was opened; the sleeve's part follows below before its own test.

**Question.** Does the method that nearly every cloth benchmark includes learn our tasks from the script's runs, and what does the diffusion add to plain copying?

**The learned methods** (`net.py`, `learn.py`, `drive.py`). All sense what the script senses, as numbers (the person 2 cm from where the person is), and all have the same network: three residual blocks, 384 wide, about a million weights. Each makes a plan of 16 orders, carries out 8 and plans anew. They learn only from the script's good runs.

| Name | What it learns |
|---|---|
| `copy` | Plain copying: the script's next 16 orders in one go |
| `diffusion` | Diffusion Policy (Chi and others 2023): to clean a plan that noise has spoiled. A plan starts as pure noise and is cleaned in 16 steps |
| `diffusion`, one step | The same trained network, but the noise is cleaned in a single step. It shows whether the many steps matter or only the training |

- Data: the first 200 good runs, and all good runs of 2,700 (as many runs as the network of #344 had; for the towel 2,276 of them, the last 30 people are kept back to measure the distance from the script). Three trainings each, all reported.
- Trained in plain numpy on one core of a cloud computer (15 to 30 minutes each). The laptop's graphics card was not needed.
- **Not the paper's network.** The paper uses a 1D U-Net or a transformer and lets the network predict the noise. Here the body is a plain residual network and it predicts the clean plan: with 200 runs, predicting the noise was good for only 26 of 45 practice runs against 40.

**Tries used for the choice of settings** (towel, 200 runs, one training each, 45 used runs a try, `results/practice_towel.csv`)

| Diffusion | Good of 45 | Plain copying | Good of 45 |
|---|---:|---|---:|
| predicts the noise | 26 | one order at a time | 26 |
| **predicts the clean plan** | **40** | 16 orders | 31 |
| the same, plans anew after 4 | 40 | the same, plans anew after 4 | 29 |
| the same, one cleaning step | 38 | squared error | 27 |
| the same, noise on the senses | 35 | 4,000 steps instead of 10,000 | 31 |
| | | **noise on the senses, 0.1** | **35** |
| | | noise on the senses, 0.3 | 35 |

The script had 38 of these 45. The settings in bold were kept for both tasks. 45 runs cannot tell 40 from 35, and on 45 other practice runs the lead was smaller:

| 45 other practice runs, towel | Good |
|---|---:|
| script | 91 % (41 of 45) |
| copy, all runs (one training) | 91 % (41 of 45) |
| diffusion, all runs (one training) | 87 % (39 of 45) |
| diffusion, 200 runs, one step (one training) | 84 % (38 of 45) |
| diffusion, 200 runs (two trainings) | 80 % (72 of 90) |
| copy, 200 runs (two trainings) | 74 % (67 of 90) |

## Towel: the test, once

People 513000 to 513099, each with the towel on the chest, the middle and the lower legs: 300 runs for the script and for each of the 15 networks. Body with real legs, cloth 0.45 kg per square metre, friction 0.45 on the person and 1.0 on the mattress. An error or a stopped run is a miss.

Differences are in points, averaged over the three trainings, with a 95 % range from drawing the 100 people anew (`table.py`).

**Marks**
1. Learned as well as shown: `diffusion` from all runs at most 5 points behind the script.
2. Little is enough: `diffusion` from 200 runs at most 10 points behind the script.
3. Diffusion adds something when there is little to learn from: from 200 runs at least 5 points better than `copy`, the whole range above 0.
4. And also with much: from all runs at least 5 points better than `copy`, the whole range above 0. Practice says no.
5. More runs pay: `diffusion` from all runs at least 5 points better than from 200, the whole range above 0.
6. Not rougher: `diffusion` from all runs presses with more than 10 N at most 3 points more often than the script.

A mark that is missed stays missed. Nothing is tuned or run again after the test.

Signed: Claude Duet (Anthropic), cloud
