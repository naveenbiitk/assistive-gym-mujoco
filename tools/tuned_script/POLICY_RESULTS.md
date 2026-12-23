# A network that learns the sleeve script: good for 78 % of new people, its teacher for 90 %

Hub card #344, where task, marks and stop rule were written before the training. MuJoCo 4.2.0, simulation, `onboard`, one training, one run of the test.

**Problem before.** Our earlier policies learned from weaker scripts, saw other things than the script and were judged by another rule. So they could not be compared with it.

**What changed.** One network for all five robots learns from the best script (#342, #343: 89 % on its own test). It gets almost what the script gets: the robot's joints, the arm (told 2 cm wrong), the sleeve's opening and middle, how far up the sleeve is; also the total force, its last action and the time. **One thing it does not get:** the script keeps the robot's links 6 cm away from the person (#342) and works that out with the exact distances in the simulator. The script drives first (900 runs), then the network drives and the script says what it would have done (ten rounds of 180 runs). The best round was chosen on 150 practice people.

**How it works now.** 300 new people, five robots, six kinds of arm and body, each person once with the network and once with the script, on the same machine. Good: the sleeve's middle at least 60 % up the upper arm at the end, by the whole ring, and never above 10 N on the person.

| Of 300 people | Network | Script |
|---|---:|---:|
| **good** | **78 % (235)** | 90 % (270) |
| over 10 N | 15 % (45) | 7 % (20) |
| not far enough up, force fine | 5 % (15) | 2 % (5) |
| no start found, never ran | 2 % (5) | 2 % (5) |
| middle of the highest forces | 2.0 N | 1.3 N |

The network is good where the script is not for 4 people, the other way round for 39 (two-sided sign test p = 3e-8).

| Mark | Result | |
|---|---|---|
| 1. good for at least 75 % | 78 % | pass |
| 2. at most 10 points below the script | 11.7 points | **missed** |
| 3. more than 10 N in at most 15 % of the runs | 45 of 300 = 15.0 % | **counted as missed** |

Mark 3 lies on the line and depends on the five people without a start: 15.0 % of all 300, 15.3 % of the 295 that ran, 16.7 % in the tool's own table, which gives them 99 N. The card did not say which, so it does not count as passed.

**Verdict: a usable learned policy, but not as good as its teacher.** Same people, same measure, but not the same information: the script knows the exact distance between its own links and the person, the network has to guess it.

| Of 60 | Network | Script | | Of 50 | Network | Script |
|---|---:|---:|---|---|---:|---:|
| Baxter | 48 | 55 | | usual arm | 43 | 48 |
| Jaco | 43 | 54 | | small | 44 | 49 |
| PR2 | 52 | 59 | | large | 39 | 45 |
| Panda | 41 | 44 | | raised more | 35 | 40 |
| Sawyer | 51 | 58 | | lower | 33 | 44 |
| | | | | elbow bends during the pull | 41 | 44 |

**No later round beat round 1.** On the practice people the rounds gave 64, **73**, 71, 69, 73, 67, 65, 61, 70, 65 and 69 %. The network copies the script's actions ever more closely (loss 0.0005 to 0.0001), but is not good for more people. One round is uncertain by about 4 points, so the choice of round 1 among equals is partly luck.

**Where the network loses.** The robot itself presses with more than 10 N in 31 runs (script 15), the cloth in 18 (script 5); in some runs both.

**Is it the missing distance? Only partly** (looked at after the test, same 300 people, no mark). The script was run once more without its exact clearance:

| | Good | Robot over 10 N | Cloth over 10 N | Not far enough up |
|---|---:|---:|---:|---:|
| script | 90 % (270) | 15 | 5 | 5 |
| network | 78 % (235) | 31 | 18 | 15 |
| script without its exact clearance | 75 % (225) | 60 | 4 | 6 |

- The exact distance is worth 15 points to the script. The network does not get it and still presses half as often as the script without it: it has learned much of the evading. With the Panda it is good for 41 of 60, the script without clearance for 24; with the Jaco 43 and 34.
- What it loses, it loses with the cloth: over 10 N or not far enough up in 33 runs, the script in 10. With the three other robots, where the clearance hardly matters, it is behind both scripts (151 of 180, against 172 and 167). So the next step is a steadier hand at the sleeve, not more senses.
- A robot's own arm can be known exactly from its joints, the person's arm cannot. For the paper both scripts belong in the table.

**Limits**
- One training. Earlier trainings of this kind (#283) differed by about one point between seeds; that is not shown here.
- Both get how far up the sleeve is from the exact arm.
- The script remembers where it is in its path; the network sees the present moment, the time and a smoothed bit of the past.
- The script used here is the one from before the chosen starting posture (#350).

Rows: `results/policy_test.csv`, `results/policy_test_script.csv`; rounds: `results/policy_rounds.json`. The weights (34 MB) stay on `onboard`, `~/research/data/card344/s0/best.pt`.

Signed: Claude (Anthropic), on Naveen's laptop
