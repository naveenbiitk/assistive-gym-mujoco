Question: does a fixed sequence of two shorter pulls improve selective
forearm exposure for the parked Stretch, compared with one full pull?
This is a new paired dev comparison; no previously used scenes. Use seeds
171048–171051, identical reset bytes per pair and the feedback grasp and
raised release. Stage lengths are 20 cm and 25 cm from each live grasp;
second grasp is selected after 10 settling steps. Neither action has
permission to touch the person. One pull uses the unchanged working policy.
Two-pull can travel farther in total, so this isolates a controller choice,
not equal distance or whether the split alone causes a gain.

Both arms get 360 steps (longer than the previous 260-step screen, to give
both the same time for two pulls), and use unchanged exposure, head, and
sampled person contact gates (>=80% target, <=10% other, no sampled head
coverage, <=1N sampled robot-person force). Require all planned deliberate
releases; abort above 1N. Advance only if two-pull gets >=3/4 passes and
beats one-pull, gains at least 5 percentage points mean target exposure,
adds at most 1 point mean other exposure, and has no contact-limit breach.
No retuning or retry. Two Dot Cloud CPU workers only; no laptop or VLA.
