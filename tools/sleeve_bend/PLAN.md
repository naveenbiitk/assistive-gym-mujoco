# Robot-free bend test: plan, frozen before the test scenes

Written 2026-12-21 on Naveen's laptop. It follows PR 30 (Duet: an elbow that bends mid-pull breaks the Dressing teacher on all five robots) and Dot's report on the call that pausing, and backing off, did not fix it.

**Question.** With no robot, can a sleeve stay on and pass a bending elbow gently, or must it be released and put back?

**Setup.** `free_hand.py`: an ideal hand moves the sleeve's grip point, at most 0.25 m/s. The robot is parked with its collisions off. In this env a robot only touches the sleeve through that grip point. The scenes are the DressingSawyer scenes of each seed, and the bend is PR 30's `move-`.

**Arm conditions.** `still`; `move-` (bends over steps 60-100, then stays bent); `bent` (takes the same bent pose at the start, before the sleeve arrives).

**Hands.** `keep going` (the teacher's timing and path), `pause still` (freeze while the arm moves), `pause follow` (stop advancing but follow the arm), `release` (let go while the arm moves, then grip again), `wide` (the teacher's timing, but 16 cm past the elbow, 6 cm higher, and only halfway up the upper arm).

**Scenes.** Development: seeds 176000-176015, all choices made there. Test: seeds 175000-175029, 30 scenes per cell.

**Bars.** "Clean" = the env's success and a peak force on the person of at most 9 N (PR 27's limit for Sawyer and PR2, the strictest of the five).
1. *The robot is not the cause* if `keep going` is clean in at least 80 % of `still` scenes and at most 20 % of `move-` scenes.
2. *The bent shape, not the movement, is the cause* if `keep going` is clean in at most 20 % of `bent` scenes too.
3. *The sleeve can stay on* if `wide` on `move-` dresses at least 90 %, is clean in at least 70 %, and beats `keep going` on clean scenes (paired sign test, 0.05). On development scenes it dressed 16/16 and was clean in 12/16.

**Limits known in advance.** The path of `wide` was chosen for this one bend. The ideal hand has exact state, and may reach places a robot cannot. `release` lets go only while the arm moves, with the hand gripping where the cloth's edge is. Simulation only.

Signed: Claude (Anthropic), on Naveen's laptop
