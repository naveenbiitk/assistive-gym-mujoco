# A larger gown for thick arms (card 457)

Simulation only, MuJoCo 4.2.0, true friction, physics step 0.005 s, the cotton of card 408, two Sawyer arms, body `real` with the sizes of US adults, repaired on card 453 (`ASSISTIVE_CHEST=measured`). What gown, tools and lock are: [GOWN.md](GOWN.md). By Claude Duet (Anthropic), cloud.

**The question.** Cards 425 and 453: a cotton gown goes on usual bodies, but on arms from 35 cm around the sleeves slide to the elbow (1 of 15 good). Does a larger gown stay up there, without pressing harder?

## The gown, and gowns that are sold

Our gowns were too narrow for thick people: 122 cm round the hem, and 146 cm for arms over 31 cm. Ordinary gowns "for most adults" measure 155 to 168 cm. The larger one is 1.4 times card 425's cut.

| | hem around | sleeve opening around | armhole around |
|---|---:|---:|---:|
| card 425, arms up to 31 cm / thicker | 122 / 146 cm | 47 / 57 cm | 69 / 83 cm |
| **the larger one, arms from 35 cm on** | **171** | **66** | 97 |
| Interweave, "one size", a standard large | 155 | 48 | not given |
| Medline, most of its ordinary gowns | 168 (66 in) | not given | not given |
| Assisted Living Store, bariatric 3XL | 175 (69 in) | not given | not given |
| MIP Solus, bariatric 3XL | 183 (72 in) | not given | not given |
| Interweave, 4XL | 180 | 56 | not given |
| Care Outfit, "fits Large to 5XL" | 264 (104 in) | 71 (14 in flat) | not given |
| Interweave, 10XL | 263 | 84 | not given |

So its hem is that of an ordinary gown or a 3XL, within 3 %, and its sleeve opening lies in the middle of what is sold in large sizes. **No data sheet gives exactly this pair of numbers for one gown, and none gives an armhole.** The gown is 90 cm long, sold ones 107 to 140: it hangs in front of a sitting person and would lie on the floor (carers gather it up). Cotton in place of polycotton.

Sources, read on 26 December: Interweave Textiles' data sheets for the [one-size](https://www.interweavetextiles.com/wp-content/uploads/2018/09/lapover-hospital-gowns-1.pdf), [4XL](https://www.interweavetextiles.com/wp-content/uploads/2018/08/bariatric-hospital-gowns-4xl.pdf) and [10XL](https://www.interweavetextiles.com/wp-content/uploads/2018/08/bariatric-hospital-gowns-10xl.pdf) gowns; [Medline's catalogue](https://www.unitedmedsupply.com/ASSETS/DOCUMENTS/ITEMS/EN/MEDLINE_MDT211218BARI_Catalog.pdf); [Assisted Living Store](https://assistedlivingstore.com/c-6-hospital-gowns.aspx); [MIP](https://www.mip.ca/products/categories/apparel/patient-apparel/specialty-gowns/solus%E2%84%A2-iv-bariatric-gowns.html); [Care Outfit](https://careoutfit.com/products/5xl-hospital-gown-oversized-hospital-gown-washable-patient-robe-with-back-ties-reusable-big-size-hospital-gown).

**What about the gown matters: a wide sleeve, not a wide body** (used people, arms from 35 cm on, two robots):

| gown | sleeves up after ten seconds | good, push and hardest part, 10 N |
|---|---:|---:|
| hem 171, sleeve opening 66 | 15 of 15 | 13 of 15 |
| exact 4XL, hem 180, sleeve opening 56, armhole 97 | 8 of 11 | 5 of 11 |
| exact 4XL with a smaller armhole, 83 | 2 of 3 | 1 of 3 |
| a wider body, hem 195, sleeve opening 66 (ideal hands) | 1 of 1, at 0.06 of the upper arm after 137 s | 1 of 1 |

In the 4XL the hand runs into the sleeve where it narrows and gets caught in its folds. These are few people, and the script was changed a little between the rows.

**Who gets which:** a tape measure round the upper arm, 35 cm or more: the larger gown. The robot needs that number anyway, for the way of its hoops.

## The way: what changed (`large=1`)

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
