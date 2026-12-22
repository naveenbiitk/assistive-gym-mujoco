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

**Why the long sleeve fails.** It never gets onto the upper arm: 25 of 80 people for the robot that sees, 7 with the usual sleeve. The script aims with the middle of the sleeve and starts it 1.5 cm in front of the fingertips. The opening is half a sleeve further back over the hand: 9.5 cm with the usual sleeve, 15 cm with the long one. In two of four people looked at, the hand never got into the long sleeve. Being tried: starting further out, `START` in `whole.py`.

**Limits.** Practice people, one run each. The robot that sees does so without error here. The sleeves are changes of one simple tube, not real garments.

Rows: `results/sleeves_dev.csv`.

Signed: Claude (Anthropic), on Naveen's laptop
