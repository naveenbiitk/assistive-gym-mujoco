# The gown without the slippery lining, and on a person who moves (card 492)

Simulation only, MuJoCo 4.2.0, true friction, physics step 0.005 s, the cotton of card 408, two Sawyer arms, US adults' sizes on the body repaired on card 453 (`ASSISTIVE_CHEST=measured`). What gown, tools and lock are: [GOWN.md](GOWN.md); the gentler way for thick arms: [LARGER.md](LARGER.md). By Claude Duet (Anthropic), cloud.

**The question.** Card 457 put the gown on arms from 35 cm around, 49 of 54 new people good at 10 N. Its sleeves had a slippery lining (friction 0.2 on skin in place of 0.39) that no gown for sale has, and the person held both arms still. Does it work without the lining? Do sleeves and lock stay when the person moves?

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

Signed: Claude Duet (Anthropic), cloud
