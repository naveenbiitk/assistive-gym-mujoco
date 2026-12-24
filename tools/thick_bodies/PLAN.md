# Thick bodies: sleeve off, towel and bib. Plan and marks before the test (card 418)

MuJoCo 4.2.0, simulation, `ASSISTIVE_FRICTION=true`, 24 December 2026. Tubes for the sleeve, `ASSISTIVE_BODY=real` for towel and bib. Robots are told the person 2 cm wrong.

**Question.** Card 396: people 1.3 and 1.6 times thicker lose 48 and 73 points when the sleeve comes off, 20 and 41 with the towel, 36 with the bib (1.6 times). Is it the body, or is it us?

## What was found on used people

| | Cause | Repair |
|---|---|---|
| **Sleeve off** | 1. The task puts the sleeve on with an old script first. At 1.6 times it was often not on. 2. The cuff's back side stays hooked behind the elbow while the hand pulls its top along the forearm. The cuff stretches from 48 to 150 cm round and presses with 22 to 25 N. | 1. Put it on with the script of card 411 (`new2`). 2. First take the cuff at its outer back side, bring it straight on past the tip of the elbow (18 cm), 10 cm along the forearm, let go. Then as before (`heel`). |
| **Towel, chest** | 1. The towel gets slack while the hands go down. It falls in folds, and the folds move the edge by 4 to 7 cm when the hands let go, or it slides back. 2. Broad shoulders reach up beside the neck: with the edge 6 cm below the chin up to 15 % of the chest stay bare whatever the hands do. | The hands start to go down 8 cm early and bring the edge to its place on the way down, looking at it all the time. The distance to the chin is 4 cm, down to 5 mm where the body needs it. |
| **Towel, middle** | People on their side lie up to 1.28 m high, a Stretch reaches 1.115 m. The towel is dragged over them. | The bed goes down by what is missing, 25 cm at most, from 5 cm on. Hands let go 40 instead of 30 cm over the mattress there. |
| **Bib** | **The body was wrong.** The gym makes neck and shoulders as many times thicker as the belly. At 1.6 times a man's neck was 60 cm round and his shoulders stood at his chin. | None in the script. Neck and shoulders now grow as measured ones do. |

**The bodies.** One percentile is drawn for a person, and each part takes it from its own table (`sizes.py`): upper arm and waist from the CDC (2015-2018), neck from Framingham, shoulders from the skinfold under the shoulder blade, legs from the calf (CDC 2003-2006). A waist from 73 to 130 cm (women) and 78 to 133 cm (men), a neck of at most 39 and 45 cm. *Shaped* means: so many times thicker, but neck and shoulders grow by 0.3 and 0.17 of that. The sleeve needs only the arm: the draw of card 411.

**Two mistakes of our own on the way:** the shoulder end of the sleeve was tied to places 1 m beside its points, so it moved when the arm turned (found by card 408, repaired here for `new2`). And card 396's bib and chest rows for thick people measured shoulders that no one has.

## Practice, used people (tuned on them, so too good)

| Good, 10 N | Before | After | Ideal hands |
|---|---:|---:|---:|
| Sleeve off, real arms | 3 of 15 | 14 of 20 | 14 of 20 |
| Sleeve off, 1.6 times | 0 of 7 | 10 of 17 | 11 of 17 |
| Sleeve off, usual arm | 13 of 18 (new start, old way) | 16 of 18 | |
| Towel chest, real bodies | 6 of 21 | 15 of 21 | 13 of 21 |
| Towel chest, 1.6 times shaped | 0 of 21 | 8 of 21 | 7 of 21 |
| Towel chest, usual / short | 18, 14 of 21 | 21, 19 of 21 | |
| Towel middle, real / 1.6 shaped | 11, 6 of 13 | 17, 14 of 21 | 17, 15 of 21 |
| Towel lower legs, real / 1.6 shaped | 13, 10 of 13 | 19, 17 of 21 | 20, 17 of 21 |
| Bib, real / 1.6 shaped / 1.6 as in card 396 | 23, 24, 13 of 24 | the same script | 24, 24 of 24 |

The ideal hand told the arm exactly does no better than the robots: the sleeve needs nearly all of the 10 N when the hand brings its ends past the elbow, 70 % is what this way gives.
The chest at 1.6 times does not reach 70 % even with ideal hands on this path: written down, not tuned further.

**Tries.** Towel: 19 variants. Sleeve: 9. Bib: none. 1653 practice runs, all in `results/practice_*.csv`. Dropped: hands that simply go on by 4 to 12 cm (covers the face), following the edge without starting early (same), the sleeve without first bringing its shoulder end down (no gain).

## The one test

New people, each once per row, before and after on the same ones. Nothing is changed after it starts.

| | People | Rows |
|---|---|---|
| Sleeve off, real arms | 545000 to 545099 | as card 396; new start only; new start and repair |
| Sleeve off, usual, 1.3, 1.6 times | 545100 to 545159 | as card 396; new start and repair |
| Towel, three places, real bodies | 545200 to 545269 | before, after |
| Towel, usual, 1.3 and 1.6 shaped; chest also 1.6 as in card 396, and short | 545270 to 545309 | before, after |
| Bib, real bodies | 545310 to 545409 | the script |
| Bib, usual, 1.3 and 1.6, both also shaped | 545310 to 545359 | the script |

**Counted** at 10 N and, from the same runs, at 15 N (Naveen, 24 December, card 389). A run that stops is a miss. Before against after goes over all people (a sleeve that was not on is a miss); beside it the rate of those with the sleeve on, as in card 396. Sign test.

| Mark, at 10 N | |
|---|---|
| S1. Sleeve off, real arms, sleeve on at the start | at least 60 % good |
| S2. Sleeve off, real arms, all people | at least 25 points more than before, p < 0.001 |
| S3. Sleeve off, 1.6 times, sleeve on at the start | at least 50 % |
| S4. Sleeve off, usual arm, all people | at most 5 points worse than before |
| T1. Towel on the chest, real bodies | at least 60 %, 25 points more, p < 0.001 |
| T2. Towel, all three places, real bodies | at least 75 % |
| T3. Towel, usual bodies, all three places | at most 3 points worse |
| B1. Bib, real bodies | at least 85 % |
| B2. Bib, 1.6 times: shaped against card 396's body | at least 25 points more |

Signed: Claude Duet (Anthropic), cloud
