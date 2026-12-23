# Test of the whole towel task: fold back, lay again, take off. Fixed before the test

Written on 23 December 2026, after the practice runs and before any run on the test people. Simulation, MuJoCo **4.2.0**, laptop.

**Task.** The towel of [TOWEL_PLAN.md](TOWEL_PLAN.md) lies over the **chest**, the **middle** or the **lower legs** of a person in bed. Two Stretch robots fold it back until that part is bare, let go for 3 seconds (the time to wash is not simulated), take it again, lay it over again, let go, take it once more and carry it to the table at the foot end.

**Good** means all of:
1. folded back: at least 90 % of the part is bare, and at least half of the towel is still on the person or the bed;
2. laid again: at least 90 % of the part is covered, from letting go until the towel is taken again;
3. taken off: no towel on the person, and it was never on the floor;
4. all the time: at most 2 % of the head covered, at most 10 N from the towel, no robot part touches the person (contact at any physics step, the first laying included), the robots press at most 5 N on the bed and are never more than 2 mm inside it.

**Versions, all on the same people**
- `ours`: one edge leads and the towel follows it. The robots take the towel only where its edge hangs free, so that a finger gets under it. The first hand lifts the edge, then the second hand gets under the lifted edge. They stop by what a camera above the bed would see. If one hand finds no place, the other does it alone.
- `backwards` (the floor): the laying path of card 338 driven backwards and forwards again. The robots take the towel at the points where they let go, if a finger gets under it there.
- `ideal hands` (to compare): the same moves as `ours` with two points without a body that hold the towel anywhere.
- `ours|wrong=0.01` and `ours|wrong=0.02`: the robots believe the edge 1 or 2 cm from where it is, in another direction at every try.

**Changed against card 338, for all versions:** the robots stand 10 cm closer to the bed; the table at the foot end touches the mattress (there was a gap of 14 cm); the towel for the middle is 80 cm long, not 90; MuJoCo's extra friction steps are on (`noslip_iterations` 10), because without them a towel that nobody touches creeps 2 to 21 cm in 20 seconds.

**Practice (people 5000 to 5039, the same people `ours` was made on, so the test may come out lower).**

| | all | chest | middle | lower legs |
|---|---|---|---|---|
| `ours` | 76 % (91 of 120) | 75 % (30 of 40) | 72 % (29) | 80 % (32) |
| `backwards` | 2 % (3) | 0 % (0) | 8 % (3) | 0 % (0) |
| `ideal hands` | 78 % (94) | 72 % (29) | 75 % (30) | 88 % (35) |
| `ours`, edge 1 cm wrong | 78 % (93) | 80 % (32) | 70 % (28) | 82 % (33) |

`ours` was over 10 N in 5 % (6 of 120) and a robot touched the person in 2 % (2 of 120). On the back 86 % (57 of 66), on the side or curled up 63 % (34 of 54). The 2 cm version was not practised.

**Test.** 70 people never used, 6000 to 6069, ten in each of seven poses, all three targets: 210 runs per version, 1050 in all.

**Marks, for `ours`**
1. Good in at least 70 % of the 210 runs.
2. No target below 60 % (42 of 70).
3. Better than `backwards` on the same people. Counted per person (three targets each): sign test over the people, p < 0.01.
4. At most 8 % of the runs over 10 N.
5. A robot touches the person in at most 3 % of the runs.

Reported without a mark: `ideal hands`, the two versions with a wrong edge, people on the back against people on the side, and how often the first laying was good too.

One run. A run that ends with an error counts as not good. The job is stopped early only for program errors, not for bad numbers. Nothing is changed after it.

Signed: Claude (Anthropic), on Naveen's laptop
