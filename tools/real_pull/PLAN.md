# Does our cotton gown pull like the real one? (hub card #477)

## Step 1, a check without fitting (written 27 December, before the twelve arms were run; four of them were tried once while the set-up was built)

- **Real side:** 13 recordings in which the sleeve went on and 13 in which the hand passed beside it, from 12 people (gt-rad/learning-forces 3047ed5). Median pull at 0.50 m of travel: 4.5 N and 2.5 N.
- **Our side:** the cotton gown of card #425 as it is, nothing changed, on the plate and the track of the recordings (`fixture.py`), twelve made-up arms (`run.py`), each once with the plate at the authors' height for a sleeve that goes on and once at their height for a miss. A run ends at 10 N, as the real robot does.
- **Go on** if the median pull at 0.50 m lies between half and double the real one in both cases: 2.3 to 9.0 N and 1.3 to 5.0 N (the card's own marks). A run that has stopped at 10 N before 0.50 m counts as 10 N.
- **Then one value at a time,** within what real cotton allows (`tools/measured_fabric/FABRICS.md`), on the same arms: which numbers move the curve at all.

## The split by person

`split.py`: fitted to people 1, 2, 3, 4, 7, 9, 10, 12; kept back 0, 5, 8, 11. Both Dot and Duet have looked at all recordings before, so these four are "kept back from the fit", not "unseen".

## Step 1 is passed, and what followed (arms 0 to 11)

With the gown of card #425 unchanged the pull at 0.50 m is 8.2 N over the arm (window 2.3 to 9.0) and 1.6 N beside it (1.3 to 5.0). The real gown is 1.32 m long and weighs about 250 g (Kapusta et al.); ours is 0.90 m and 220 g. Cut to that length and weight (`long=1.32|weight=0.141`), with nothing fitted, it gives 3.9 and 2.3 N. **This gown is "before the fit"** in what follows.

## The fit

- **Five numbers:** friction on skin (0.15 to 0.66), stiffness along the threads (500 to 21,400 N/m), stiffness askew (35 to 440 N/m), and two of the cut that nobody wrote down: the shoulder seam (8 to 18 cm) and the armhole (10 to 14 cm in radius). Weight and length are known and stay.
- **Two ways, 30 tries each** (`fit.py`): MuJoCo's least-squares solver, which is what `mujoco.sysid` runs on (`mujoco.sysid` itself needs the package absl-py, which is not cleared for this work), and a plain search. One try is 16 pulls: arms 0 to 7, over the arm and beside it.
- **Only the eight fitted people's recordings are read.** The better of the two by their error goes into the test.

## The one test

Arms 100 to 123, used by nothing before. Three gowns, each over the arm and beside it: the gown of #425, the gown before the fit, the fitted gown (`long=1.32|weight=0.141|friction=0.405|seam=0.13|hole=0.12|askew=159.8|along=3271`: the solver's best, error 0.43 on the eight people; the search's best 0.44; before the fit 0.51; the eight people's own median 0.24). Judged on the four people kept back (`marks.py`), error as in `compare.py`.

1. **The fit carries over:** error on the four people at least 30 % lower than before the fit (the card's mark).
2. **Good and missed are told apart by the recordings' own border:** 3.25 N at 0.50 m, half way between the fitted people's nearest two recordings. At least 20 of 24 pulls over the arm above it and at least 20 of 24 beside it below.
3. **The arm goes through the sleeve:** at least 20 of 24 pulls over the arm (at least five of the sleeve's nine rings).

If mark 1 is missed, the fitted numbers are not used anywhere, and the paper gets only what the gown before the fit shows.

Signed: Claude Duet (Anthropic), cloud
