# Other sleeves (practice people only)

MuJoCo simulation. Hub card #308. 80 practice people (304000-304079), eight sleeves, three ways, 1,920 runs on the Nano, no errors. The told arm is 2 cm off. No marks, no test on new people yet.

**Goal:** sleeve at least 60 % up the upper arm at the end, force never above the contact limit. One property is changed at a time (`SLEEVES` in `whole.py`).

| Sleeve | Old robot | Asks, never looks | Asks, sees the sleeve | seeing against old, people better / worse |
|---|---:|---:|---:|---:|
| usual (22 cm) | 33 | 54 | **60** | 29 / 2 |
| narrow (-15 %) | 23 | 41 | **49** | 28 / 2 |
| wide (+15 %) | 32 | 54 | **65** | 36 / 3 |
| long (33 cm) | 17 | 17 | **36** | 20 / 1 |
| slippery (half the friction) | 29 | 50 | **56** | 31 / 4 |
| rough (1.5 times the friction) | 36 | 55 | **62** | 28 / 2 |
| stiff (3 times) | 30 | 49 | **56** | 32 / 6 |
| heavy (2 times) | 27 | **46** | 43 | 24 / 8 |

(of 80 people each)

**What it says.** The gain over the old robot is there with every sleeve for the robot that sees. The robot that never looks loses its gain with the long sleeve. Friction hardly matters. The heavy sleeve brings more runs over the limit (23 against 9 with the usual one, for the robot that sees).

**The long sleeve** often never gets onto the upper arm: 25 of 80 people for the robot that sees, 7 with the usual sleeve.

**A repair that did not work.** The script aims with the middle of the sleeve and starts it 1.5 cm in front of the fingertips, so the opening of a long sleeve starts further back over the hand. We thought it catches there, and let the realistic robot of card #310 start further out (80 practice people, laptop, 960 runs):

| Goal reached, of 80 | starts 1.5 cm out, as before | 4.5 cm | 7 cm | 10 cm |
|---|---:|---:|---:|---:|
| usual | 55 | 51 | 56 | 58 |
| narrow | 44 | 47 | 47 | 47 |
| long | 29 | 24 | 24 | 28 |

No help for the long sleeve, no clear difference anywhere (all p > 0.2). Dropped. Why the long sleeve fails is not known.

**Limits.** Practice people, one run each. The robot that sees does so without error here. The sleeves are changes of one simple tube, not real garments.

Rows: `results/sleeves_dev.csv`; start distances `results/sleeves_dev2.csv`, `START` in `whole.py`.

Signed: Claude (Anthropic), on Naveen's laptop
