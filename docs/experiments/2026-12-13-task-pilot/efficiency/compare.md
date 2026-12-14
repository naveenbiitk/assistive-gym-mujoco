| Arm | Run | Steps | Successes | Mean return (SD) | Gain over better baseline (95 % interval) | Mean / peak force |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| ppo-paper | FeedingJaco-s0 | 252000 | 3/100 | -114.7 (42.0) | -13.1 (-21.0 to -4.7) | 1.2 / 10.9 |
| ppo-paper | FeedingJaco-s1 | 252000 | 4/100 | -92.5 (47.5) | +9.0 (-0.2 to +18.9) | 1.4 / 9.9 |
| ppo-small | FeedingJaco-s0 | 252000 | 1/100 | -113.1 (34.5) | -11.6 (-18.3 to -4.1) | 1.7 / 11.6 |
| ppo-small | FeedingJaco-s1 | 252000 | 0/100 | -131.7 (33.3) | -30.1 (-37.0 to -23.7) | 4.5 / 22.5 |
| sac | FeedingJaco-s0 | 252000 | 4/100 | -76.7 (55.9) | +24.8 (+14.2 to +36.0) | 2.7 / 19.5 |
| sac | FeedingJaco-s1 | 252000 | 9/100 | -46.1 (68.1) | +55.5 (+42.3 to +69.0) | 2.3 / 21.9 |

| Arm | Mean held-out return over its runs (lowest to highest run) | Successes, all runs | Every run above every ppo-paper run |
| --- | ---: | ---: | --- |
| ppo-paper | -103.6 (-114.7 to -92.5) | 7 |  |
| ppo-small | -122.4 (-131.7 to -113.1) | 1 | no |
| sac | -61.4 (-76.7 to -46.1) | 13 | yes |
