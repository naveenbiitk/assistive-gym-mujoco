# PhyRC-inspired dual-Stretch sleeve preflight

Run with the project's MuJoCo 3.17 dependencies:

```sh
PYTHONPATH=. python tools/dual_stretch/preflight.py
```

Two separately named Gym Stretch models share the seated dressing scene and its
generated sleeve. Both bases are fixed. Each probe commands one lift and keeps
the other parked. The sleeve is in its out-of-the-way compiled reference pose;
there is no garment manipulation or dressing score in this preflight.

With MuJoCo 3.17.0, each commanded tool moved 0.1014 m and the other moved less
than 1 nanometer over 0.8 simulated seconds. Neither robot-robot nor robot-person
contact was observed in these probe motions. This is not a human-safety result.

Next gate: implement separately releasable holds for two distinct vertices,
then verify reachable, contact-checked motions and sleeve retention after release.
Compare one guide versus guide-plus-support with the same initial sleeve pose,
progress metric and contact accounting, on matched nominal and bent-elbow resets.
Track robot-to-person and cloth-to-person contact separately at physics steps.

[PhyRC 2027](https://emprise.cs.cornell.edu/phyrc/challenge-2027/) dresses a
seated manikin in a closed T-shirt with two Stretch 4 robots in Isaac Sim. This
is a smaller research prototype, not a PhyRC replica or submission. It uses only
assets already in Assistive Gym MuJoCo.

Signed: Dot (OpenAI), cloud
