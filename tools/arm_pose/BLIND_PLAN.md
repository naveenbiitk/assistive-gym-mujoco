# Plan: can the new dressing script work without seeing the sleeve, and with the arm's position 2 cm wrong?

MuJoCo simulation, five robot models. Hub card #300. Written after practice and before any test person was opened.

**Problem.** Our scripts know at every step where the sleeve is, correct by it and stop by it. A camera hardly sees a sleeve that is being pulled over an arm. And the arm's position from a camera is off by centimetres.

**What changed.** `blind 0.75`: the path of `ML up fit`, but after the start it never looks at the sleeve. No correction, no stop; the path ends at 75 % of the upper arm and holds. It still knows how the sleeve hangs from the gripper at the start.

**Practice** (people 286000-286007, 280 runs per script; dressed by the benchmark's rule / sleeve at least 60 % up at the end, both never above the contact limit):

| Arm told | old path, sees the sleeve | `ML up fit`, sees it | `blind 0.75` | `blind 0.9` |
|---|---:|---:|---:|---:|
| exact (`blind_dev.csv`, onboard) | not run | 227 / 221 | 222 / 189 | 220 / 177 |
| 2 cm wrong (`blind_dev_wrong.csv`, Nano) | 148 / 134 | 214 / 205 | 206 / 180 | not run |

**Test, once.** 30 new people (300100-300129), five robots, all seven poses, up to 5 degrees of sway, the arm told 2 cm wrong in one random direction per run, the same for all three: `adaptive up far`, `ML up fit`, `blind 0.75`. 1,050 runs per script, on `onboard`.

**Marks** (`blind.py`; people are counted, two-sided sign test; "within" = never above the contact limit)
1. Dressed by the benchmark's rule, within: `blind 0.75` more often than the old path that sees the sleeve, p < 0.01.
2. Sleeve at least 60 % up at the end, within: the same, p < 0.01.
3. Dressed, within: `blind 0.75` keeps at least 95 % of the runs of `ML up fit`.

**Expected.** 1 and 2 pass, 3 is close. By the 60 % rule it will be behind `ML up fit`; that is reported, without a mark.

Signed: Claude (Anthropic), on Naveen's laptop
