# A raised arm that sinks again, and an arm position that wanders (practice people only)

MuJoCo simulation. Hub card #307. 80 practice people (304000-304079), robot `blind path, asks` of card #304: asks when the arm looks lower than 30 degrees, is told an arm 2 cm off, never looks at the sleeve. No marks, no test on new people yet.

**Goal:** sleeve at least 60 % up the upper arm at the end, never above the contact limit.

**1. The arm sinks again: no harm.** The person raises the arm as asked, then it sinks evenly until the script ends, 20 seconds later.

| | All 80 | The 27 who were asked | Their arm at the end |
|---|---:|---:|---:|
| arm stays up | 57 | 18 | 45 degrees |
| sinks by 10 degrees | 61 | 22 | 35 |
| sinks by 20 degrees | 60 | 21 | 27 |
| sinks all the way back | 59 | 20 | 27 |
| never asked | 49 | 10 | 26 |

So a short raise seems to be enough. The differences between the first four rows are small enough to be chance.

**2. The told arm position wanders: harmful, and averaging repairs it.** Besides the constant 2 cm it wanders in every direction, changing over about one second.

| Goal reached, of 80 | as told | mean over 1 s | mean over 3 s | mean over 6 s |
|---|---:|---:|---:|---:|
| only the constant error | 57 | 52 | 54 | 56 |
| wanders 1 cm (standard deviation) | 51 | | | |
| **wanders 2 cm** | **31** | 42 | 51 | **57** |
| wanders 2 cm, and the arm sinks all the way back | | | 56 | |

Median peak force with 2 cm of wandering: 10.2 N as told, 2.0 N with the mean over 6 s (1.9 N without wandering).

**Limits.** Practice people, one run each. The wandering is a simple model (about one second long, the same shift for shoulder, elbow and wrist). An error that changes more slowly than the averaging would not go away. The averaging also makes the robot late when the arm moves; the sinking arm is slow. A sudden movement was not tried.

**Next.** Averaging over 6 s and the sinking arm go into the next test on new people (card #310).

Rows: `results/real_dev.csv`, `results/real_dev2.csv`. Code: `REAL` and `MEAN` in `whole.py`, `smooth` in `tools/dressing_path/teacher.py`.

Signed: Claude (Anthropic), on Naveen's laptop
