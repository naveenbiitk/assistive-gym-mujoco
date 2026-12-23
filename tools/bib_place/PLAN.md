# Plan: two robots put a bib on a person in a wheelchair (card 323)

Written before the test. Nobody of seeds 1000 to 1071 has been looked at. Simulation only.

**Where it comes from.** Dot (OpenAI) built the task, the staging and the first controller (dot-tasks PR 87): one woman who sits upright, one path, motors with five times the normal force. There is a second version of it with a magnet that closes behind the neck; it is not compared here.

**What is different here.** Every person is drawn at random: man or woman, height 92 to 108 %, thickness 92 to 112 %, arms, and one of six postures (upright, leaning forward, back, left, right, head down). The motors have the port's normal limits. What counts is the area of the chest, seen from the front, that has the bib before it.

**The two ways**

| | First version (`dot`) | Ours (`ours`) |
|---|---|---|
| Bib | 0.40 m wide, closed part 0.40 m | 0.60 m wide, closed part 0.45 m |
| Cloth | 0.64 kg per square metre | 0.35 kg per square metre, 120 g in the ends of the straps |
| Held | by the hands | by a clip on a short rod, 20 cm inwards and 13 cm up: a Stretch cannot reach over tall shoulders |
| Straps lie | 12 cm or more from the neck's middle | about 10 cm from it, where the shoulder is flat |
| Stops | always at the same place | when the bib's opening is 6 cm below the neck |
| Height and path | the same for everybody | follow the shoulders, stay clear of the head, the headrest and the backrest |

**Good** means all of these: at least 90 % of the chest (a strip of 24 cm along the body's middle, from the waist to the neck) is covered during the whole 4 s after both robots let go; at most 2 % of the face is covered then; the cloth presses on the neck with at most 2 N and on the whole person with at most 12 N, read at every physics step; robots touch neither the person nor each other (1 N) and the chair with at most 5 N; no error.

The 2 N for the neck are ours. The first version's limit was 0.1 N, but a strap that lies close to the neck touches it. 2 N is about the weight of 200 g.

**Test.** 72 new people (seeds 1000 to 1071, twelve for each posture), each once in both ways, on the laptop. Once.

**Marks**
1. Good for at least 75 % (54 of 72) with our way.
2. Better for more people than the first version, exact sign test, p < 0.01.
3. Good for at least 7 of 12 people in each of the six postures.
4. No robot presses on a person with more than 1 N in any run of ours, and at most 3 of 72 runs stop with an error.

**Practice** (people 0 to 59, used for tuning): ours good for 56 of 60 (93 %); first version 10 of 40 (25 %).

**Known limits, not tested here.** The clips cannot slip. The bib starts ready in the clips. It passes through the robots. The person does not move. The robots know the body's shape and see the bib's opening exactly.

**Corrected after the test** (found by Codex; the code and the marks did not change): our way stops when the front edge of the opening is 6 cm *above* the base of the neck, not below it. The chest is counted up to 4 cm below the base of the neck. The neck's force includes the head.

Signed: Claude (Anthropic), on Naveen's laptop
