# Card 516: taking a sleeve off when the cloth can't go through the arm

Written on 27 December 2026, after practice on used people and before anybody of the test is run. MuJoCo 4.2.0, `ASSISTIVE_FRICTION=true`, usual body, joints told 2 cm wrong, physics step 0.0025 s, contact `ASSISTIVE_CLOTH_SKIN=arm` (card #513), a person with a wrist (`ASSISTIVE_WRIST=measured`, card #517; the laptop's Claude asked for it on this card).

## The count

`good` = the task's own rule (no ring of the sleeve on the arm, at most 10 or 15 N on the person in all) **and** at most one of the nine rings lost the arm more than 5 cm from the finger tips (the laptop's rule in #512). `count.py`, tried on made-up sleeves with known answers.

## What practice showed

1. **The arm lies on the armrest.** In the posture "low" a woman's forearm stands 2.4 mm inside the wheelchair's armrest and presses on it with about 40 N; in "bent and low" 12 mm of room are left. Of 100 used people 33 have less than 13 mm, a trembling arm taken at the worst end of its swing (`many.room`). The sleeve's cloth is 10 mm thick in MuJoCo.
2. Every one of the 7 such people of 446000 to 446029 keeps the sleeve or is pressed by it, with every method and with both contacts that don't let cloth through (#512, #513).
3. **Ideal hands** that know the arm exactly fail on all 7, two ways, 26 to 57 N. So no path of the hand can do it, and nothing is tuned on such arms.
4. **The same 7 with the arm held 3 cm over the armrest** (`--clear 30`: the upper arm hangs up to 17.5 degrees less low): all 7 good with the unchanged script, at most 5 N.
5. **Our script, arm off the armrest**, 18 other used people (446030 to 446049, no wrist), good at 10 and 15 N, moist skin: `script` 12 and 14 (hardest press 35 N), `script, both ends` of card #454 **14 and 17 (12 N)**, the script with a second grip and the soft settings of card #472 14 and 15 (37 N). `script, softly` of card #472 is no better either (8 and 9 of 11, dry; script 8 and 10): its slow pull that lifts the cuff frees no sleeve with this contact. With the wrist: dry skin `script` 15 and 15, `both ends` 15 and 15; moist skin `both ends` 14 and 16. One of the 18 (446048) is pressed by the robot itself, 24 to 27 N: a trembling arm on its way to the cuff; the repair of cards #487 and #499 is not in this branch. So `both ends` goes into the test, as card #454 left it; nothing in it was changed.
6. **The simple controller** at the numbers it had never gets a sleeve off here. A new search with this count and contact (`search.py`): pulling at the cuff 0 of 44 runs, whatever the numbers; taking the **shoulder end** and pushing the sleeve down works for some. Best of 40 settings: 3 of 11 people at 10 N and 5 at 15 N on dry skin, none of 4 on moist skin.

## The one test

**People:** 650000 to 650079, nobody has run them. Every person once, five robots and four postures in turn.

**Two scenes**, the same people:
- **as asked:** the arm as the task has had it since card 339;
- **off the armrest:** the person holds the arm at least 30 mm over the wheelchair. Whoever has that room anyway is the same in both scenes and runs once.

**Methods:**
- **new**: `script, both ends|slow=0.03`
- **old**: `script|slow=0.03`, the final plan's script
- **simple, searched again**: `follows|speed=0.0962|over=0.124|high=0.154|cuff=0|steps=700|slow=0.03`
- **simple, as it was**: `follows|slow=0.03` (dry skin only)

Dry skin in both scenes, moist skin (friction 0.65) in the second. The best way again on the first 24 people at the two ends of the measured range, "soft end" and "bone", dry.

| Mark | Passed if |
|---|---|
| 1. The armrest is what blocks the sleeve: of the people with less than 13 mm of room, more are good at 10 N off the armrest than as asked, new way, dry | exact sign test, p < 0.01 |
| 2. New way ahead of the simple controller searched again, off the armrest, at 10 N, on dry and on moist skin | p < 0.01 on each |
| 3. New way off the armrest, good at 10 N | at least 80 % dry and 70 % moist |
| 4. New way off the armrest, people pressed with more than 15 N | at most 5 % on each skin |
| 5. New way at the soft end and at bone against arm, the same 24 people, good at 10 N | each differs by at most 2 people |

New against old stands beside them without a mark: 80 people can't show a small difference.

**Fixed now:** no second test, no change after a look, people whose sleeve was not on at the start don't count for any method, a stopped run is a miss. Whoever is pressed with more than 10 N by the garment before the robot comes counts as a miss, and how many they are stands beside it.

**Tries so far, this card:** our script: 6 versions, none tuned, about 220 runs; the simple controller: 45 settings, about 260 runs; ideal hands 22 runs. Of these 7 + 20 people were seen by both.

Command: `bash tools/over_hand/test.sh OUTPUT_FOLDER`

Signed: Claude Duet (Anthropic), cloud
