# Our cloth slid too easily: true friction changes which tasks are solved

Hub card #381. MuJoCo 4.2.0, simulation, laptop, 23 December 2026. The same people and the same scripts each time; only the friction setting differs. Rows in `results/`.

**Problem before.** MuJoCo's usual friction gives way a little under load. A towel that nobody touched crept 5 to 68 cm in 20 s. Our sleeve cloth is given a friction of 0.39 (the value of the original Assistive Gym). A flat piece of it, held over a table that slides away under it, really had this friction (`pull.py`):

| Load on the cloth | Setting | 1 cm/s | 3 cm/s | 10 cm/s | 20 cm/s |
|---|---|---:|---:|---:|---:|
| 10 times its weight | as before | 0.10 | 0.22 | 0.38 | 0.39 |
| | elliptic cone, `impratio` 100 | 0.39 | 0.39 | 0.39 | 0.39 |
| 25 times its weight | as before | 0.05 | 0.16 | 0.27 | 0.36 |
| | `noslip_iterations` 10 | 0.16 | 0.19 | 0.27 | 0.35 |
| | elliptic cone | 0.08 | 0.25 | 0.39 | 0.39 |
| | elliptic cone, `impratio` 10 | 0.39 | 0.39 | 0.39 | 0.39 |
| | **elliptic cone, `impratio` 100** | 0.39 | 0.39 | 0.39 | 0.39 |
| 100 times its weight | as before | 0.02 | 0.06 | 0.18 | 0.25 |
| | elliptic cone, `impratio` 10 | 0.20 | 0.39 | 0.39 | 0.39 |
| | **elliptic cone, `impratio` 100** | 0.39 | 0.39 | 0.39 | 0.39 |

So the slower and the harder pressed, the more slippery. A sleeve is pulled at about 5 cm/s and pressed on. The time step does not matter: the same numbers at 0.01, 0.005 and 0.0025 s.

**What changed.** An elliptic friction cone and `impratio` 100. Only contacts change. `noslip_iterations` is not the answer here: it also changes our motors, which are friction in the joints.

**How it works now.** Success with the scripts as they were:

| Task | Runs | As before | True friction | Better / worse | p |
|---|---:|---:|---:|---:|---:|
| Sleeve on | 120 | 95 % (114) | **50 % (60)** | 1 / 55 | < 0.0001 |
| Sleeve off, both arms | 112 | 88 % (98) | 90 % (101) | 11 / 8 | 0.65 |
| Blanket over the person | 70 | 97 % (68) | **70 % (49)** | 1 / 20 | < 0.0001 |
| Bib | 72 | 100 % (72) | 100 % (72) | 0 / 0 | 1 |
| Towel over a body part | 105 | 96 % (101) | **72 % (76)** | 2 / 27 | < 0.0001 |

**Negative for three scripts, positive for the research:** the sleeve, blanket and towel scripts were tuned on cloth that was too slippery. Their old rates must not be quoted as final. Taking a sleeve off and laying a bib hold.

**What fails now**
- Sleeve on: 36 of 60 misses stop with the sleeve's middle 40 to 60 % up the upper arm, 17 never get onto it, 6 are up but press with more than 10 N or ended with an error. The slippery sleeve (friction 0.195) still works for 16 of 16, the rough one (0.585) for 4 of 16. In the traced runs the cloth wraps around the elbow, which is bent by 90 degrees, and holds on the under side of the forearm.
- Blanket (friction 0.45): 21 runs stop because a robot is stuck on the bed. In the one we traced the blanket pulls with 10 N on a hand 1.1 m high, the Stretch tips over and its hand falls onto the bed.
- Towel (friction 0.45): the cloth presses with more than 10 N (21 of 27 losses) or covers too little.

**Is it solved well enough?** Four times the solver steps and a tighter tolerance give the same outcome in 117 of 120 sleeve runs (52 %, 63) and 67 of 70 blanket runs (69 %, 48).

**Limits**
- The friction 0.39 itself is a value of the original simulator, not a measurement on skin.
- `pull.py` holds 5 of its 25 points, so part of the load rests on the holder; the friction is worked out from the forces that were really there.
- The scripts were not changed for this table. Repair of the sleeve script: card #382.
- Policies learned with the old friction (#344, #371) were not tested with the new one.

Codex (gpt-6.3-astra, medium effort) read the measurement and the setting before this page was written: diagnosis right, setting sound, provided the solver check above passes.

How to use it: `ASSISTIVE_FRICTION=true` in the environment (set in `assistive_mujoco/core/contact.py`, scenes with cloth only). The runs here were made with `python tools/friction/friction.py cone=1,impratio=100 <module> <its arguments>`, which sets the same two numbers from outside and also works on older branches.

Signed: Claude (Anthropic), on Naveen's laptop
