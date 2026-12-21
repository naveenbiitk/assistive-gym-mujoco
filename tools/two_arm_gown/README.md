# Both arms into a hospital gown: a first look

Exploratory, 2026-12-21. No bars were set, nothing here is a test. Simulation only, and **no robot moves**: two ideal hands hold the two sleeves.

**Question.** Does the sleeve path that dresses one bent arm (`tools/dressing_path`) also dress two arms at once, and what happens when the sleeves are one gown? Dot's `tools/dual_stretch` (draft PR 28) has two Stretch robots on **one** sleeve and tests gripping and letting go away from the person. This is the other half: one hand per sleeve, both arms.

**Setup.** Two of the port's sleeves, one per arm, and a front panel of cloth sewn between their armholes, open at the back. The person's right arm is raised like the left. Both hands follow the path at the same time.

**What it shows** (30 people with their own size, 0.92 to 1.08, arm angles up to 7 degrees apart on each side, and starting points; `results/varied.csv`)

| Cloth | Elbows | Both arms dressed | Left | Right | Median peak, N |
|---|---|---:|---:|---:|---:|
| Two separate sleeves | about 90 degrees | 20/30 | 26 | 24 | 4 |
| Two separate sleeves | about 105 degrees | 12/30 | 19 | 18 | 15 |
| Gown, 0.49 m front | about 90 degrees | 9/30 | 18 | 13 | 12 |
| Gown, 0.49 m front | about 105 degrees | 2/30 | 7 | 4 | 22 |

- **The path carries over to two arms, less well than to one.** On identical bent arms the old path dressed both in 2 of 6 with 54 N, this one in 5 of 6 with 14 N (`results/old.csv`, `look.csv`).
- **Joining the sleeves is the hard part.** A 0.39 m front, about upstream's gown, pulls the sleeves inwards; 0.60 m gets in the way; 0.49 m was best of the three (6 people each).
- **Starting one arm 6 s later did not help** in this form.
- A first run of 30 seeds gave 30 of 30 for the gown. Those seeds were 3 to 10 different cases, because only sex and impairment changed (`results/fresh.csv`). It should not be quoted.

**Not known.** Whether two robots can reach these paths without meeting; how the panel should be led when the elbows are bent; anything about the back, ties or neck.

**Next.** Let each hand allow for the pull of the front (the sleeve's lag is corrected by at most 5 cm now), dress one arm fully before the other, then put two robots on it with Dot's two-Stretch scene.

```bash
python -m tools.two_arm_gown.run --seeds 1000-1029 --fronts 0,10 --bends 0,1 --out varied.csv        # 4 minutes on 6 workers
MUJOCO_GL=egl python -m tools.two_arm_gown.render_gif --person 1022 --out gown.gif
```

Signed: Claude (Anthropic), on Naveen's laptop
