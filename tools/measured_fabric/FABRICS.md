# The numbers of the measured sleeve (card 408)

**No Kawabata test of a fabric sold for hospital gowns was found.** The main fabric is a plain cotton for which one paper gives all four numbers, so nothing has to be mixed. It is 175 g/m²; patient gowns are 110 to 135 g/m² ([seller](https://www.shdmedical.co.uk/resources/files/standard-patient-gowns.pdf)). The others show how much each number matters.

The Kawabata test pulls a piece 20 cm wide with up to 490 N/m (500 gf/cm). 1 gf/(cm degree) of softness askew is 56 N/m per radian.

| Fabric, all plain woven or not stated | Weight g/m² | Stretch at 490 N/m | Askew, gf/(cm degree) | Bending, gf cm²/cm | Source |
|---|---:|---:|---:|---:|---|
| **Cotton, untreated control** | 175 | 9.14 % (energy 15.10 gf cm/cm²) | 2.81 | 0.103 | Table 4 of [PMC5452122](https://pmc.ncbi.nlm.nih.gov/articles/PMC5452122/) |
| Polyester, control sample | 158 | 2.29 % | 23.7 N/m at 7.8 degrees, about 3.1 | not given | [PMC6316920](https://pmc.ncbi.nlm.nih.gov/articles/PMC6316920) |
| Polyester and viscose with cotton across | 114 | not given | 3.06 and 2.09 | not given | fabric 4 in [Shanbeh 2019](https://journals.sagepub.com/doi/pdf/10.1177/1558925019867520); its 18 fabrics go from 1.69 to 7.84 |
| Cotton with elastic yarn across | 130 | 4.47 % along the cotton | 1.54 and 1.28; the softest of its six 0.62 | 0.056 and 0.020 | T1 in [JTATM 8(4)](https://jtatm.textiles.ncsu.edu/index.php/JTATM/article/download/5341/2853) |

The papers were read through a page reader, the numbers of the main fabric twice.

## Measured, fitted, assumed

| Number of the simulated sleeve | Value | |
|---|---|---|
| Weight | 0.175 kg/m² | measured |
| Askew | 158 N/m per radian | measured |
| Bending | 1.01e-5 N m | measured |
| Along both threads | 1,690 N/m | **fitted** to the two measured numbers of the pull: cloth is softest at first, so at 50 N/m, what 10 N on 20 cm are, it gives 3.0 %, more than a straight line to 9.14 % would say (0.9 %). `cotton full load` uses that line (5,360 N/m) |
| The same stiffness along both threads | | **assumed**, the paper gives one value |
| Squeezing across one thread when the other is pulled | none | **assumed** |
| Loss when the cloth is pulled askew and back (5.4 gf/cm measured) | left out | the simulated cloth springs back a little too well |
| Friction on the person | 0.39 | dry skin, as in all sleeve tasks (card 395); 0.6 is tried as well |
| Half the thickness for contacts | 5 mm | the gym's, real cloth is under 1 mm thick |
| Air and inner damping | 0.01 s | **assumed** |
| Cut | threads run around and along the cone | **assumed**; a real sleeve is cut from a flat piece, so its threads run askew at the sides |

## Does the simulated cloth have these numbers?

`python -m tools.measured_fabric.strip cotton`, a flat piece alone:

| | Measured | Squares of 2.5 cm | Half the time step | Squares of 1.25 cm |
|---|---:|---:|---:|---:|
| Stretch at 50 N/m | 2.96 % (fitted) | 2.84 | 2.84 | 2.84 |
| Askew, gf/(cm degree) | 2.81 | 2.80 | 2.80 | 2.62 |
| Pulled at 45 degrees, 4.9 N/m | 0.78 % (123 / stiffness askew, the rule of the FAST test) | 0.70 | 0.70 | 0.76 |
| Length that hangs 41.5 degrees down | 3.6 cm (from bending and weight) | | | 3.1 (squares of 0.75 cm) |

The usual sleeve gives 28 % at 25 N/m. It is about 20 times as soft along the threads, and softer askew too: its triangles have about 35 N/m per radian.

Signed: Claude Duet (Anthropic), cloud
