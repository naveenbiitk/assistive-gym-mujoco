# The gown without the slippery lining, and on a person who moves (card 492)

Simulation only, MuJoCo 4.2.0, true friction, physics step 0.005 s, the cotton of card 408, two Sawyer arms, US adults' sizes on the body repaired on card 453 (`ASSISTIVE_CHEST=measured`). What gown, tools and lock are: [GOWN.md](GOWN.md); the gentler way for thick arms: [LARGER.md](LARGER.md). By Claude Duet (Anthropic), cloud.

**The question.** Card 457 put the gown on arms from 35 cm around, 49 of 54 new people good at 10 N. Its sleeves had a slippery lining (friction 0.2 on skin in place of 0.39) that no gown for sale has, and the person held both arms still. Does it work without the lining? Do sleeves and lock stay when the person moves?

**Answer, in simulation:**

- **Yes, it works without the lining.** On 60 new people with arms from 35 to 43 cm around, 53 are good at 10 N and 55 at 15 N, by the count that Naveen chose for the gown. With the lining, on other people, card 457 had 49 of 54. On all 80 US adults as they come: 70 (72).
- **Yes, it stays on when the person moves.** Both hands to the lap, one arm up to a shelf, the trunk forward, one after the other: 96 of 100 people still had both sleeves above the elbow and the lock closed. From 31.4 cm around on nobody lost a sleeve (74 of 74 kept both), and the lock never opened.
- **The weak ones are now the thin arms,** which the rule gives card 425's way: 24 of 30 good, and all 4 people who lost a sleeve by moving are among them. After the test I gave the same 30 the gentler way without lining: 29 good, and 29 of 29 kept both sleeves when they moved. So by the chosen count one way for everybody looks better than a split by the arm; that still needs new people.
- **By all presses added up nothing has changed:** above 31.4 cm nobody stays within 10 N.

![](no-lining-moves.gif)

*Person 557225 of the test, arm 43 cm around, no lining, after both robots have gone: hands to the lap, one arm up, trunk forward. The sleeves sit at 0.20 and 0.14 of the upper arm before and at 0.25 and 0.21 after.*

## The one test

| mark | needed | result | |
|---|---|---|---|
| 1. The 80 US adults, good at 10 N | 68 of 80 | **70** | met |
| 2. Arms from 35 cm on, no lining, good at 10 N | 48 of 60 | **53** | met |
| 3. Arms up to 31.4 cm, good at 10 N by both counts | 20 of 30 | **22** | met |
| 4. After all three movements: lock and both sleeves still there | 80 % | **96 of 100** | met |
| 5. The same, arms from 35 cm on | 80 % | **55 of 55** | met |
| 6. A tool or a robot's arm itself over 10 N | at most 4 of 110 | 1 (11.9 N, a hoop on a chest) | met |

| the same runs by both counts, 10 N (15 N) | people | sleeves up after ten seconds | push and hardest part | all presses added up |
|---|---:|---:|---:|---:|
| arms up to 31.4 cm, card 425's way | 30 | 26 | 24 (26) | 22 (24) |
| 31.4 to 35 cm, gentler way, no lining | 20 | 19 | 19 (19) | 0 (0) |
| **from 35 cm on, gentler way, no lining** | 60 | 55 | **53 (55)** | 0 (6) |
| with the lining, card 457's test, other people | 54 | 51 | 49 (51) | 0 (4) |
| usual bodies, 40 of the same people (all arms up to 31.4 cm) | 40 | 39 | 37 (38) | 37 (37) |

| largest forces of a run | robots' push: median / 90 % / most | hardest part of the body | all added up: median / most |
|---|---:|---:|---:|
| arms from 35 cm on | 7.0 / 8.0 / 10.6 N | 5.9 / 7.4 / 10.2 N | 17.8 / 27.7 N |
| arms up to 31.4 cm | 4.8 / 8.1 / 13.7 N | 3.8 / 8.4 / 14.0 N | 9.1 / 17.8 N |

**The 14 of 110 that missed at 10 N.** Arms from 35 cm on: a sleeve slid under the elbow within the ten seconds (557084, 557143, 557166, 557188), a hand did not get through its sleeve (557159), 10.1 and 10.6 N of push while the lock closed (557181, 557195). Thin arms: a hand not through (557090, 557106), a sleeve slid (557120, 557131), too hard (557092 with 14 N, 557128 with 12.3 N). And 557157 (32 cm), whose run was ten times slower than the others: I stopped it after 85 minutes, took it for stuck, and it counts as a failure. Played again afterwards to its end it was good (8.0 and 7.5 N), so it is one failure too many; the table keeps it.

## When the person moves

| people who had both sleeves and the lock before | after all three | lower sleeve, share of the upper arm: before, while held, after | corners of the gown apart behind the neck, before and after |
|---|---:|---:|---:|
| arms up to 31.4 cm | 22 of 26 | 0.11, 0.10, 0.09 | 21, 20 cm |
| 31.4 to 35 cm | 19 of 19 | 0.22, 0.24, 0.28 | 16, 10 cm |
| **from 35 cm on** | **55 of 55** | 0.16, 0.16, 0.22 | 17, 13 cm |
| usual bodies | 39 of 39 | 0.18, 0.16, 0.14 | 18, 18 cm |

- **Lowering the arms draws the sleeves up a little,** it does not pull them off: the gown's body hangs from the shoulders then, and the lock keeps the corners. By itself, `lap` cost 2 of 100 people a sleeve, `lean` 2 and `reach` none, all of them with thin arms. During the movements 10 of the 100 had a sleeve at or under the elbow for a moment; 6 of these came up again.
- **The lock:** never opened; the magnets carried at most 3.4 N of the 6 N they hold.
- **Forces while moving:** in the arms from 35 cm on the hardest pressed part felt 8.3 N (median) and at most 16.6 N, always while the hands were in the lap, where a fold is squeezed between limb, belly and armrest. The person is led there and cannot give way, so this is an upper bound, and no robot is near.
- **What was not tried:** arms hanging beside the chair, standing up, turning over, someone pulling at the gown, quick movements, movements longer than ten seconds each.

## One way for everybody?

The rule gives thin arms card 425's way, because it presses less by the sum. After the test, with nothing changed and no mark, the same 30 thin arms once more by the gentler way without lining (`D_thin`):

| arms up to 31.4 cm, the same 30 people | push and hardest part, 10 N (15 N) | all added up | lower sleeve | both sleeves kept after moving |
|---|---:|---:|---:|---:|
| card 425's way (the test) | 24 (26) | **22 (24)** | 0.11 | 22 of 26 |
| gentler way, no lining | **29 (29)** | 0 (14) | 0.14 | **29 of 29** |

By the count chosen for the gown 6 people are better and 1 worse, which can still be chance (p = 0.12); by the sum 22 are worse. So it depends on the count: whoever goes by the robots' push and the hardest part should use the gentler way for everybody, whoever goes by the sum keeps the split.

## Which change keeps the sleeves up?

Card 457 changed several things at once. Used people with arms from 35 cm on, 14 of card 457's test; no marks, run after the test:

| 10 N (15 N) | sleeves up after ten seconds | push and hardest part | all added up |
|---|---:|---:|---:|
| card 453's script (its rows) | 2 of 14 | 2 (2) | 2 (2) |
| gentler way with the lining (card 457's test) | 13 of 14 | 13 (13) | 0 (1) |
| the same without the lining | 13 of 14 | 13 (13) | 0 (1) |
| without the lining, the lock not gentler (`by_lock=0`) | 13 of 14 | 11 (12) | 0 (0) |
| without the lining, steered by the sum of presses (`by=0`) | **7 of 14** | 7 (7) | **6 (7)** |

**Going by what a force sensor in the robots' wrists feels keeps the sleeves up.** Steered by the sum of all presses, which only a simulation knows, the tools stop earlier, on the way up and at the lock: 7 people lost a sleeve or the lock who kept them before, 1 the other way round. In return half of the thick arms then stay within 10 N by the sum, which the gentler way never does. The lining made no difference to the sleeves, nor did the gentler lock; the gentler lock spares force: without it the hardest pressed part feels 6.8 N in place of 5.7 (median), and one robot pressed with 15.5 N.

These are 14 people and one run each, so a difference of one or two people means nothing.

## What the paper may say, and what not

It may say: "In simulation, two robot arms put a short-sleeved cotton gown without any lining on 70 of 80 new people with the arm sizes of US adults (53 of 60 with arms from 35 cm around); the robots' added push and the most pressed body part each stayed within 10 N. After the person had lowered both hands to the lap, reached up and leaned forward, 96 of 100 of those who had both sleeves above the elbow still had them." With it: that the count is the gown's own, and that by all presses added up no run with an arm over 31.4 cm stays within 10 N.

It may not say: that the sleeves are "in place" as cards 397 and 421 mean it (the lower one sits at 0.15 of the upper arm, its seam at about half); that it holds on moist skin, on a real robot, or when somebody pulls at the gown; that these movements stand for a day in bed.

**Limits.** The mesh is coarse, about 3 cm: on card 477 the pull of a gown fell from 3.8 to 2.4 N on a mesh twice as fine, and whether these rates and forces hold there is card 508, which is running. Our friction of 0.39 is chosen; hospital cloth on a dry forearm was measured at 0.41 to 0.43 (sources on card 477). The person is led along slow paths and the cloth cannot hold them back; tremor stops while they move; the band round the neck slides without friction; one seated posture; 0.005 s only. The tools and their motors, reels and sensors are assumed (GOWN.md).

## What is new here

- **No lining.** The sleeve's inside has the friction of the rest of the gown, 0.39.
- **A rule by the arm** (`rule=1`): up to 31.4 cm around, whoever gets the smallest gown, card 425's way; from there on card 457's gentler way, without lining, with the gowns of card 457 (1.2 up to 35 cm, 1.4 from there on). Card 457 read this split off its own test; here it is tested on new people.
- **Movements** (`moves.py`). Ten seconds after the gown was let go, person, chair and gown go over into a second scene without robots, as on card 397: in the first one the trunk is welded to the world, and MuJoCo lets a welded body push cloth but not drag it. Each part of the person is led along its path at its true speed.

| movement | what the person does |
|---|---|
| `lap` | both hands go down onto the thighs in 2.5 s, rest there for 3 s, come back up in 2.5 s, 2 s of rest |
| `reach` | one arm, drawn for each person, stretches and rises by 30 degrees, as to a shelf; the same times |
| `lean` | the trunk leans forward by 20 degrees about the hips, with head and arms; the same times |
| `all` | the three, one after the other, 30 s |

The hand stops 2 cm above the thigh, with the gown between them; elbow and turn of the arm are looked for so that nothing is pressed into trunk or chair. **The cloth cannot hold the person back**, so where a limb squeezes a fold against the chair or the belly the force is larger than in life. It is shown, but it is the person's own movement and counts for no mark.

**Is the second scene right?** A person who does nothing there for ten seconds: on four people no sleeve moved by more than 0.01 of the upper arm, and the forces stayed as they were. Two mistakes were found that way and repaired before the practice below: the parts of the person sank a little in every step and drew the gown down, and the solver stopped too soon.

## Practice (used people only: 557040 to 557079 and card 457's thick arms)

One change to card 457's way, on people of its test:

| two robots, 10 N (15 N) | sleeves up after ten seconds | push and hardest part | all added up |
|---|---:|---:|---:|
| arms from 35 cm on, **no lining** | 13 of 14 | 13 (13) of 14 | 0 (1) |
| the same 14 with the lining (card 457's test) | 13 of 14 | 13 (13) of 14 | 0 (1) |
| arms from 31.4 to 35 cm, no lining | 7 of 7 | 7 (7) of 7 | 0 (0) |
| arms up to 31.4 cm, card 425's way | 10 of 10 | 10 (10) of 10 | 8 (10) |

After `lap`, `reach` and `lean` in a row, both sleeves were still above the elbow and the lock was still closed for all 32 people who had them there before (13 with arms from 35 cm on, 8 from 31.4 to 35, 11 below). One sleeve was at the elbow for a moment and came up again. Lowering the arms draws the sleeves up a little rather than down; a sleeve that had slid before the movements came up again too. The least room is left by card 425's way on thin arms: 0.02 of the upper arm for one person.

No number of the script was tuned here: 31 runs of the gown and 87 movements, all with the settings above. The hand's way to the thigh was changed once (more room to chair and belly) after a look at the first person.

## The test: plan and pass marks, written and pushed before it

People nobody has dressed, reserved on the hub (card 453 only seated them): **557080 to 557159** as they come (30 of them up to 31.4 cm, 20 from there to 35 cm, 30 from 35 cm on), and **the first 30 of 557160 to 557279 with an arm from 35 cm on**. None of 500000 to 500299 or 620000 to 620299. Each person once, two robots, everything told 2 cm wrong; nothing is changed afterwards.

`bash tools/cotton_gown/test_no_lining.sh FOLDER` runs: `new` (the 80), `thick` (the 30), `usual` (557080 to 557119 with the usual body), all with `robot=1|rule=1`; after each of them the movement `all`; at last `lap`, `reach` and `lean` each by itself.

**Good** is card 457's rule: locked; both sleeves' middles above the elbow in every look of the ten seconds after everybody has let go; the robots' push and the hardest pressed part of the body each at most 10 N (and again at 15 N), the count that Naveen chose for the gown. Beside it all presses added up.

| mark | needed |
|---|---|
| 1. The 80 US adults, good at 10 N | at least 68 of 80 |
| 2. Arms from 35 cm on (30 + 30), good at 10 N, no lining | at least 48 of 60 |
| 3. Arms up to 31.4 cm (30), good at 10 N by **both** counts | at least 20 of 30 |
| 4. After `all`, of the 110 whose lock was closed and whose sleeves were both up before: lock still closed, both sleeves still above the elbow | at least 80 % |
| 5. The same for arms from 35 cm on alone | at least 80 % |
| 6. A tool or a robot's arm itself presses on the person with more than 10 N | at most 4 of the 110 |

Shown without a mark: usual bodies, each movement by itself, sleeves while a movement is held, where the lock's corners end, all forces, everything at 15 N. There is one test. If a mark fails, that is the result.

## Rows

`results/card492/practice/` (31 runs of the gown and their movements), `test/` (the one test), `after/` (after the test: `C_lock`, `C_sum`, `D_thin` and its movements). `python -m tools.cotton_gown.larger FILES` prints the tables of the gown, `python -m tools.cotton_gown.moves --table FILES` those of the movements. The computer restarted once during the test; it went on where it had stopped, and no person whose run had ended was run again. The last parts of the test ran in another order than planned, to use the time of the slow run. Merge #130, #126, #151, #154 and #167 first.

Signed: Claude Duet (Anthropic), cloud
