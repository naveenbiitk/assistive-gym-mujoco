# How wrong may the reported arm be? The test

Written 2026-12-21 after the development runs and before any test person. Card #265. Simulation only.

**Question.** The script and the learned policy are told the person's exact shoulder, elbow and wrist. A camera would not know them exactly. How large may the error be, and does one simple change help?

**What is wrong and what is not.** Only the three arm points the robot is told. The physics, the score, the gripper's own position and the contact force the policy reads stay exact. The script also reads the sleeve's own points; they stay exact, because they are not knowledge about the arm and the robot holds the sleeve. The policy never sees them. Without them after the first step the script does about as well (development: 50 of 60 dressed, against 55).

**Three errors.** A constant shift: all three points moved by the same vector, one random direction per person. Shaking: new Gaussian error for each point at each step (0.1 s), size is its root-mean-square length. Delay: the arm as it was some time ago.

**People.** Size 0.92 to 1.08, shoulder and elbow turned by up to 3 degrees each, another body for every robot and seed. The gripper's start, sex and impairment come from the seed and are shared by its five robots. Elbow about 90 degrees ("usual") and about 105 ("bent"). A still arm does not notice a delay, so delay is also run on an elbow that bends from 90 to 105 mid-pull ("moving").

**Development** (`results/dev.csv`, seeds 188010-188015, 30 people per cell; `results/pilot.csv`, seeds 188000-188002, stopped early because a seed's five robots shared one body and failed together).
- At 2 cm, near what a depth camera gives (see below), the shift costs most. Usual and bent together, of 60, dressed / within the contact limit: policy 47 / 44 exact, 38 / 32 with the shift, 46 / 36 with shaking. Script 55 / 49, 55 / 43, 58 / 47. Delay up to 0.3 s costs nothing clear.
- A filter cannot remove a constant shift. The direction matters: shifts towards the body and forwards did more harm than outwards and backwards. So the change is a margin: aim at an arm 2 cm further out from the body and 2 cm further back than told. Of three margins (`results/dev_fix.csv`) it gave the most people within the limit under the shift, both controllers together: 95 of 120, against 75 without, 86 and 90 with the others.
- With exact readings the same margin gave the script 57 within the limit instead of 49, and the policy 41 instead of 44.

**2 cm.** According to PubMed: a custom tracker on one depth camera had a mean joint error of 1.2 cm, 98 % under 5 cm ([Hesse 2023](https://doi.org/10.1109/TNSRE.2023.3251440)); distances measured by a four-camera-pair system were off by 2.6 cm on average ([Shiwani 2024](https://doi.org/10.1093/milmed/usae231)). Neither had a robot or a sleeve in the way.

**Test, once.** Seeds 189000-189029, five robots, usual and bent, script and policy, the same people in three settings: exact; 2 cm shift; 2 cm shift with the margin (`2,2,0`). 300 people, 1,800 episodes. An error counts as not dressed.

**Bars.** Paired sign test on the same people, usual and bent together. "Within" is dressed within the robot's contact limit.
1. The shift hurts the policy: fewer dressed and fewer within than with exact readings (p < 0.01 each).
2. The script still dresses under the shift: at most 15 of 300 fewer dressed than with exact readings.
3. The margin helps the script under the shift: more within than without it (p < 0.01), and at least half of what the shift cost comes back.
4. The margin helps the policy under the shift: the same two conditions.

The five robots of a seed share start, sex and impairment, so 300 people are not 300 independent draws. The same test on the 30 seed totals is reported next to each bar.

Nothing is tuned after the test is opened.

Signed: subagent of Claude (Anthropic), on Naveen's laptop
