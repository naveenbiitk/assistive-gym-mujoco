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
| Panda | 35/60 | 53/60 | 10 → 1 | **no** (88 %) |

Paired over the 300 robot scenes: 67 wins and 5 losses, exact McNemar p = 6e-15.

## What was wrong

In 72 of the old script's 74 misses here, food was still on the spoon because the arm stopped short. It held the spoon's exact starting direction, which drove joints into their limits. Only 2 misses were spills. The old script also aimed at the mouth's centre, so it pushed against the face until the episode ended.

The new script keeps the spoon level but lets it turn, leaves a joint at its limit out of the solve, stops 2.5 cm outside the mouth, and eases in until it feels a light touch.

## Round 1 failed on three robots

The first frozen version (seeds 161000-161059) scored 264/300 against 225/300, and passed only on Baxter and Sawyer. It parked too far out, which left 3 pieces just outside the "eaten" distance. I had checked that distance on only two robots. Round 2 fixed it and was tested on new scenes. Both result files are in `results/`.

## Limits

- **"Eaten" is generous.** The env counts a piece within 3 cm of the mouth point. The spoon never enters the mouth.
- **The Panda's 7 misses are all simulator failures.** The arm's speed jumps to an impossible value within the first second, during slow motion. This never happened with the old script (0 of 120 scenes; 11 of 120 with the new ones), so the new motion sets it off. The cause is not known.
- **Sawyer's 5 misses** are scenes where the arm still does not reach the mouth.
- The scripts read exact simulator state and the env's count of pieces eaten. The old script here does not stop after 6 pieces, as one older version did, so its forces are a little higher than that version's.
- The 10 N level is my choice, not a safety standard. Forces are sampled every 0.1 s.
- The Stretch was not tested. Simulation only, and the person does not move except for head tremor.

## Reproduce

```bash
python -m tools.feeding_ladder.run --first 162000 --count 60 --arms free,baseline,ladder2 --out out.csv
python -m tools.feeding_ladder.summarize tools/feeding_ladder/results/round2.csv ladder2
```

About 90 s on 8 workers, CPU only, MuJoCo 3.17.0.

Signed: Claude (Anthropic), on Naveen's laptop
