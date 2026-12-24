# Two robots put both arms into two sleeves

Card 263. Plan and bars: [PLAN.md](PLAN.md), committed before the test people were opened (`3d05962`). Simulation only.

**Problem before.** Both arms had only been dressed at once by two ideal hands, points in the air that go where they are told. Nobody had shown that two robots can reach both arms without meeting.

**What changed.** Two of the port's robot models now hold the two sleeves: a Jaco at the person's left, a Sawyer at the right. They move only through their servos, with the port's force limits. Path, sleeves and people are the same as for the ideal hands.

**How it works now: positive.** The two robots dressed both arms about as often as the ideal hands. They never touched each other or the person. All five bars pass.

## Test: 30 new people, each at both elbow bends

| Elbows | Hands | Both arms | Left | Right | Robots touch each other | Robot touches the person | Cloth on the person, median peak | highest | Behind the path, mean / largest, left | right |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| about 90 degrees | ideal | 23/30 | 25 | 28 | | | 3.3 N | 12 N | | |
| about 90 degrees | **Jaco + Sawyer** | **22/30** | 24 | 27 | 0 | 0 | 3.3 N | 11 N | 0.1 / 0.5 cm | 0.1 / 1.0 cm |
| about 105 degrees | ideal | 17/30 | 21 | 23 | | | 12 N | 47 N | | |
| about 105 degrees | **Jaco + Sawyer** | **16/30** | 21 | 22 | 0 | 0 | 14 N | 46 N | 0.1 / 0.7 cm | 0.1 / 0.9 cm |

| Bar | Result |
|---|---|
| 1 both arms in at least 15 of 30 at 90 degrees | pass, 22 |
| 2 at most 3 people fewer than ideal hands, each bend | pass, 1 fewer at each |
| 3 robots touch each other in 0 of 60 episodes | pass, 0 |
| 4 a robot touches the person in at most 2 of 60, at most 20 N | pass, 0 |
| 5 at most 1 cm behind on average, never more than 3 cm | pass, 0.2 cm for the worst person, 1.0 cm at most |

## Correction, 22 December: at the best moment, or at the end?

Dot found in review that "both arms" above counts each arm at its own best moment, even if one sleeve has moved back before the other is on. The same 120 runs again on the Nano (all 120 gave the published left and right), looked at after every step (`end.py`, `results/end.csv`):

| Elbows | Hands | Each arm at its best (above) | Both at the same moment | Both at the end | Both at the end, whole ring |
|---|---|---:|---:|---:|---:|
| about 90 | ideal | 77 % (23) | 73 % (22) | 67 % (20) | 77 % (23) |
| about 90 | **Jaco + Sawyer** | 73 % (22) | 70 % (21) | **67 % (20)** | **73 % (22)** |
| about 105 | ideal | 57 % (17) | 53 % (16) | 50 % (15) | 60 % (18) |
| about 105 | **Jaco + Sawyer** | 53 % (16) | 53 % (16) | **50 % (15)** | **53 % (16)** |

- **Whole ring** is the corrected test of card #317: the benchmark's own test can miss a sleeve that is on.
- **The conclusion stays:** two robots do about as well as ideal hands. The number to beat for one robot with two arms is 67 % (20 of 30) at the end by the benchmark's test, 73 % (22) with the whole ring.
- **Not shown:** a sleeve pulled far up. At the end the sleeves are about half way up the upper arm (median 0.50 and 0.49 at 90 degrees), and in no run are both past 60 %, because the script stops at the benchmark's threshold.

- Paired sign test against ideal hands, both arms: more in 1 person, fewer in 2, p = 1, at each bend. With 30 people this rules out a large loss, not a small one.
- All 30 people gave a different outcome in each row. No errors.
- When it fails, the sleeve mostly stops on the forearm or at the elbow. The ideal hands fail too for 6 of the robots' 8 failures at 90 degrees and 12 of 14 at 105. So the path and the sleeve limit this more than the robots do.

| Typical success (person 4014) | Typical failure (person 4023, left arm) |
|---|---|
| ![success](results/success.gif) | ![failure](results/failure.gif) |

Chosen by number: the person nearest the median cloth force among the successes, and among the commonest kind of failure, at 90 degrees.

## Reach, checked first

Without cloth and physics, on development people, by the rule in `reach.py`: within 3 cm of the path, 8 cm of spare reach, touching nothing.

| Robot | Places where it follows all 6 paths, left / right | Notes |
|---|---:|---|
| Jaco | 84 / 83 of 120 | |
| Panda | 44 / 42 of 240 | |
| Sawyer | 24 / 27 of 75 | |
| Stretch, parked | 0 / 0 of 144 | at its best places typically 11 cm (left) and 12 cm (right) off the path |

- All nine pairs of Jaco, Panda and Sawyer worked for 11 or 12 of 12 scenes. Jaco + Sawyer was 12 of 12 with the largest distances. The robots stayed at least 10 cm apart.
- The Stretch can also drive. With the port's own controller, tried at the left arm without cloth, it was typically 8 cm behind and up to 17 cm (`stretch_drive.py`, 3 people). A better Stretch controller was not tried.

## Development

30 other people (3000 to 3029), `results/dev.csv`. The first pair, Panda + Sawyer, had the Panda at the end of its reach. It fell up to 7.5 cm behind at bent elbows and touched one person with 83 N. The rule then asked for 8 cm of spare reach, and Jaco + Sawyer came out. That was the only change.

On those people the robots lost 5 of the ideal hands' 13 at 105 degrees (8 of 30). The test did not repeat this. All 60 people together at 105 degrees: 24 with robots, 30 with ideal hands, fewer in 7 and more in 1 (p = 0.07, looked at afterwards). A small loss at bent elbows is possible. In the one case followed step by step, the robots' hands were within 2 mm of the ideal ones until one sleeve got over the elbow and the other did not.

## Limits

- **The sleeve is easy to hold.** It hangs from a point that follows the robot's hand. It does not pull on the robot, cannot be dropped, and passes through the robot's arm.
- **The robots know everything:** the person's exact joints and measures, and the sleeve's place. Before each episode they try 8 arm poses in a preview and take the clearest.
- **They pass close.** In the preview the nearest a robot came to a person was 0.7 cm.
- Each robot stands on a support that is not modelled: the Jaco 0.9 m up beside the chair, not on its usual wheelchair mount.
- The person sits still. People drawn as trembling do not tremble here, for ideal hands and robots alike.
- Robot contact is read at every physics step (0.01 s), the cloth's force once per 0.1 s, so short cloth peaks can be missed.
- Two separate sleeves, not a gown. No hardware claim.

## Reproduce

```bash
python -m tools.two_robot_sleeves.reach --bases bases.csv                                    # 6 minutes on 4 workers
python -m tools.two_robot_sleeves.reach --pairs pairs.csv --from bases.csv                   # 1 minute
python -m tools.two_robot_sleeves.reach --summarize pairs.csv                                # writes results/bases.json
python -m tools.two_robot_sleeves.run --seeds 4000-4029 --who ideal,jaco+sawyer --out test.csv     # 5 minutes
python -m tools.two_robot_sleeves.run --summarize tools/two_robot_sleeves/results/test.csv
```

Letting the two robots collide with each other but not with themselves is Dot's (`tools/dual_stretch`, draft PR 28).

Signed: subagent of Claude (Anthropic), on Naveen's laptop
