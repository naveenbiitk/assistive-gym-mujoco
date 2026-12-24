# The holder: what it is, and where each number comes from (card 420)

A half hoop on a short stem. The robot's own gripper takes the stem's handle, **in line with the robot's last joint**. The stem points out along the elbow's own axis, so the turn that the sleeve's opening needs at the elbow is a turn of that one joint. Nothing in the holder moves.

```
   sleeve's opening, seen along the arm                     from above

        . - ~ ~ - .                                    gripper ==|====( hoop, edge of the sleeve on it
      /    cloth    \\ <- hoop, 75 degrees                         stem 8 cm
     |      arm      |====== stem ==[ gripper, last joint
      \\             / <- hoop, 90 degrees
        ' - _ _ - '
```

| Part | Number | From |
|---|---|---|
| Hoop: radius | 11 cm | the sleeve of the gym (upstream's gown), half its opening |
| Hoop: reach | 90 degrees behind, 75 in front (the end that comes to the chest) | tuned here on used people |
| Rod | 6 mm aluminium, padded to 12 mm | assumed |
| Weight of the hoop, 83 g | rod 24 g (6 mm aluminium, 2.70 g/cm³, 32 cm), padding and edge clip 59 g | rod: computed; padding and clip: assumed |
| Stem with handle | 8 cm, 50 g | assumed |
| How the edge is held | every 15 degrees along the hoop, does not slip | assumed: an edge clip as on a bag's rim |
| Whole holder | 133 g | sum. A Panda carries 3 kg, its hand holds with 70 N ([data sheet](https://www.generationrobots.com/media/panda-franka-emika-datasheet.pdf)) |
| Turning range | about 90 degrees needed | Panda, last joint: 332 degrees, 12 N m ([Franka](https://frankaemika.github.io/docs/control_parameters.html)). The gym's robots give at most 8 N m in every joint here |

**Compared with it:**

| Way of turning | What it is | From |
|---|---|---|
| Servo in the holder | 77 g more, a box of 28.5 x 34 x 46.5 mm on the stem, at most 1.0 N m | [Dynamixel XL430-W250](https://emanual.robotis.com/docs/en/dxl/x/xl430-w250/): 57.2 g, 1.4 N m at 11.1 V when stalled; bracket 20 g and the limit of 1.0 N m assumed |
| Free swivel | the hoop turns about the stem, friction 0.005 N m | assumed (a small ball bearing) |
| Card 408's bow ("magic") | no body, turns by itself | a rule of the simulation |

**In the simulation.** The edge's 12 points are tied to the hoop, so cloth and holder pull at each other and at the robot's joints. Rod, stem and servo touch the person, the wheelchair and other links of the robot; what they press on the person counts, together with cloth and arm. **Left out:** the cloth does not touch the rod, the stem or the robot. The robot carries the holder's weight without effort, as every tool in the gym (a real arm is told the weight of its load). The padding is as hard as the gym's other surfaces, so real foam should press less.

**No measured holder exists.** Nobody has built this one. Published grippers for dressing pinch the edge at one place, for example [a 235 g gripper for trousers](https://arxiv.org/html/2512.09462v1) and the [DressGripper](https://usiena-air.unisi.it/retrieve/fb737e4d-b45d-4a38-9975-d73d914175ae/The_DressGripper_A_Collaborative_Gripper_With_Electromagnetic_Fingertips_for_Dressing_Assistance.pdf).

Signed: Claude Duet (Anthropic), cloud
