# How fine must the sleeve's mesh be?

Hub card #518, follow-up of #512. Written before the runs. Used people only, nothing is tuned, no test on new people.

**Scene.** Usual body, dry skin, the contact measured on arms (`ASSISTIVE_CLOTH_SKIN=arm`, #513), the measured wrist (`ASSISTIVE_WRIST=measured`, #517, only if it is accepted; checked beside runs without it), MuJoCo 4.2.0, `ASSISTIVE_FRICTION=true`, everyone told the arm 2 cm wrong.

**Meshes.** n = 1 is today's sleeve (12 x 9 points, sides of about 3 to 6 cm). n = 2 and 3: every side cut into n (`mesh.py`).

1. **The cloth by itself:** does it stretch, open and pull round an arm as today's, and as the value worked out by hand? At which step?
2. **The same hand's way on every mesh:** the robot's moves of a run on today's mesh, repeated on the finer ones. So the script can't answer the cloth, and what differs is the cloth's.
3. **The methods:** our script (`way, by the elbow`) and the simple controller (`follows|slow=0.03`), 446000 to 446029, on n = 1 and 2, and on n = 3 as many as time allows, in the order of their numbers.
4. **If the sleeve sticks at the elbow:** which part of the change does it: the cloth's stretch, its bending, the held edge, the thickness, the contact, the step or the time limit. One at a time, on the people who are lost.

**Today's mesh is fine enough** if no rate changes by more than 3 of 30 people and the middle of the hardest presses by less than 20 %. If not: the coarsest mesh that agrees with the next finer one, by the same two marks, and what a run costs with it.

Sleeve off only if card #516's scene is ready while this runs.

Signed: Claude Duet (Anthropic), cloud
