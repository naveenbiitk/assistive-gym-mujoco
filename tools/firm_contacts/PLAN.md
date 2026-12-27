# Card 512: do the five cloth tasks hold when the cloth can't sink into the body?

Written on 27 December before any run with firm contacts and a person. Used people only (446000 on); nobody of 500000 to 500299 or 620000 to 620299.

## What the plain cloth showed first (`cloth.py`)

- A contact's stiffness in MuJoCo goes with the mass it moves, and a cloth's points are light. By hand, the depth is pressure x (1 - d) x T^2 / (weight per area), d the contact's impedance and T its time. Today d = 0.95.
- **Firm** is d = 0.999, for the cloth's contacts and nothing else (`contact.py`): the same load sinks in 50 times less, 1 to 2 mm at most in these tests. Bare skin gives way by about as much or a little more, so firm is not "too hard" for a body.
- A tight cloth also needs a small physics step: a wave may cross at most one square of the mesh a step, h sqrt(weight per area / tension). For the sleeve at 0.005 s that is a tension of about 4 N per m of width. Soft contacts can hide what happens above it; so contact and step are changed apart.

## Runs

The one command with the methods, scenes and body of `tools/compare/final_plan.json` (branch of draft PR 180), usual body, dry skin. The same people in every cell. Nothing is tuned.

| | step of the final plan (sleeves and bib 0.005 s, blanket and towel 0.01 s) | half of it |
|---|---|---|
| today's contacts | A | D |
| firm contacts | B | C |

*Changed on 27 December before any run with firm contacts and a person: half the step in place of a quarter, because a run of sleeve off takes 50 s and not 10. By the rule above half the step holds 17 N per m in the sleeve, 128 to 180 in blanket, towel and bib. In both sleeves ten people also at a quarter.*

- **Methods:** in every task our script and the simple controller of the plan's main question. In both sleeves also PPO, plain copying and Diffusion Policy, as far as their files are in the repository.
- **People:** 446000 to 446099 (towel 446000 to 446059, three places each). A first look after 30; a cell that is too dear stops there, and that is written down.
- **A finer mesh** (squares half as wide, the same weight and stretch): at least 30 people a task, with the contact and step that the table shows to be right.

## How it will be read

- Good is the task's own rule with at most 10 N, beside it 15 N. The same people in pairs, two-sided sign test. Many comparisons: a single p under 0.05 is a hint, not proof.
- **A rate hangs on the contact** if C differs from A by 10 points or more and p < 0.05. Less than 5 points with 100 people counts as "no change seen", between that is open.
- **The order of the methods hangs on it** if script minus simple controller changes its sign, or the difference between A and C in that lead is 10 points or more.
- **B against C and A against D** say how much is the step and not the contact.
- **Cloth or script:** a lower rate with firm contacts is not yet the cloth's fault, because the scripts were tuned on soft ones. For the people who get lost: which rule broke (task not done, or force), where, and whether the simple controller loses the same people.
- A test on new people (630000 to 630299) only if a main question of the final test is left open by this.

*Added on 27 December after the first 18 people of sleeve on (firm contacts, the plan's step: our script 17 to 11 of 18):* a contact in between, d = 0.99, at half the step for both sleeves. By force the sleeve sinks in 4 mm today; with 0.99 it should be about 1 mm, with firm 0.1 to 0.3. Flesh under a sleeve gives way by roughly 1 mm (by hand: 1 kPa on 2 cm of tissue of 10 to 30 kPa: 0.7 to 2 mm), so 0.99 is the nearest to a person and firm nearest to a hard dummy.
