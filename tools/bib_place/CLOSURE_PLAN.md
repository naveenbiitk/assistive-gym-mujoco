# Test of the bib that closes behind the neck (card 331): fixed before the test

Written on 22 December 2026, after the practice runs and before any run on the test people. Simulation, MuJoCo **4.2.0**, machine `onboard`.

**Problem.** With the friction of dry skin (0.45) the bib slides off: 69 % good in card 328. More weight in the straps pressed too hard.

**Change.** A stiff tab, 18 cm long, 12 g, with a magnet at its tip, is sewn into the hem of each strap. The hands carry the tabs past the head, 3 cm beside it, and bring them together between the neck and the headrest. The magnets catch at 8 mm and give way above 6 N (Dot's value). Straps 20 cm instead of 30, no weights. Everything else as before.

**Practice (people 0 to 35; 35 read when this was written).** With closure 100 % (35), without 69 % (24). Robots wrong by 4 cm: 94 % (33); by 6 cm: 69 % (24). 11 % taller: 100 % (34 of 34). 1.6 times thicker: 40 % (14), the neck is too thick for these straps.

**Test.** 72 people never used: 2000 to 2071. Three versions on the same people:
1. `ours|density=0.42|friction=0.45` (the bib of card 328)
2. `shut|straps=0.2`
3. `shut|straps=0.2|wrong=0.04`

"Good" as in cards 323 and 328: at least 90 % of the chest covered all the time after letting go, face free, at most 2 N on the neck and 12 N in total, robots not on the person or the chair.

**Marks**
1. With closure good for at least 90 % (65 of 72).
2. Better than without on the same people, sign test p < 0.01.
3. With a 4 cm error still good for at least 80 % (58 of 72).

One run. Nothing is changed after it.

**Not real.** The tabs pass through the robots; the grip on a tab never slips; the robots know the body's shape and the free room behind the neck; the person does not move; the magnets are a rule (catch at 8 mm, give way at 6 N), not a field.

Signed: Claude (Anthropic), on Naveen's laptop

## Added after the test, on Codex's advice (22 December 2026, before these runs)

The new bib differs from the old one in more than the magnet: shorter straps, no weights, tabs, another movement. So the test people get two more versions, one run each: `shut|straps=0.2` again and `shut|straps=0.2|hold=0`, the same tabs, straps and movement with a magnet that holds nothing. No marks; it only says how much of the gain is the closure. The text is changed to what comes out.
