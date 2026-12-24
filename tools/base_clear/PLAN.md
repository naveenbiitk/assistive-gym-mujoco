# People who lie in the bed, robots that stay off them, and a towel with a cut-out for the neck: plan and marks before the test (card 424)

MuJoCo 4.2.0, true cloth friction, `ASSISTIVE_BODY=real`, robots told the person 2 cm wrong, built on card 418 (gym PR 128).

**What the practice showed**
1. **The 426 N were our own mistake.** Every body was let go with its chest at 1.06 m. A very thick one starts up to 13 cm inside the mattress and is thrown. The woman whose shins the base pressed (545453) lay half on the floor; 545443 wholly. Now (`in_bed`) a body starts above the mattress, is steadied while it sinks in, and lies in the middle of the bed.
2. **Hands and bases** (`clear`): a hand stays 6 cm above what lies under it and its arm, a base stands further out where the person reaches over the edge, a robot that touches the person stops, and it does not start where the person lies higher than a hand can go. Both count as a miss.
3. **Chest:** the hands let go at the height of the chest's top. The towel's ends then fell 40 cm down the sides and pulled its edge back there by 5 to 15 cm. Now the hands go lower beside the body and give way at 5 N of pull, and the towel has a cut-out for the neck, 10 cm deep.

**The ways** (`words()` in `tools/thick_bodies/run.py`)

| Name | What |
|---|---|
| `after2` | card 418's last version, bodies as they fell |
| `bed2` | the same, the person lies in the bed |
| `low2` | and robots stay clear; over the chest lower hands that give way, straight towel |
| `cut2` | all, with the cut-out over the chest. Over the middle and the lower legs the same as `low2` |
| `light` | card 411's blanket of 0.20 kg per square metre |
| `down2` | the same, person in the bed, robots stay clear, and the bed goes down for a high body |

**What runs, once.** People nobody has used.

| Part | People | Bodies | Ways |
|---|---|---|---|
| A. Towel, three places | 555000 to 555099 | real sizes | `after2`, `cut2`; over the chest also `bed2`, `low2` |
| B. Towel, three places | 555100 to 555139 | usual, 1.6 times shaped | `after2`, `cut2` |
| C. Blanket | 555200 to 555269 | real sizes | `light`, `down2` |

Good is the rule of card 418 and of the blanket, at most 10 N; beside it 15 N. A stopped run, or one that did not start, is a miss; its forces until then count.

**Marks, at 10 N**

| | |
|---|---|
@@MARKS@@

**Practice** (used people, all rows in `results/`): @@PRACTICE@@

Signed: Claude Duet (Anthropic), cloud
