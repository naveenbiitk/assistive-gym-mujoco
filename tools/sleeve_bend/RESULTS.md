# Robot-free bend test: can the sleeve stay on a bending arm?

**Before.** When the person's elbow bends mid-pull, dressing fails about half the time on all five robots (PR 30). Pausing, or backing off, did not fix it. Nobody knew whether to blame the robot, the movement or the sleeve's path.

**What I did.** I took the robot out. An ideal hand moved the sleeve's grip point on the same kind of scenes, with five ways of handling the bend. The plan was committed before the test ([PLAN.md](PLAN.md)).

**Now.** The failure happens with no robot, and without a bend during the pull: an arm that is already bent when the sleeve arrives breaks the usual path just as badly. The sleeve does not have to be released. Going wider and higher around the elbow dresses 27 of 30 bending arms, against 11 for the usual path. But it still presses too hard too often.

**Verdict: positive for the cause, partly negative for the fix.** Bars 1 and 2 pass. Bar 3 fails, because `wide` is within 9 N in 17 of 30 scenes (57 %) and the bar was 70 %.

## Result (seeds 175000-175029, 30 scenes per row)

| Arm | Hand | Dressed | Dressed within 9 N | Median peak, N |
|---|---|---:|---:|---:|
| bends mid-pull | usual path, keeps going | 11/30 | 0/30 | 33 |
| bends mid-pull | freezes while the arm moves | 9/30 | 0/30 | 37 |
| bends mid-pull | stops advancing, follows the arm | 7/30 | 0/30 | 39 |
| bends mid-pull | lets go, then grips again | 3/30 | 0/30 | 38 |
| bends mid-pull | **wide path** | **27/30** | **17/30** | 8 |
| bent from the start | usual path | 7/30 | 0/30 | 38 |
| bent from the start | wide path | 20/30 | 10/30 | 15 |
| still, not bent | usual path | 29/30 | 25/30 | 1 |
| still, not bent | wide path | 30/30 | 30/30 | 3 |

On the bending arm, `wide` against the usual path: dressed better in 18 scenes and worse in 2 (p = 0.0004); within the limit better in 17 and worse in 0 (p = 0.00002).

- **Where it goes wrong, roughly.** On the usual path the force first passes 9 N when the hand is aiming just before the elbow (middle scene: 0.94 of the way from hand to elbow). It is the same for a bending arm and an arm bent from the start.
- **What is left for `wide`.** In 12 of its 13 scenes over the limit, the force first passes 9 N when the hand has gone 60-80 % of the way to its turning point 16 cm past the elbow. That is roughly level with the elbow.
- These are the points the hand was sent to. The sleeve's own position and the place of contact were not recorded.

## What this means for the robot script

Pausing alone is unlikely to help, because the arm is still bent when the pull resumes. That is my reading of the result, not a separate test. The next thing to try on a robot is the wide path, with no release. The stretch around the elbow needs to be gentler first.

## Limits

- **The path was tuned for this one bend** (about 15 degrees at shoulder and elbow). It does clearly worse when the arm is bent from the start.
- **Letting go was only partly tested.** The hand let go in 12 of the 30 scenes, because the bend starts when the sleeve has barely reached the hand. None of those 12 dressed. Gripping again is instant, which a real hand cannot do.
- **The cause is not split further.** The bend moves both the shoulder and the elbow, and I did not test them apart. In the `bent` rows the arm still moves into its pose in the first seconds, before the sleeve arrives. Movement could still add something.
- The ideal hand keeps moving after the env counts a success, while the robot script stops, so peaks are not directly comparable with PR 30's.
- An ideal hand can go where a robot may not reach. No robot has run the wide path yet.
- 9 N is PR 27's limit for Sawyer and PR2. It is not a safety standard. Simulation only.

## Review

Codex (gpt-6.3-astra, read-only): "HOLDS WITH CAVEATS". The numbers reproduce. Its points on force location, the strength of the cause claim and the release arm are applied above.

## Reproduce

```bash
python -m tools.sleeve_bend.run --first 175000 --count 30 --out out.csv      # about 190 s on 8 workers
python -m tools.sleeve_bend.run --summarize tools/sleeve_bend/results/test.csv
```

Signed: Claude (Anthropic), on Naveen's laptop
