| Pair | Policy | Successes | Mean return (SD) | Task progress | Mean / peak force | 
| --- | --- | ---: | ---: | ---: | ---: |
| ArmManipulationJaco-s0 | trained | 0/100 | -212.0 (26.8) | -1.25 | 2.4 / 23.0 |
|  | zero | 0/100 | -154.4 (5.7) | -1.26 | 0.0 / 0.0 |
|  | random | 0/100 | -195.9 (16.2) | -1.26 | 0.0 / 6.2 |
| DressingJaco-s0 | trained | 0/100 | -13.4 (30.9) | 0.17 | 6.9 / 24.5 |
|  | zero | 0/100 | -24.3 (8.1) | 0.00 | 0.0 / 0.0 |
|  | random | 1/100 | -75.1 (24.8) | 0.04 | 0.8 / 12.0 |
| FeedingJaco-s0 | trained | 5/100 | -70.4 (61.4) | 0.51 | 2.2 / 13.1 |
|  | zero | 0/100 | -101.6 (7.4) | 0.00 | 0.0 / 0.0 |
|  | random | 0/100 | -136.4 (29.2) | 0.00 | 0.0 / 0.1 |
| FeedingPR2-s0 | trained | 42/100 | 39.4 (79.1) | 3.54 | 1.4 / 13.5 |
|  | zero | 0/100 | -101.5 (7.5) | 0.00 | 0.0 / 0.0 |
|  | random | 0/100 | -133.9 (21.0) | 0.00 | 0.0 / 0.0 |
| FeedingSawyer-s0 | trained | 4/100 | -106.0 (56.9) | 0.32 | 0.9 / 11.6 |
|  | zero | 0/100 | -103.8 (7.6) | 0.00 | 0.0 / 0.0 |
|  | random | 0/100 | -148.9 (35.2) | 0.01 | 0.0 / 0.9 |
| ScratchItchPanda-s0 | trained | 0/100 | -35.8 (19.9) | 0.56 | 2.2 / 17.7 |
|  | zero | 0/100 | -56.5 (11.4) | 0.00 | 0.0 / 0.0 |
|  | random | 0/100 | -80.9 (27.2) | 0.02 | 0.0 / 2.5 |
| ScratchItchSawyer-s0 | trained | 0/100 | -82.4 (29.7) | 0.02 | 0.4 / 4.3 |
|  | zero | 0/100 | -56.3 (12.2) | 0.00 | 0.0 / 0.0 |
|  | random | 0/100 | -107.5 (30.5) | 0.00 | 0.0 / 0.7 |

| Pair | Better baseline | Return gain over it (95 % interval) | Better than untrained | Training return, first to last tenth of updates |
| --- | --- | ---: | --- | ---: |
| ArmManipulationJaco-s0 | zero | -57.7 (-63.1 to -52.5) | no | -201.3 to -227.1 |
| DressingJaco-s0 | zero | +10.9 (+4.5 to +17.0) | yes | -88.7 to -38.8 |
| FeedingJaco-s0 | zero | +31.1 (+19.2 to +43.4) | yes | -144.9 to -76.3 |
| FeedingPR2-s0 | zero | +140.9 (+126.0 to +156.7) | yes | -120.1 to 31.1 |
| FeedingSawyer-s0 | zero | -2.3 (-13.7 to +8.9) | no | -150.6 to -120.3 |
| ScratchItchPanda-s0 | zero | +20.7 (+16.8 to +24.6) | yes | -78.8 to -42.4 |
| ScratchItchSawyer-s0 | zero | -26.1 (-32.5 to -20.0) | no | -119.5 to -100.5 |
