# How far does cloth press into a person, and which contact gives the same?

Hub card #513. MuJoCo 4.2.0, simulation, cloud computer, 27 December 2026. Plan: `PLAN.md`, pushed before the runs. Rows: `results/`.

**In short.** At the loads of our tasks a cloth's edge goes 2 to 13 mm into a soft arm and flat cloth less than 1 mm per kPa. Today's contact lets flat cloth in hundreds of times deeper, so deep that a sleeve can be drawn through the arm. The firm contact of cards #508 and #512 is much nearer to a person, but too hard, by a factor of 15, where the robot holds the cloth. `skin.py` hits the measured depths on a level body with every cloth and mesh tried, and round an arm with squares of 5 cm or less. With it, as with the firm contact, both sleeve tasks lose: taking a sleeve off falls from 24 to 16 of 27 used people with our script and from 16 to 0 with the simple controller, at 10 N.

## 1. What was measured on living people

First read on 27 December through a fetch tool that returns a summary of the page. The numbers that set the contact were then checked against the originals, page by page, the same day:

- **Checked, all as used here:** force and depth of all 12 places in `measured.py` (FP430, table 12, page 27, and table 13, page 29); the probe, 14 x 14 mm with 2 mm round edges (FP430, figure 5, page 11); the impact slopes (second report, table 2, page 15).
- **Not checked:** Zheng, Mak and Lue 1999 (14.0 ± 5.0 and 58.8 ± 1.7 kPa, 0.353 N per mm, 16 to 20 mm of tissue), because the site wanted proof of a human visitor. The contact and the arm's range come from FP430 alone; this paper is the second opinion, the check of the hand calculation and the lower end of the layer's thickness.
- **Not checked either:** the other papers in the table.

| Source | People | What |
|---|---|---|
| Behrens and others, report FP430 of the German accident insurance (DGUV), 2019, tables 12 and 13. <https://www.dguv.de/projektdatenbank/0430/ab_18.12.2019_fp430_englisch.pdf> | 36 to 39 values a place on the limbs (18 on the chest muscle), from about a dozen people: the second report's table 1 (page 13) gives this group as 10 people with 3 repeats | metal face 14 x 14 mm with a 2 mm round edge, pressed slowly until it first hurt: force and depth. Force and depth are two lists with their own medians, not pairs |
| Behrens and Zimmermann, final report on biomechanical corridors, 2021, table 2. <https://presse.dguv.de/medien/ifa/en/fac/kollaborierende_roboter/ifa-skl_final_report.pdf> | over 100 | the same face, but as an **impact**: slope of the first part, scaled up by the authors to a round body of 30 mm (page 12; 1.44 times for the forearm). Says itself that slow pressing gives lower slopes (page 11). Not used in any number here |
| Zheng, Mak and Lue 1999, J Rehabil Res Dev 36(2), 71-85. <https://core.ac.uk/download/61011631.pdf> | 3 men (forearm) | flat 9 mm probe, up to 5 N: Young's modulus 14.0 ± 5.0 kPa relaxed, 58.8 ± 1.7 tense; one curve with 0.353 N per mm |
| Zheng and Mak 1999, IEEE Trans Rehabil Eng 7(3). <https://scispace.com/pdf/effective-elastic-properties-for-lower-limb-soft-tissues-49aa7xnwo2.pdf> | 8 adults (leg) | the same probe: 10.4 to 89.2 kPa; standard deviation between people 23 to 43 % |
| Remus and others 2024, <https://pmc.ncbi.nlm.nih.gov/articles/PMC11157078/> | 10 men (belly) | ball of 10 mm radius: 10 N at roughly 9 to 25 mm; force grows with depth to the power 1.3 to 1.7 |
| Fougeron and others 2020 (thigh, 7 adults) <https://moodle.insa-lyon.fr/pluginfile.php/275766/mod_folder/content/0/Thigh%20Soft%20Tissues.pdf>; Dubuis and others 2010 (one leg under a compression sock, 1.4 to 4.8 kPa) <https://core.ac.uk/download/52618058.pdf> | 7; 1 | shear modulus 3.2 ± 1.3 kPa relaxed, 13.7 ± 6.5 tense; fat 19.4 kPa, muscle 62.4 kPa |

- **Not found:** the tip of the elbow in any paper; a cloth's edge or a strap pressed into skin with its depth; everyday sleeves with pressures in kPa. A close-fitting suit pressed the elbow with 14 to 16 kPa at its worst points (one person, <https://apps.dtic.mil/sti/trecms/pdf/AD1157449.pdf>), and clothes begin to be uncomfortable at about 6 to 10 kPa (Denton, quoted there; converted).
- **Not readable for us:** the largest set, 100 adults, arm and leg (Schimmoeller and others 2019, page refused; its data need an account).
- **Other dressing simulations** (Deep Haptic MPC, arXiv 1709.09735; Clegg and others, arXiv 1909.06682) don't say how soft their person is. A 2026 care benchmark (arXiv 2609.02402) fits its soft parts to a care doll, not to people.
- **ISO/TS 15066** gives 30 N per mm for the upper arm and 40 for the forearm (as quoted in arXiv 2311.13814). They stand for blows by a robot, and the second report above says that they were never checked by experiment. Not for cloth.

## 2. The depths that our forces should give

A probe of 2 cm² is neither an edge nor flat cloth. `measured.py` goes over by hand: a soft layer on bone, linear and elastic. It repeats the one measured curve of the forearm to 5 % (0.334 against 0.353 N per mm).

| Place | Young's modulus used (kPa) | Cloth's edge, 100 N per m (10 N along 10 cm) | Flat cloth, per 1 kPa |
|---|---|---|---|
| **Soft arm** (forearm muscle, side of the upper arm, inner elbow) | 9 to 71 | **2 to 13 mm, middle 6** | **0.05 to 0.8 mm, middle 0.3** |
| **Bone near the skin** (forearm over the radius, shin, kneecap; nearest we have to the elbow's tip) | 13 to 160 | **1 to 8 mm, middle 3** | **0.01 to 0.2 mm, middle 0.06** |
| Thigh and calf | 9 to 42 | 5 to 20 mm, middle 10 | 0.2 to 2.4 mm, middle 0.8 |
| Chest muscle; belly | 9 to 56; 4 to 21 | 3 to 17, middle 9; 10 to 50, middle 26 | 0.1 to 1.6, middle 0.7; 0.7 to 7.6, middle 3 |

The ranges hold one standard deviation (it mixes people with repeats on the same person), the layer's thickness and the way force grows with depth. Two independent sources agree on the forearm (13 to 71 and 9 to 61 kPa).

**Assumed, not measured:** the layer's thickness at most places; that force grows with depth to the power 1.3 to 1.7 on the arm as on the belly; a layer of one material; nothing slides. Above about 200 N per m the skin stiffens and the numbers are too deep.

## 3. Where our contacts are

A contact in MuJoCo is as stiff as the cloth's point is heavy. By hand: depth = pressure x (1 - d) x T² / (weight per area). Checked in 4.2.0. The points in the robot's hand weigh 5 g, 25 times a free point of the sleeve, so they are 25 times harder.

Sleeve's cloth on a level body, mm (range to hit: soft arm):

| Contact | Flat cloth, per 1 kPa | Free edge, 100 N per m | Edge in the hand, 100 N per m |
|---|---|---|---|
| Should be | 0.05 to 0.8 | 2 to 13 | 2 to 13 |
| **Today** (0.95) | **157 to 232** | goes through | 10 to 19 by hand; went through on the usual mesh |
| 0.99 | 32 to 37 | goes through | 3.9 (finer mesh 2.0) |
| **Firm** (0.999, cards #508 and #512) | 3.2 to 3.7 | 14 (finer 23) | **0.4 (finer 0.2)** |
| **Like skin** (`skin.py`, arm) | **0.30** | **6.0** | **6.1** |

- **Today's contact is about 500 to 800 times too soft for flat cloth.**
- **Firm is the nearer of the two, and wrong in both directions:** 4 to 5 times deeper than the soft end of the range for flat cloth, and at the hand's edge 15 times harder than a soft arm and 8 times harder than skin over bone.
- **0.99** is right at the hand's edge alone.
- **No single `solimp` can be right,** because held points, free points and light and heavy cloth each need their own.

## 4. A contact that gives way like a person

`skin.py` gives every point the stiffness that the body has under its share of the cloth: inside by its area, on the edge by its length of edge. It uses `flex_solimp` and, for the edge's and the hand's points, `body_invweight0`, the inverse mass that MuJoCo takes for a constraint's softness. Masses, friction, the fabric's edges and the hold of the hand stay as they are. The stiffness comes from the middle values above; nothing was tuned on a task.

| Mark (set before) | Result |
|---|---|
| 1. Depth within 10 % of the middle value: four cloths, two meshes, flat and both edges, on a level body | **met**, off by at most 2.5 % for arm, bone and leg |
| 2. Steady at rest, under 1 % | **met**, at most 0.3 % |
| 3. Tight cloth drawn over a 5 cm arm: pull within 15 % of a rope's, trembling under 5 % | **missed** in general, see below |
| 4. Cost | 3 people alone on the idle machine: 138 s, today's contact 98 s and the firm one 108 s at the same half step, **1.4 times** and 1.3 times. Today's at the plan's full step takes 55 s, so half the step and this contact together cost **2.5 times** |

On a **round** arm (5 cm, added after the plan) the sleeve's and the bib's edges stay within 2 % for "arm"; flat cloth goes in 0.2 to 0.9 mm per kPa instead of 0.3, because a flat triangle cuts through a round arm. The 10 cm squares of blanket and towel are too coarse for an arm: flat cloth shook itself apart there with firm and skin contacts, and held on squares of 5 cm.

**Tight cloth trembles, and no contact cures it.** Sleeve's cloth, 5 N per m, usual mesh, pull as a part of a rope's:

| Physics step | Today | 0.99 | 0.999 | Like skin, arm |
|---|---|---|---|---|
| the task's (5 ms) | 0.89 | 0.74 | 0.48 | 0.47 |
| half | 1.25 | 0.99 | 0.84 | 0.79 |
| a quarter | 1.27 | 0.99 | 0.92 | 0.87 |

The cause is the step: a wave may cross at most one square of the mesh in it (card #512). At 25 N per m today's contact lets the strap go right through the arm. Damping of the points (0.05 N s/m) brought half the step to 0.99 of the rope, but it is a brake on the cloth that nobody has measured, so it isn't taken over.

## 5. Small look at used people

30 used people (446000 to 446029), nothing tuned, no test. Today's, 0.99 and firm rows are card #512's; two of today's runs repeat here to the digit. Today at the plan's step, the others at half of it.

**Sleeve on**, 30 people:

| Contact | Our script, 10 N | 15 N | Hardest press, N (9th of 10; most) | Simple controller, 10 N | 15 N | Hardest press, N |
|---|---|---|---|---|---|---|
| Today | 28 | 28 | 5.5; 8 | 22 | 25 | 11; 31 |
| 0.99 | 23 | 25 | 12; 17 | 19 | 20 | 33; 35 |
| **Skin, soft end** | 25 | 26 | 10; 12 | 21 | 21 | 25; 44 |
| **Skin, arm** | 23 | 26 | 10; 12 | 19 | 21 | 36; 57 |
| **Skin, bone** | 24 | 26 | 13; 16 | 19 | 20 | 48; 70 |
| Firm, 0.999 | 24 | 24 | 16; 19 | 19 | 20 | 78; 92 |

- **The rates lie beside the firm contact's, not beside today's,** over the whole measured range. For one contact alone the loss is not proven (our script, arm: 5 people lost, none won, p = 0.06).
- **The hardest presses depend on the softness:** the simple controller's worst is 44 N at the soft end and 70 N over bone. They are read where the held edge meets the elbow (card #512 traced them), the place nobody has measured. So a force there has a range, not a value.

**Sleeve off**, the 27 of 30 people whose sleeve was on at the start with every contact:

| Contact | Our script, 10 N | 15 N | Simple controller, 10 N | 15 N |
|---|---|---|---|---|
| Today | 24 | 26 | 16 | 27 |
| **Skin, arm** | **16** (p = 0.008) | **16** (p = 0.002) | **0** (p < 0.001) | **0** (p < 0.001) |

- With the firm contact card #512 finds nearly the same on 25 of them: 14 and 15 with our script, 0 and 1 with the simple controller.
- **Why the simple controller falls to nothing:** card #512 counted 17 of its 17 sleeves leaving sideways through the arm with today's contact, and none with our script. The rows fit that: the cloth is up to 181 mm inside the person with today's contact, and 16 mm at most with this one.
- Our script's misses are hard presses: over 10 N for 10 of 27 people, 106 N at the most.

Not looked at: bib, blanket, towel and the learned methods with this contact. The scripts were tuned on the soft contact, so a lost person is a fault of script and contact together, not proof that the task can't be done.

## 6. What the paper may say, and what not

**May say**
- which contact it used, in mm: today's lets the sleeve's flat cloth sink in by about 0.1 to 0.2 m per kPa, where living arms give way by 0.05 to 0.8 mm;
- which contact replaces it and where its numbers come from: probe measurements on living arms, legs and trunks, with their spread;
- that rates with that contact were run at three stiffnesses (soft end, arm, bone), if the final test does so. In sleeve on they differ by at most 2 of 30 people.

**May not say**
- that forces under the cloth are those on a real person: the contact is far off, and tight cloth pulls 10 to 50 % less than a rope would once the contact is firm;
- anything in mm about the tip of the elbow: nobody measured it, so far as we found;
- that `skin.py` is validated on people. It repeats probe measurements through a hand calculation; no cloth on a real arm was measured.

## 7. The setting we suggest

For all cloth tasks: `ASSISTIVE_CLOTH_SKIN=arm`, half the plan's step, with "soft end" and "bone" beside it for the forces. For blanket and towel over the legs "leg", and squares of 5 cm instead of 10, because the coarse ones can't lie round a limb. Not tried there with people. If one plain number is wanted: 0.999 is much nearer to a person than today's, but its forces at the robot's grip are too high.

## 8. How sure

| | |
|---|---|
| Today's contact is far too soft for flat cloth | sure: a factor of hundreds against a spread of 16 |
| One `solimp` can't fit held and free points | sure: mechanics, checked |
| The middle value for a soft arm | fair: about a dozen people in one source and 3 in the other, a factor of 2 either way |
| Skin over bone, and above all the elbow | weak |
| The rates in section 5 | a hint: 30 used people, scripts tuned on the soft contact |

## Repeat

```
export ASSISTIVE_FRICTION=true
python -m tools.skin_contact.measured OUT.csv
python -m tools.skin_contact.plain OUT.csv flat            # edge, held, round, strap
ASSISTIVE_CLOTH_SKIN=arm python -m tools.skin_contact.run --task "sleeve on" --step 0.0025 --methods "follows|slow=0.03;way, by the elbow" --people 446000-446029 --workers 4 --out OUT.csv
```

Signed: Claude Duet (Anthropic), cloud
