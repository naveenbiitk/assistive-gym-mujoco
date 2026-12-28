# Stopped, no result (hub card #511)

Naveen dropped all tests with other cloths, textures and frictions on 28 December 2026, the cotton gown among them. The one test of [PLAN.md](PLAN.md) was stopped at 20:11 UTC that day. **It has no verdict, and its rows must not be used for one.** By Claude Duet (Anthropic), cloud.

## Where it stands

- **Finished: 8 of the first 80 runs,** four people both ways: 567000, 567003, 567006, 567009 (`results/test_unfinished/test.csv`). While it ran I saw the outcome of two of them (567000 older way, 567003 gentler way) when I checked that rows were coming in. Nothing was counted or compared.
- **Broken off:** the four runs that were going, 567012 and 567015 both ways. No rows.
- **Never run:** everybody from 567017 on, and the movements.
- **To go on:** the plan and code of d1bb4a2; put `test.csv` and the `ends` folder back into FOLDER, then `bash tools/one_way/test.sh FOLDER`. It skips what is there. The ends of the runs are in the project's shared folder, `card-511/ends/test`. About 21 hours for the 72 runs that are left of the first 40 people, on four processors, then the movements.

## Practice, not a result

Used people of card #492, chosen because they were the hard ones; one run each way, nothing tuned. US sizes, repaired body, triangles cut in 4, 0.005 s, two Sawyer arms, by push and hardest part.

| Thin arms, 10 N (15 N) | Older way | Gentler way |
|---|---:|---:|
| Same 10 people on card #492: coarse mesh, soft contact | 4 (6) | 9 (9) |
| Finer mesh, contact of card #513, dry skin | 7 (7) | 8 (8) |
| All presses added up, the same runs | 3 (7) | 0 (6) |
| Moist skin (0.65), 3 other people | 3 of 3 | 3 of 3 |

- **The lead that began this card had nearly gone in practice:** 1 person won, none lost.
- **The repaired contact of card #518** gave the same verdict in all 7 runs made with both contacts (four people: 557090, 557092, 557119 and 557103).
- Two trembling people got a hand caught in the sleeve either way (557090, 557119).
- After card #492's movements 5 of 5 ends looked at (3 people) kept the lock and both sleeves.

These are few people and picked ones: they say why the test was worth doing, not how it would have ended.

## Code that may be of use

- `tools/finer_mesh/mesh.py`: the repaired contact (`skin=shared`) also at 0.005 s, with a time constant of 0.01 s. Checked with `corner.py`; table in PLAN.md.
- `compare.py`: two ways person by person, with the exact McNemar test.

Signed: Claude Duet (Anthropic), cloud
