# How much safety distance for how much camera error? 2 cm stays (practice people only)

Hub card #297. `ML up fit` with a margin of 0 to 4 cm, told an arm that is 0, 2 or 4 cm off. Practice people 286000-286007 (six men, two women), five robots, poses 75/30, 90/45, 105/30, on the Nano. Runs with the sleeve at least 60 % up at the end and never above the contact limit, of 120, and the median peak force:

| Arm told, cm off | 0 cm | 1 cm | **2 cm** | 3 cm | 4 cm |
|---:|---:|---:|---:|---:|---:|
| 0 | 74, 7.2 N | 84, 3.7 N | **103**, 2.9 N | 99, 3.1 N | 80, 3.2 N |
| 2 | 68, 12.8 N | 74, 9.6 N | **90**, 4.7 N | 91, 3.4 N | 88, 3.3 N |
| 4 | 54, 24.4 N | 57, 15.3 N | **59**, 12.2 N | 62, 9.9 N | 68, 6.8 N |
| all, of 360 | 196 | 215 | **252** | 252 | 236 |

**Reading.** 2 and 3 cm are equally good; no distance or 1 cm is worse at every error. With a bad camera (4 cm) more distance looks better, but that is 9 runs of 120. The script keeps 2 cm. No test on new people, because nothing would change.

Signed: Claude (Anthropic), on Naveen's laptop
