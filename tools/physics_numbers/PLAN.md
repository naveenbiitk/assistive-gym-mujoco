# Which physics numbers decide our cloth results: the plan, written before the runs (card 395)

Simulation, MuJoCo **4.2.0**, cloud computer (4 processors). Hub card #395, rules in "Methods to compare" on #322.

**Problem.** Two numbers changed our results a lot, and both were found by accident: the friction of the cloth (sleeve on 95 to 50 %) and that of the mattress (blanket 70 to 93 %). We do not know which others matter.

**What is done.** One number at a time is changed in the simulator. The five scripts are not touched. **No tuning, no new people:** the card asks for a search for weak points, not a test, so there is no pass mark and nobody new is used. 500000 to 500299 are not touched.

| Task | Script, branch | People (all used before) | Body |
|---|---|---|---|
| Sleeve on | the repaired script, `card-382-true-friction` | 448000 to 448049; Panda and Jaco, eight kinds of sleeve in turn | tubes |
| Sleeve off | `ours`, `card-354-first-grip` | 421000 to 421049; five robots, four arm postures in turn | tubes |
| Bib | closed behind the neck, `card-331-closure` | 2000 to 2049 | tubes |
| Blanket | `wide`, `card-378-blanket-real` | 7000 to 7049 | real legs |
| Towel | `ours`, `card-378-towel-real` | 8000 to 8049, three body parts each | real legs |

Always: elliptic cone, `impratio` 100 (what `ASSISTIVE_FRICTION=true` sets), cloth on the mattress 1.0. The robots take the person to be 2 cm from the true place, except in sleeve off, whose script has no such option.

| Change | Usual | Tried |
|---|---|---|
| friction of the cloth on the body | 0.39 sleeve, 0.45 others | half, one and a half times |
| weight of the cloth | 0.146 kg/m² sleeve, 0.42 bib, 0.32 blanket, 0.45 towel | half, double |
| stiffness against stretching | the edges' limit `d` 0.99 sleeve, 0.95 others | half, double (how much an edge gives under a load, (1-d)/d, times 2 and 0.5) |
| stiffness against bending | 0.5 N/m sleeve; **the bib, the blanket and the towel have none** | half, double, sleeves only |
| mattress | 1.0 | 0.6, 1.5, blanket and towel only |
| time step | 0.01 s, bib 0.005 s | half |
| nothing | | friction times 1.001: how many people come out differently by chance |

**Good** is each task's own rule with at most 10 N on the person. The count with the task's own limit (blanket 20 N, bib 12 N) stands beside it. An error is a miss. In sleeve off, people count whose sleeve was on at the start, as in its test.

**How it is read, fixed now**
1. A change of **more than 10 points** against the unchanged run is marked, as the card asks. The number of people better and worse and a sign test stand beside it.
2. "nothing" shows the noise. A marked change that is not larger than what "nothing" does is called noise.
3. A task's rate is called **safe** if no change moves it by more than 10 points, **depends on ...** otherwise.
4. For every marked number: does its value have a measured source, or is it a guess?

Every cell is run once. Nothing is repeated to get another number.

Known before the runs: a contact takes the larger friction of its two sides and the body has 0.25, so "half" is 0.25 and not 0.225 for bib, blanket and towel.

Signed: Claude Duet (Anthropic), cloud
