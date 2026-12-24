# Helping a weak person out of a chair by the belt's handles: results

Card: research-hub #367. MuJoCo 4.2.0. The plan and its pass marks were committed first ([PLAN.md](PLAN.md), commit 50480af); the 200 test people were simulated once, after that.
Every try is a row in `results/`; `python marks.py` prints the numbers below.

![The same person alone, and with the robot](stand-up.gif)

*Test person 910008, legs that can do 72 % of what getting up takes. Left: alone. Right: with the robot.*

## Answer

**Yes, in simulation.** Two robot arms that feel how the person comes along get **95 % (190 of 200)** of new people out of the chair. Nobody falls. Nobody told the robot how strong they are.
The robot does 27 % of the lifting work (middle), the person the rest. All pass marks are met.

| 200 new people | good | stand | fall | robot's share of the work |
|---|---|---|---|---|
| **two arms, feel their way** | **95 % (190)** | 95 % (190) | 0 % (0) | 27 % |
| two arms, a set way: forward, then up, in 5 s | 88 % (176) | 88 % (177) | 2 % (4) | 28 % |
| two arms, straight up | 49 % (98) | 49 % (98) | 35 % (70) | 31 % |
| ideal hands, feel their way | 94 % (188) | 94 % (189) | 0.5 % (1) | 14 % |
| nobody helps | 0 % (0) | 0 % (0) | 1 % (2) | |

"Good": stands for 4 s, the belt stays 2 cm or more below the ribs' widest place, no foot slides 5 cm, no sinking back by a quarter of the way, no other touch by the robot above 10 N.
"Fall": the hips sink about 9 cm below the seat. The try is stopped there, although the belt may still hold the person.

## The pass marks

| mark | asked | got | |
|---|---|---|---|
| 0. people are weak enough | at most 5 % get up alone | 0 of 200 | met |
| 1. good | 85 % | 95 % (190 of 200) | met |
| 2. in every group | 75 % | a knee gives way 98 % (49 of 50), one side weaker 98 % (49), both legs weak 96 % (48), lets others work 88 % (44) | met |
| 3. falls | at most 3 % | 0 % (0 of 200) | met |
| 4a. better than the set way | 5 points, p below 0.05 | 7 points; 17 people good only with ours, 3 only with the set way, p = 0.003 | met |
| 4b. both knees give way for good | 20 points fewer falls | 3 % (2 of 60) against 30 % (18 of 60) | met |
| 5. no more help than needed | robot does at most 40 % | 27 % (4 to 63 %) | met |
| 6. against ideal hands | at most 5 points behind | 1 point ahead | met |
| 7. sits down gently when it fails | 90 % of those | 10 of 10, hips below 0.12 m/s | met |

## What we learned

- **The help fits the person by itself.** People whose legs can do 55 to 65 % of what is needed get 44 % of the work done for them (39 people), those at 85 to 95 % get 14 % (53 people). The robot only watches how fast the belt comes up.
- **The set way is not bad.** A slow, soft-limited forward-and-up motion gets 88 % up and gives about as much help. What it lacks shows when something goes wrong: 17 of 200 people end neither up nor back on the seat, and 4 fall.
- **Forward first.** The same robot pulling straight up fails for half the people, and 35 % (70) fall, most likely because nothing brings the hips over the feet.
- **Feeling beats knowing.** On 60 more people the same lift for everybody does nearly twice the work and gets fewer people up, and even a lift set from the person's true strength does not do better:

| 60 more people | good | robot's share of the work |
|---|---|---|
| **feels its way** | **97 % (58)** | 30 % |
| lift set from the true strength | 92 % (55) | 57 % |
| same lift for everybody, 40 % of the weight | 85 % (51) | 54 % |
| feels its way, but no pull forward | 83 % (50) | 34 % |

  The gaps to the last two are real (sign tests p = 0.016 and 0.021); the one to the second row can be chance (p = 0.25).
- **It is much safer when things go wrong.** Another try with the same 60 people, now with the worst that can happen:

| 60 people | stand | sat down gently | fall | other |
|---|---|---|---|---|
| both knees give way for good, feels its way | 20 | 34 | **3 % (2)** | 4 |
| both knees give way for good, set way | 9 | 4 | 30 % (18) | 29 |
| legs can do only 45 %, feels its way | 15 | 44 | **2 % (1)** | 0 |
| legs can do only 45 %, set way | 9 | 9 | 23 % (14) | 28 |

![Both knees give way half way up](knees-give-way.gif)

"Other": after 14 s still hanging half way or below the seat's front edge, or sat down harder than 0.5 m/s (one person in each of the first two rows).

*Person 910207. Left: the set way, stopped when the hips are below the seat. Right: the robot holds on, moves the person back over the seat and lets them down.*

## Where it fails

- **High seats.** All 10 misses are on seats of 46 cm or higher (116 of 126 good there, 74 of 74 on lower ones). In 9 the person slides off the front edge of the seat before the legs carry; the robot lifts them back and sits them down. In 1 the hooks did not reach the handles.
- **People who let the robot do the work:** 88 % (44 of 50), the weakest group.
- **The belt still creeps up:** 4 cm in the middle, more than 10 cm in 9 of 200 (most 14 cm, and still 6 cm below the ribs' widest place). Then it squeezes the lower ribs: in 5 % of the people the pushes round the chest add up to more than 480 N, once 1180 N.

## Numbers for the robot (200 people: middle, 95 of 100 stay below, most)

| | middle | 95 of 100 | most |
|---|---|---|---|
| time until standing | 4.8 s | 6.2 s | 8.7 s |
| pull, both hands, of the body weight | 37 % | 53 % | 71 % |
| pull on one hook | 126 N | 226 N | 285 N |
| belt's strap | 114 N | 204 N | 316 N |
| busiest joint, of its largest torque | 39 % | 63 % | 88 % |
| robot against person, belt aside | 0 N | 0 N | 0 N |

The frame never comes near tipping: its weight stays 31 cm or more inside the wheels (frame taken as 90 kg).

## What this does not show

- Simulation only. No real robot, belt or person.
- The simulated person wants to get up, leans forward and balances as well as the legs allow. A confused person, one who resists, or one who cannot hold the trunk is not in it. Strength is for people over 65, measured by others, scaled to be too weak.
- The robot is told the person's size and roughly where the feet are (up to 2 cm wrong). No camera finds the person or the handles.
- The belt starts on the person, pulled snug to 50 N. The hook is a joint that closes within 8 mm of the handle; hook and handle do not rub or miss.
- One hook pulls up to 285 N (29 kg). The arm's joints can do that close to the body, but the maker rates the arm for 14 kg. A product would need stronger arms or a hoist.
- The set way has no "sit down again" step, so part of its trouble in the worst cases is that.
- The person model by itself: the same bodies with legs at 130 % of what is needed get up alone in 90 % of tries (36 of 40, belt on, no robot), so one in ten strong people still fails for reasons of the model.
- Half time steps on 20 practice people: 17 good instead of 19, nobody falls. The result does not hang on the step, but single people do come out differently.
- Walking, turning, putting the belt on: not tried.
