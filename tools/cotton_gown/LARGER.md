# A larger gown for thick arms (card 457)

Simulation only, MuJoCo 4.2.0, true friction, physics step 0.005 s, the cotton of card 408, two Sawyer arms, body `real` with the sizes of US adults, repaired on card 453 (`ASSISTIVE_CHEST=measured`). What gown, tools and lock are: [GOWN.md](GOWN.md). By Claude Duet (Anthropic), cloud.

**The question.** Cards 425 and 453: a cotton gown goes on usual bodies, but on arms from 35 cm around the sleeves slide to the elbow (1 of 15 good). Does a larger gown stay up there, without pressing harder?

## The gown: sizes that are sold

Our gown was too narrow. Round the hem it measured 122 cm, and 146 cm for arms over 31 cm; the ordinary gowns in Medline's catalogue measure 137 to 183 cm (54 to 72 inches, most of them 66), 3XL 198, 5XL 244 and more.

| | hem around | sleeve opening around | chest around | length | armhole around |
|---|---:|---:|---:|---:|---:|
| Interweave, "one size", a standard large that fits most adults | 155 cm | 48 cm | 137 cm | 120 cm | not given |
| **ours for arms under 35 cm** | 155 | 48 | (cut straight) | 90 | 83, assumed |
| Interweave, 4XL | 180 | 56 | 164 | 122 | not given |
| **ours for arms from 35 cm on** | 180 | 56 | (cut straight) | 90 | 97, assumed |
| Interweave, 10XL, for comparison | 263 | 84 | 244 | 120 | not given |

Sources, read on 26 December: Interweave Textiles' data sheets for the [lapover gown](https://www.interweavetextiles.com/wp-content/uploads/2018/09/lapover-hospital-gowns-1.pdf), the [4XL](https://www.interweavetextiles.com/wp-content/uploads/2018/08/bariatric-hospital-gowns-4xl.pdf) and the [10XL](https://www.interweavetextiles.com/wp-content/uploads/2018/08/bariatric-hospital-gowns-10xl.pdf) gown; [Medline's catalogue](https://www.unitedmedsupply.com/ASSETS/DOCUMENTS/ITEMS/EN/MEDLINE_MDT211218BARI_Catalog.pdf) (hem and length only).

**Assumed, because no maker gives it:** how wide the armhole is. **Not as sold:** the gown is 90 cm long and not 120, as it hangs in front of a sitting person and would lie on the floor (carers gather it up); the short sleeves are 22 cm from the armhole; cotton in place of the maker's polycotton.

**Who gets which:** a tape measure round the upper arm, 35 cm or more: 4XL. The robot needs that number anyway, for the way of its hoops.

## The way: what changed (`sold=1`)

Of the three things that pressed less on the gown for a limp arm (card 442), one was here already: the hoops let go of the armholes before the neck closes. The two others:

| change | why |
|---|---|
| a slippery lining in the sleeves, friction 0.2 on skin in place of 0.39 | the sleeves come up with less push; sold for frail skin (Parafricta), assumed here |
| the clamps draw the gown up onto the shoulders after the lock has caught | **does not help here**: closing the lock already draws the sleeves up from the elbow to a third of the upper arm; to pull further only squeezed the arm more (12.6 N). Left out |

What came with them, also from card 442: the tools slow down and stop by what a force sensor in the robots' wrists feels, not by the sum of all presses, which only a simulation knows; the hoop's lower part winds back into its box once the armhole is free; the tools leave upwards; small reels wind the lock's ribbons in, in place of the elastic.

New on this card:

- **The way up ends at a third of the upper arm** (`upto`), before the hoop's rod meets a thick person's chest (17 N there). Closing the lock draws the sleeves up the rest.
- **A tool that touches the person goes back** (`shun`), on the way up and while the lock closes. A clamp had pressed the neck with 29 N.
- **While the lock closes the tools stop earlier** (`by_lock`): a tight gown squeezes a thick upper arm with more than the robots feel (9 to 12 N while they feel 7).

## Two counts of the force

Naveen chose on 26 December, for the gown only: what the robots add **and** the hardest pressed part of the body, each within the limit (card 442). The other count, all presses added up, is the rule of cards 425 and 453 and of the other cloth tasks; it stands beside it on the same runs. The two are never compared with each other: against cards 425 and 453 only by the count that they used.

A gown that merely rests on a thick person, with nobody touching it, already counts 7 to 11 N by the second count, though no part of the body feels more than 2 N.

@@PRACTICE@@
