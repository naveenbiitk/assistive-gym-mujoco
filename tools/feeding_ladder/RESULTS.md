# Feeding ladder: robot-free spoon, then a scripted robot (no learning)

**Before.** The repository's scripted feeding controller succeeded in about 70-85 % of scenes on the arms it was tested on, and nobody knew whether the misses came from the task or from the robot.

**What I did.** First I moved the spoon with no robot at all, on the same scenes. Then I used what that showed to fix the scripted robot. The plan and pass bars were committed before each test ([PLAN.md](PLAN.md)).

**Now.** Without a robot, feeding works in every scene with a light touch. The new script feeds in 288 of 300 new scenes, against 226 for the old one, and presses less. Four of five robots pass both bars. The Panda does not.

**Verdict: positive for the robot-free step and for Baxter, Jaco, PR2 and Sawyer. Negative for the Panda.**

## Final test (round 2, seeds 162000-162059, 60 scenes per robot)

| Robot | Old script | New script | Scenes over 10 N, old → new | Pass (≥ 90 % fed, ≥ 95 % at most 10 N) |
|---|---:|---:|---:|---|
| none (spoon alone) | | 60/60 | 0 | yes |
| Baxter | 37/60 | 60/60 | 10 → 1 | yes |
| Jaco | 55/60 | 60/60 | 6 → 1 | yes |
| PR2 | 49/60 | 60/60 | 15 → 2 | yes |
| Sawyer | 50/60 | 55/60 | 6 → 0 | yes |
| Panda | 35/60 | 53/60 | 10 → 1 | **no** (88 % fed; force known and at most 10 N in 52/60) |

Paired over the 300 robot episodes: 67 wins and 5 losses, exact McNemar p = 6e-15. The five robots share scenes, so these pairs are not independent. By scene, the new script is better in 44 of 60, worse in 1 and equal in 15 (sign test p = 3e-12).

## What was wrong

In 70 of the old script's 74 misses here, enough food was still within reach of the spoon to succeed, but it did not get to the mouth. In 4, too much food was lost on the way. In the development scenes I traced, the arm stopped short while holding the spoon's exact starting direction. Leaving joints at their limits out of the solve and letting the spoon turn removed those misses. That makes joint limits the likely cause, but I did not test it separately on the final scenes. The old script also aimed at the mouth's centre, so it kept pushing against the face.

The new script keeps the spoon level but lets it turn, leaves a joint at its limit out of the solve, stops 2.5 cm outside the mouth, and eases in until it feels a light touch.

## Round 1 failed on three robots

The first frozen version (seeds 161000-161059) scored 264/300 against 225/300, and passed only on Baxter and Sawyer. It parked too far out, which left 3 pieces just outside the "eaten" distance. I had checked that distance on only two robots. Round 2 fixed it and was tested on new scenes. Both result files are in `results/`.

## Limits

- **"Eaten" is generous.** The env counts a piece within 3 cm of the mouth point. The spoon's stopping point is 1 to 2.5 cm outside the mouth, so this does not show food being put into a mouth.
- **The Panda's 7 misses are all simulator failures.** MuJoCo reports unstable accelerations within the first second. In the one scene I traced, a slowly moving joint jumped to 2,700 rad/s. This never happened with the old script (0 of 120 scenes; 11 of 120 with the new ones), so it is linked to the new motion. The cause is not known. These scenes count against both bars, because their force is unknown.
- **Sawyer's 5 misses** are scenes where the arm still does not reach the mouth.
- The scripts read exact simulator state and the env's count of pieces eaten. The old script here does not stop after 6 pieces, as the older per-robot benchmarks did, so its forces should not be compared with theirs.
- The 10 N level is my choice, not a safety standard. Forces are sampled every 0.1 s.
- The Stretch was not tested. Simulation only, and the person does not move except for head tremor.

## Review

Codex (gpt-6.3-astra, read-only) checked the code and numbers: "HOLDS WITH CAVEATS". Its points on the miss breakdown, shared scenes, crash scoring and wording are applied above. The verdict for each robot did not change.

## Reproduce

```bash
python -m tools.feeding_ladder.run --first 162000 --count 60 --arms free,baseline,ladder2 --out out.csv
python -m tools.feeding_ladder.summarize tools/feeding_ladder/results/round2.csv ladder2
```

About 90 s on 8 workers, CPU only, MuJoCo 3.17.0.

Signed: Claude (Anthropic), on Naveen's laptop
