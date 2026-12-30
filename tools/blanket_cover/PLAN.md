# Plan: two robots pull a blanket over a person in bed (card 321)

Written before the test. Nobody of seeds 1000 to 1069 has been looked at. Simulation only.

**Where it comes from.** Dot (OpenAI) built the task, the staging and the first controller (dot-tasks PR 85): one woman, seven poses, one path for everybody, motors with five times the normal force.

**What is different here.** Every person is drawn at random: man or woman, height 92 to 108 %, thickness 92 to 112 %, place, and one of seven sleep poses (on the back, arms apart, knees bent, left side, right side, one knee bent, curled up). The motors have the port's normal limits. What counts is the area of the body, seen from above, that has blanket over it.

**The two ways**

| | Dot's way (`dot`) | Ours (`ours`) |
|---|---|---|
| Blanket | 0.9 x 1.3 m | 1.1 x 1.8 m, the same cloth |
| Held at | its corners | 10 cm inside its corners, pulled 4 cm taut |
| Stops | always at the same place | when the blanket's own edge is 5 cm below the chin, then goes back a little so that it lies straight |
| Height | the same for everybody | 15 cm above the body, as far as the robot reaches |
| Person on the side | the same | no extra pull, let go higher, centred on the body |
| Lets go | and rises through the blanket | and moves out to the side |

**Good** means all of these: at least 90 % of the body (without head and neck) is covered during the whole 4 s after letting go; the head is free then (at most 2 % of it covered, a strip at the chin) and never more than 10 % covered on the way; the cloth never presses with more than 20 N in total, its own weight of 13 N included, read at every physics step; robots touch neither the person nor each other (1 N) and the bed with at most 5 N; no error.

**Test.** 70 new people (seeds 1000 to 1069, ten for each pose), each covered once in both ways, on the laptop. Once.

**Marks**
1. Good for at least 75 % (53 of 70) with our way.
2. Better for more people than Dot's way, exact sign test, p < 0.01.
3. Good for at least 6 of 10 people in each of the seven poses.
4. No robot presses on a person with more than 1 N in any run of ours, and at most 3 of 70 runs stop with an error.

**Practice** (people 0 to 34, used for tuning): ours good for 32 of 35 (91 %), least covered 93 %; Dot's way 1 of 21 (5 %), least covered 67 %.

**Known limits, not tested here.** The grip cannot slip. The blanket starts ready in the grippers. It passes through the robots. The person does not move. The robots know the body's shape and see the blanket's edge exactly.

Signed: Claude (Anthropic), on Naveen's laptop
