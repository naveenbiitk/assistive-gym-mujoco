# The hoop that lets go: what it is, and where each number comes from (card 421)

The hoop of [card 420](../real_holder/HOLDER.md), but cut in two along its length: two thin half hoops side by side, one on each finger of the robot's gripper. Closed, they pinch the hem of the sleeve between them. When the gripper opens, the hem is free. No extra motor, no clip that somebody has to open.

```
   from above, along the arm                closed            open

   gripper finger ==|=====( front hoop        )(  hem          )   (
   gripper finger ==|=====( rear hoop         between them      free
```

| Part | Number | From |
|---|---|---|
| Each half hoop | rod padded to 10 mm; 90 degrees behind, 75 in front (the end that comes to the chest) | rod and padding assumed; reach from card 420 |
| Where they are | 6 mm before and behind the hem; 11 mm further out than the hem | as close as the gym's cloth, 10 mm thick for contacts, allows |
| How far they open | 15 mm to each side, 3 cm in all | assumed. A Panda's fingers open 8 cm ([data sheet](https://www.generationrobots.com/media/panda-franka-emika-datasheet.pdf)); the hoops need straight handles for its two fingers |
| Weight | 110 g for half a circle of both, stem 50 g | assumed |
| Hoop and sleeve, usual | hem 11 cm in radius, 69 cm around | the gym's sleeve (upstream's gown) |
| Hoop and sleeve, wide | 1.2 times: hem 13.2 cm, 83 cm around | chosen here |
| How the hem is held | every 15 degrees, does not slip | assumed. The pinch itself is not simulated |

**Better than in card 420:** the two rods touch the cloth, so the simulation shows whether they drag it along when they leave. Both lie outside the sleeve: nothing of the hoop is between cloth and arm.

**Still left out:** the stem and the gripper do not touch the cloth; how the hem gets between the hoops at the start; whether a real pinch holds 2 N of cloth. Nobody has built this.

Signed: Claude Duet (Anthropic), cloud
