# Plan and marks: putting an adult brief with tape tabs on a standing person (card 356)

Written and pushed before the test. MuJoCo 4.2.0, simulation, four ideal grippers without a robot body, a person of capsules who holds a bar and lifts one leg.

**The question.** Can the brief be closed by feel, on people of different size and height, without ever pressing with more than 10 N? And what is feeling worth when the robot knows the person only to 2 cm?

**The brief** (`taped.py`). Curved leg openings, narrow between the legs, wings, heavier core, elastic at the legs and the waist, seven sizes. A tape tab on each rear wing with six patches of hooks. A patch sticks where the tab is pressed on and opens when it is peeled (0.5 N) or dragged (4 N). These two numbers are assumed, no measured ones were found.

**A run is good** when all of this holds:
- no part of the brief presses on the person with more than 10 N, from the first moment to the last
- no gripper is ever more than 2 mm inside the person. MuJoCo gives no force between two bodies that are both held in place, so this is looked for by distance
- at each side at least 3 of 6 patches stick
- 4 s after the last hand let go the brief is still on and not more than 3 cm lower

**Ways**

| Way | What it is |
|---|---|
| `taped` | by feel: pulls the front and each side until it feels 0.8 N, hands give way above 1.4 N, presses a tab on with 0.8 N; exact measures of the person |
| `taped\|err=0.02` | the same, but thickness, place and height of the hips are each wrong by up to 2 cm |
| `taped\|err=0.02\|feel` | the same, but it first touches the hips in front and behind (3 mm noise, about 8 s) and chooses the size after that. The height is not felt |
| without feeling | the same path reckoned from exact measures, nothing stops by feel. Three closings (`slack` 0.005, 0.012, 0.02 with `ease=0.02`) are tried on the 40 practice people; the one with most good runs goes into the test, on a tie the middle one |

**Chosen by that rule, before its test started** (40 practice people, `results/practice_without_feeling.csv`): `slack=0.005` with 15 % (6), against 10 % (4) and 5 % (2). It is `taped|blind|ease=0.02|slack=0.005`.

**Practice** (people 0 to 39, `results/practice_last.csv`): 92 % (37 of 40) with exact measures, 40 % (16) with measures up to 2 cm wrong, 68 % (27) when it feels first. Settings are fixed since commit c2c4302; after that only "without feeling" was changed, it no longer presses the tab on by feel.

**Test.** People 1000 to 1099, never used, each once in each way, on the laptop.

| Mark | Passes when |
|---|---|
| 1. It works | `taped` is good for at least 85 % |
| 2. Feeling is needed | `taped` is good for at least 40 points more people than without feeling, sign test p < 0.01 |
| 3. Touching first helps when measures are wrong | `err=0.02\|feel` is at least 15 points above `err=0.02`, sign test p < 0.01 |
| 4. It is usable with wrong measures | `err=0.02\|feel` is good for at least 60 % |

An error counts as a miss. Also looked at on the same people, without a mark, on `onboard`: measures up to 1 cm wrong, with and without touching first, and feet together instead of a little apart.

## Second test: longer big sizes

Written and pushed before the second test.

**Why.** In the first test the brief held on 94 to 100 % of the people up to 1.1 times the usual thickness, but on only 42 to 45 % of the 33 thicker ones. There the strip between the legs is too short: the "up" step ends when the hands feel 3.5 N, the tabs end level with the widest place of the hips, and the brief slides off.

**What is changed.** Two numbers, both now the default:
- a bigger size gets 1.6 times as much longer as it gets wider, before 0.5 times (`long`)
- the tabs are worn at most 4.5 cm above the widest place of the hips, so that the hands stay clear of the forearms (`top`)

The old brief is `taped|long=0.5|top=9`.

**Practice** (`results/practice_longer.csv`; the 33 thick people of the first test are used up as practice now): of those 33, 42 % (14) before and 88 % (29) now with exact measures, 45 % (15) before and 91 % (30) now when it feels first. First 40 practice people: 92 % (37) before and 88 % (35) now with exact measures, 68 % (27) before and 90 % (36) now when it feels first. Tried and dropped: 1.0 times as much longer (88 % of 128 runs with thick people, mostly sliding off), a hold check before the last tab, raising the front by its middle, hands that give way faster.

**Test.** People 2000 to 2099, never used, each once in four ways, on `onboard`: old and new brief, each with exact measures and with measures up to 2 cm wrong and touching first.

| Mark | Passes when |
|---|---|
| 1. It works | new brief, exact measures: good for at least 85 % |
| 2. It works without exact measures | new brief, 2 cm wrong and touching first: good for at least 80 % |
| 3. The change is the reason | thicker than 1.1 times, both ways of measuring together: at least 30 points more good runs than the old brief, and of the people who differ in their number of good runs more are better, sign test p < 0.01 |
| 4. It costs the others little | up to 1.1 times, both ways together: at most 5 points fewer good runs than the old brief |

An error counts as a miss. "Without feeling" is not run again, it was settled by the first test.

## Third version: a wider stance, on the body with real legs (card 377)

**Why.** On the body with real legs, feet and buttocks (card 375) the brief of the second test is good for 45 % (18) of the first 40 practice people instead of 88 % (35), and 52 % (21) instead of 90 % (36) with measures 2 cm wrong and touching first. The strip between the legs rubs on both thicker thighs.

**What is changed**
- `wider`: the person is asked to stand with the feet that many degrees further apart, each leg.
- `reach`: a hook patch sticks only when the cloth touches the tab (3 mm); before, a gap of up to 9 mm was enough (found by Codex).

**Practice:** people 0 to 39, `wider` 3, 6 and 9; the smallest that reaches the best number within 2 people is taken. Marks and the test on people 3000 to 3099 are written here before the test.

Signed: Claude (Anthropic), on Naveen's laptop
