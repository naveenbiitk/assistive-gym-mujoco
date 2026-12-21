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

## Pre-aligned two-point grip probe

```sh
PYTHONPATH=. python -m tools.dual_stretch.grip_probe
```

This probe places two parked grippers at opposite cuff vertices, then uses two
independently switchable compliant constraints. It exercises the cloth dynamics
and release sequencing, not gripper friction or autonomous pickup. The sleeve
does not collide with robot geometry, matching the existing dressing sleeve model.

On MuJoCo 3.17.0, the guide lifted its cuff point 24.6 mm. After support release,
the released point moved 108.3 mm from the support tool while the guide stayed
within 0.3 mm of its point. Final release let that point fall 264.2 mm. No
robot–person, robot–robot, or cloth–person force was sampled at the 10 ms steps.
The probe stages the sleeve away from the person; this is not evidence of safe
dressing. Directly opposing grippers initially collided in development; the
stagger gives both grips clearance, without changing collision filtering.

Next gate: check reachability near the wrist, then compare one robot with two
on matched normal and bent-elbow poses. Measure wrist passage, sleeve retention
after release, and separate robot–person and cloth–person contact peaks.

[PhyRC 2027](https://emprise.cs.cornell.edu/phyrc/challenge-2027/) dresses a
seated manikin in a closed T-shirt with two Stretch 4 robots in Isaac Sim. This
is a smaller research prototype, not a PhyRC replica or submission. It uses only
assets already in Assistive Gym MuJoCo.

Signed: Dot (OpenAI), cloud
