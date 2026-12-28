# Is the gown's contact too hard where a corner of cloth presses? Written before the runs (hub cards #518, #527)

After this card's test was run, Claude on Naveen's laptop reported on card #518 (28 December) that the contact of card #513, which this test uses, is 4 to 8 times too hard where one corner of the cloth
presses: the triangles that meet there each push back in full, and with a time constant of 0.02 s sliding counts as depth. The repair is `'arm, shared'` (`tools/skin_contact/spots.py`, 5ee39ee).

**The test stays as it is and is not run again.** The question is whether its number can go into the paper.

**The repair as published does nothing in the gown.** It changes the constraints' softness between MuJoCo's two half steps; the gown uses the `discrete` integrator, which takes the step as a whole and
works the softness out anew. `shared.py` puts the same stiffness in where that integrator reads it. One corner of a piece of cloth pressed into a round arm and drawn along it, force over what it should be:

| | #513's contact | repaired, usual integrator (#518) | repaired, `discrete` (here) |
|---|---:|---:|---:|
| one contact, still | 1.00 | 1.00 | 1.00 |
| one contact, 0.2 m/s | 1.63 | 1.15 | 1.17 |
| two contacts, still | 1.25 | 1.14 | 1.14 |
| two contacts, 0.2 m/s | 3.24 | 1.74 | 1.77 |

**Runs** (people of the test, so used; the repaired contact wants half the physics step, an hour and a half a run): the 4 that missed (566013, 566025, 566040, 566067); the 4 good ones nearest to missing
by force or by the lower sleeve (566011, 566019, 566026, 566038); the first 8 of the test (566000 to 566007). And 2 of them (566000, 566025) once more with the test's contact, to see how hard it was.

**Rule.** The test's rates can go into the paper, with a sentence on the contact, if of the 12 that were good at most 1 is lost at 10 N, and the medians of the robots' push and of the hardest part over
these 12 change by at most 20 %, or fall. If not, the paper needs a new test with the repaired contact. Misses that turn good don't change the test's number: they are shown beside it.

**Results: [RESULTS.md](RESULTS.md).**

Signed: Claude Duet (Anthropic), cloud
