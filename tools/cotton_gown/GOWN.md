# The gown, the two tools and the lock: what they are, and what is assumed (card 425)

Simulation only. Nobody has built these tools.

**The gown** (`pattern.py`). A front, two back halves that are open behind, two short sleeves, sewn along the threads from flat pieces: 911 points, 0.22 kg of the cotton measured for card 408 (175 g/m2). Front 62 cm wide, shoulder to hem 90 cm, armholes 11 cm in radius. For arms more than 5 cm in radius (31 cm around) the armholes, sleeves and body are 1.2 times as wide. The threads stretch and bend as measured; the mesh is about 3 cm wide, so small folds are missing.

**The two tools** (`scene.py`), one for each side:

| Part | What it does | Known or assumed |
|---|---|---|
| Hoop: two thin rods round two thirds of the armhole, open towards the person's middle | holds the armhole open while the arm goes in | card 421's hoop; its opening of the rods was tested there on a sleeve |
| Clamp: two flat fingers, 17 cm long | holds the shoulder seam from the armhole to the gown's upper back corner | card 359's clamp |
| Motor 1 swings the clamp sideways, motor 2 raises it (3 N m each) | ahead of the hoop while the sleeve goes on, to the back of the neck for the lock | assumed, 77 g for both |
| Stem, 8 cm, in line with the arm's last joint | the hoop turns at the elbow by that joint alone | card 420 |

**The lock.** A tab at each upper back corner, with magnets every 1.5 cm from 6 to 27 cm. The two tabs are laid over each other behind the neck; the first pair of magnets within 8 mm catches. A magnet pair holds 6 N (card 407). The tabs are elastic: the clamp holds its tab stretched to twice its length, with 2 N, and once it is let go the two tabs draw the gown's corners together behind the neck. **Assumed:** the row of magnets; the elastic; that a clamp holds its tab straight and stretched.

**The band round the neck** is a cord that slides round the neck without friction. A real band grips a little, so in the simulation the gown can slip to one side more easily than in life: one sleeve sits lower, the other higher. That is against us.

**The person** (`people.py`) sits in a wheelchair, both arms held forward and nearly level, not perfectly still: no impairment, weakness, limited movement or tremor, as the gym draws it. `usual`: the gym's body with real legs, 0.92 to 1.08 times as tall and 0.90 to 1.15 times as thick. `real`: arms, trunk, legs, neck and shoulders from tables of US adults (card 418). An arm that hangs limp is card 405, not this one.

**The robots** (`arms.py`): one Sawyer arm at each side of the chair, two in all. Where each stands and how it is bent at the start is chosen beforehand for every person, out of some hundred tries, so that the whole way is in reach. The joints are springs (600 N m per radian at the shoulder, 60 at the wrist) that push with half or less of what the real arm can. From the moment the grippers open they are a quarter as stiff, so that a hoop that catches on the arm gives way. The grippers are plain cylinders, the tools are taken to be in the hands already, and nobody has checked whether two such arms fit beside a bed or a wheelchair in a real room.

**What the robot knows:** the person's joints and outline, all wrong by the same 2 cm; how thick arm, shoulder and neck are (a tape measure); where its own tools are, and from that how far up the arm its hoops must be; how hard the gown pulls on each tool; how hard gown and tools press on the person in all. The last one is the common rule of the comparison (hub #322); a real robot would have to work it out from its hands.

**How it is computed.** MuJoCo 4.2.0, physics step 0.005 s (at 0.01 s this cotton slides on too easily, card 423). The equations of each step are solved with conjugate gradients instead of Newton's method, to the same tolerance of 1e-8: from the same moment, five steps later, no point of the gown was more than 0.05 mm off from a solution ten thousand times as exact, and the press on the person was within 0.1 N, as with Newton's method. A run takes less than half the time.
