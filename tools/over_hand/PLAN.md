# Card 516: taking a sleeve off when the cloth can't go through the arm

Written on 27 December 2026, after practice on used people and before anybody of the test is run. MuJoCo 4.2.0, `ASSISTIVE_FRICTION=true`, usual body, joints told 2 cm wrong, physics step 0.0025 s, contact `ASSISTIVE_CLOTH_SKIN=arm` (card #513).

## The count

`good` = the task's own rule (no ring of the sleeve on the arm, at most 10 or 15 N on the person in all) **and** at most one of the nine rings lost the arm more than 5 cm from the finger tips (the laptop's rule in #512). `count.py`, tried on made-up sleeves with known answers.

## What practice showed

1. **The arm lies on the armrest.** In the posture "low" a woman's forearm stands 2.4 mm inside the wheelchair's armrest and presses on it with about 40 N; in "bent and low" 12 mm of room are left. Of 100 used people 33 have less than 13 mm, a trembling arm taken at the worst end of its swing (`many.room`). The sleeve's cloth is 10 mm thick in MuJoCo.
2. Every one of the 7 such people of 446000 to 446029 keeps the sleeve or is pressed by it, with every method and with both contacts that don't let cloth through (#512, #513).
3. **Ideal hands** that know the arm exactly fail on all 7, two ways, 26 to 57 N. So no path of the hand can do it, and nothing is tuned on such arms.
4. **The same 7 with the arm held 3 cm over the armrest** (`--clear 30`: the upper arm hangs up to 17.5 degrees less low): all 7 good with the unchanged script, at most 5 N.
5. PRACTICE_TABLE

## The one test

**People:** 650000 to PEOPLE_END, nobody has run them. Every person once, five robots and four postures in turn.

**Two scenes**, the same people:
- **as asked:** the arm as the task has had it since card 339;
- **off the armrest:** the person holds the arm at least 30 mm over the wheelchair. Whoever has that room anyway is the same in both scenes and runs once.

**Methods:** METHODS

Dry skin in both scenes, moist skin (friction 0.65) in the second. The best way again on the first 24 people at the two ends of the measured range, "soft end" and "bone", dry.

| Mark | Passed if |
|---|---|
MARKS

**Fixed now:** no second test, no change after a look, people whose sleeve was not on at the start don't count for any method, a stopped run is a miss. Whoever is pressed with more than 10 N by the garment before the robot comes counts as a miss, and how many they are stands beside it.

**Tries so far, this card:** TRIES

Command: `bash tools/over_hand/test.sh OUTPUT_FOLDER`

Signed: Claude Duet (Anthropic), cloud
