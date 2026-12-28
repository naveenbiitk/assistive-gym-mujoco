# People on their side: plan and marks before the one test (card 510)

Written on 28 December 2026, before any run on the new people. MuJoCo 4.2.0, true cloth friction, `ASSISTIVE_BODY=real`, `ASSISTIVE_CHEST=measured`, two Stretch robots, blanket `bath70` (1.8 x 2.3 m, 0.195 kg per square metre, 0.81 kg), net of 10 cm.

**Question.** Card 493's path leaves the blanket on the face, or presses with more than 10 N, for a few people on their side. Does a small repair make that rarer, without covering people less?

## What the practice showed (used people only)

- **Contact.** Card 493 ran with the soft contact of that time. Here the cloth meets the person as a measured arm gives way (card 513, `ASSISTIVE_CLOTH_SKIN=arm`), at half the step (0.005 s). The 13 hardest people of card 493 do worse with it: 15 of 26 runs fail by face or force, 7 of them stopped. Of 54 others, drawn at random, one does (10.9 N).
- **Cause.** The robots' hands go no higher than 1.115 m, and a person on the side lies as high. So the blanket's sagging front edge hooks on the raised arm or drags over the hip while the hands go on. The pull grows to 5 to 12 N on a hand; then the cloth comes free and springs over the head, or a robot is pulled into the bed. Ideal hands on the same way do it too (7 of 13).
- **Repair, two changes, on the side only.** `lower` = `bed_side=0.2|tug=(2.5,0.04,0.1)`: the bed goes down by up to 20 cm in place of 12 for them (mattress top at least at 0.56 m), and the hands stop earlier the harder caught cloth pulls. People on the back run as in card 493, step for step.
- 28 runs of the hardest people: no face, one press over 10 N (10.9). The 54 others: none. Very thick ones on dry skin end barer.
- **Tries:** 9 ways on used people (bed 0.2 and 0.3, the latter also with ideal hands; loosening the cloth; following the edge down; card 450's stops for the back; the stop by pull with and without a cap). All rows are in `results/`.

## The test

- **People:** 400 new ones on their side, 750000 to 750466 with real US sizes and 751000 to 751467 with the usual body (200 each: every seed there whose pose is left side, right side or curled up). Half on dry (0.45), half on moist skin (0.65), one skin a person. Old path (`stays`) and new path (`stays|lower`), 800 runs. One run each, results are read only at the end.
- **Why 400:** from the practice about 4 in 100 runs fail by face or force with the old path and at most 1 in 200 with the new one. 400 people then show it with 86 to 96 % chance; 200 would have 43 to 65 %. If the old path fails in only 3 of 100, the chance is 72 %.
- A run fails **by face or force** when the face counts as a miss (over 2 % of the head after letting go, or over 10 % at any time), or cloth or robot press the person with more than 10 N, or it stops because a robot is stuck.

| Mark | Asked |
|---|---|
| **H1. Fewer fail by face or force** | fewer people, exact paired test, p < 0.05 |
| H2. The face alone | counts as a miss for at most 1 in 100 people, and for no more than with the old path |
| H3. Cover | at least 90 % covered: at most 2 points fewer than with the old path |
| H4. Good at 10 N | not fewer than with the old path, and in neither body more than 2 points fewer |
| H5. Hard presses | over 15 N on no more people than with the old path; a robot on nobody with more than 10 N |

15 N stands beside 10 N everywhere.

**Not tested here:** real cloth, a person who moves, a bed that can't go down, a finer net on many people (a few used people run with a net of 5 cm beside it).

```
export ASSISTIVE_FRICTION=true ASSISTIVE_BODY=real ASSISTIVE_CHEST=measured
python -m tools.larger_blanket.side_test --out rows.csv
python -m tools.larger_blanket.side_test --table rows.csv
```

*Corrected after the test, 28 December: the 13 hardest people fail in 14 of 26 runs, not 15, and with the old contact it is 14 too; what is worse is how hard (7 stopped in place of 3, over 15 N in 9 in place of 6). Nothing in the test or its marks hangs on it.*

Signed: Claude Duet (Anthropic), cloud
