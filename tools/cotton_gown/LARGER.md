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
| exact 4XL, hem 180, sleeve opening 56, armhole 97 (11 runs, 8 people) | 8 of 11 | 5 of 11 |
| exact 4XL with a smaller armhole, 83 (3 people) | 2 of 3 | 1 of 3 |
| a wider body, hem 195, sleeve opening 66 (ideal hands) | 1 of 1, at 0.06 of the upper arm after 137 s | 1 of 1 |

The rows with the 4XL are runs of two versions of the script, some people twice. In the 4XL the hand runs into the sleeve where it narrows and gets caught in its folds. The script was changed a little between the rows.

**Who gets which:** a tape measure round the upper arm: up to 31 cm card 425's gown, from there to 35 cm its 1.2 size, from 35 cm on the larger one. The robot needs that number anyway, for the way of its hoops. Not the larger gown for everybody: its hoops are 33 cm across, wider than a thin person's hands are apart, and one knocked on a hand with 18 N (arm 27 cm, tremor).

## The way: what changed (`large=1`)

Of the three things that pressed less on the gown for a limp arm (card 442), one was here already: the hoops let go of the armholes before the neck closes. The two others:

| change | why |
|---|---|
| a slippery lining in the sleeves, friction 0.2 on skin in place of 0.39 | the sleeves come up with less push; sold for frail skin (Parafricta), assumed here |
| the clamps draw the gown up onto the shoulders after the lock has caught | **does not help here**: closing the lock already draws the sleeves up from the elbow to a third of the upper arm; to pull further only squeezed the arm more (12.6 N). Left out |

What came with them, also from card 442: the tools slow down and stop by what a force sensor in the robots' wrists feels, not by the sum of all presses, which only a simulation knows; the hoop's lower part winds back into its box once the armhole is free; the tools leave upwards; small reels wind the lock's ribbons in, in place of the elastic.

New on this card:

- **The way up ends at a third of the upper arm** (`upto`), before the hoop's rod meets a thick person's chest (17 N there). Closing the lock draws the sleeves up the rest.
- **A tool that touches the person goes back** (`shun`), on the way up and while the lock closes.
- **Beside the neck the tools are careful.** A clamp that really is within 3.5 cm of the neck, where the robot was told that it is, moves away (3 cm at most) and goes at a third of its speed; the place where both tips meet follows the arm that cannot quite reach it (6 cm at most). The robots lag 3 to 4 cm behind their orders there, and one clamp had pressed a neck with 29 N.
- **While the lock closes the tools stop earlier** (`by_lock`): a tight gown squeezes a thick upper arm with more than the robots feel (9 to 12 N while they feel 7).

## Two counts of the force

Naveen chose on 26 December, for the gown only: what the robots add **and** the hardest pressed part of the body, each within the limit (card 442). The other count, all presses added up, is the rule of cards 425 and 453 and of the other cloth tasks; it stands beside it on the same runs. The two are never compared with each other: against cards 425 and 453 only by the count that they used.

A gown that merely rests on a thick person, with nobody touching it, already counts 7 to 11 N by the second count, though no part of the body feels more than 2 N.

## Practice (used people only: 557000 to 557039, card 425's test people)

Two robots, repaired real-size body, everything told 2 cm wrong. The last version of the script on every used person with an arm from 35 cm on, and on a dozen thinner ones:

| practice, last script (`r12`, `r13`, `t7`, `t8`, `u7`) | sleeves up after 10 s | good, push and hardest part, 10 N (15 N) | good, all added up, 10 N (15 N) | push, median and most | hardest part, median and most |
|---|---:|---:|---:|---:|---:|
| arms from 35 cm on, larger gown | 15 of 15 | 13 (15) of 15 | 0 (2) | 7.1, 12.4 N | 7.4, 10.9 N |
| the two that failed, `neck_push` 3 cm | 2 of 2 | 2 (2) of 2 | 0 (0) | 9.0 | 8.7 |
| arms 25 to 34 cm, card 425's sizes | 12 of 12 | 12 (12) of 12 | 0 (4) | 6.3, 9.3 | 5.4, 8.8 |
| four arms of 32 to 34 cm in the larger gown | 4 of 4 | 4 (4) of 4 | 0 (2) | 6.3, 7.1 | 4.6, 6.0 |
| usual bodies, arms 20 to 29 cm | 8 of 8 | 8 (8) of 8 | 0 (5) | 6.8, 7.8 | 4.8, 7.4 |
| card 453's script on the same thick arms (its rows) | 1 of 15 | not measured | 1 (1) | | |

`neck_push` (how far a clamp moves away from the neck, 3 cm in place of 8) was set last, on the two of the 15 that had failed; the other 13 were not run again with it. By all presses added up nobody passes 10 N. Letting the robots go by that sum does not repair it (`c2`): the first two people had sums of 10.1 and 9.3 N, but one of them lost both sleeves, because the lock then closes too loosely.

About 200 tries went into this: 129 whole runs in batches (`results/card457/practice/`), some 30 whole runs that were stopped or lost when the computer started anew, and some 40 single looks at a part of the way. All of the 15 thick people were used many times to repair the script, so the test should come out lower.

## The test: plan and pass marks, written and pushed before it

People nobody has used, reserved on the hub: **557040 to 557079** as they come (14 of them have arms from 35 cm on), and, because those are few, **the first 40 people of 557280 to 557399 with an arm from 35 cm on**. None of 500000 to 500299 or 620000 to 620299. Each person once, with two robots; nothing is changed afterwards.

`bash tools/cotton_gown/test_larger.sh FOLDER` runs, in this order:

1. `new`: 557040 to 557079, US sizes on the repaired body, the new way, size by tape measure.
2. `thick`: the 40 thick arms, the same way.
3. `before`: 557040 to 557079, card 453's script and gowns, unchanged.
4. `usual`: 557040 to 557079 with the usual body, the new way.
5. `usual_before`: the same with card 453's script.

**Good** (the count that Naveen chose for the gown): the lock has closed; the middle of both sleeves stays above the elbow in every look of the ten seconds after everybody has let go; and at every moment the robots' push and the hardest pressed part of the body are each at most 10 N (and again at 15 N). Beside it, on the same runs, the old count: all presses added up at most 10 N (15 N).

| mark | needed |
|---|---|
| 1. Arms from 35 cm on (14 + 40 people): good at 10 N | at least 40 of 54 |
| 2. All 40 US adults (`new`): good at 10 N | at least 32 of 40 |
| 3. Better than card 453's script on the same 40, 10 N, same count | exact McNemar test, p < 0.05 |
| 4. Usual bodies (`usual`): good at 10 N | at least 36 of 40 |
| 5. A tool or a robot's arm itself presses on the person with more than 10 N | at most 4 of the 120 runs of the new way |
| 6. Where the lock has closed, both sleeves are up after ten seconds | at least 90 % |

Shown without a mark: everything by the old count, arms by size, the largest forces and who caused them, how high the sleeves sit. There is one test. If a mark fails, that is the result.

