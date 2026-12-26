# Sleeve off, usual body: plain copying of our script (hub card 455)

**In short.** Three networks that copy our script take the sleeve off for 78, 81 and 71 % of 285 new people at no more than 10 N, the script for 90 %, PPO for 91 %. **Both marks are missed:** together the three are 13 points behind the script, and it had to be shown that they are at most 10 behind. **Most of the loss has one cause in our own code, found afterwards:** the hand stopped while the sleeve's last ring was still over the finger tips. A repaired hand gets a test of its own on new people.

**That second test (300 other new people, together with Diffusion Policy) is done, and its marks are missed too.** With the repaired hand plain copying has 85, 87 and 82 %, Diffusion Policy 81, 85 and 78 %, the script 93 %, PPO 89 % of 288 people at 10 N. Copying is 8 points behind the script. At 15 N it is 4 behind (93, 94 and 90 against 96 %). Most of what is left is pressing, less often a sleeve that stays on.

Simulation, MuJoCo 4.2.0, physics step 0.005 s, true friction, dry skin, Nano. Usual body (tubes), five robots, four postures of the arm, the arm told 2 cm wrong, everything with the slow-down rule (3 cm).

- **Problem before.** The first network never closed its fingers (0 of 53 people): the script orders that in one moment of about 80.
- **What changed.** Closing and opening the fingers are learned by the place of the hand (`copying fit --fingers`), from about 2,550 runs of the script on 1,500 people for each of three trainings, of which only the good ones count (about 2,050; hub card 455). Nothing was tuned after that.

## The test, once: 300 new people (603000 to 603299)

For 15 the sleeve was not on at the start; they are left out for all methods.

| of 285 | good at 10 N | at 15 N | sleeve still on | off, 10 to 15 N | off, over 15 N | largest force |
|---|---:|---:|---:|---:|---:|---:|
| script + rule (the teacher) | 89.8 % (256) | 93.3 % (266) | 14 | 10 | 5 | 40 N |
| PPO + rule, first training | 90.5 % (258) | 96.5 % (275) | 5 | 17 | 5 | 32 N |
| **copying, training 1** | **77.9 % (222)** | 83.5 % (238) | 39 | 16 | 8 | 41 N |
| **copying, training 2** | **81.1 % (231)** | 86.3 % (246) | 36 | 15 | 3 | 46 N |
| **copying, training 3** | **71.2 % (203)** | 75.1 % (214) | 48 | 11 | 23 | 65 N |

**The marks,** fixed on card 455 before anybody was opened, at 10 N, points, 95 % interval over people:

| | copying against the script | needed | |
|---|---:|---|---|
| 1 (judged): three trainings together | -13.1 (-17.6 to -8.6) | whole interval above -10 | **missed** |
| 2: the first training alone | -11.9 (-17.4 to -6.5) | the same | **missed** |

Beside them, without a verdict:

| | at 10 N | at 15 N |
|---|---:|---:|
| training 1 against the script | -11.9 (-17.4 to -6.5) | -9.8 (-14.7 to -5.0) |
| training 2 against the script | -8.8 (-13.9 to -3.7) | -7.0 (-11.4 to -2.6) |
| training 3 against the script | -18.6 (-24.7 to -12.5) | -18.2 (-24.0 to -12.5) |
| three together against the script | see above | -11.7 (-15.6 to -7.8) |
| three together against PPO | -13.8 (-18.6 to -9.0) | -14.9 (-18.6 to -11.1) |

Of the 199 failures of the three networks 123 left the sleeve on; 12 of those also pressed over 10 N.

## The second test, once: 300 other new people (605000 to 605299), with Diffusion Policy (card 466)

- **Changed since the first test:** the hand goes on for a second when the arm seems to be out (`|further=1`, the cause is explained below), for copying and for Diffusion Policy. Diffusion Policy also plans anew after every change of the grip (`|grips=1`). The networks are the same. Both changes passed a rule in practice that was posted before.
- **Laptop,** where the networks learned; the first test ran on the Nano. All eight methods on the same people in one run, no errors. For 12 people the sleeve was not on at the start.

| of 288 | good at 10 N | at 15 N | at most 10 N, sleeve still on | 10 to 15 N | over 15 N |
|---|---:|---:|---:|---:|---:|
| script + rule (the teacher) | 93.1 % (268) | 96.2 % (277) | 7 | 9 | 4 |
| PPO + rule, first training | 88.9 % (256) | 96.5 % (278) | 3 | 22 | 7 |
| **copying, training 1** | **85.1 % (245)** | 93.1 % (268) | 9 | 24 | 10 |
| **copying, training 2** | **86.8 % (250)** | 93.8 % (270) | 11 | 22 | 5 |
| **copying, training 3** | **82.3 % (237)** | 90.3 % (260) | 16 | 24 | 11 |
| **Diffusion Policy, training 1** | **80.6 % (232)** | 92.0 % (265) | 9 | 34 | 13 |
| **Diffusion Policy, training 2** | **84.7 % (244)** | 91.7 % (264) | 11 | 20 | 13 |
| **Diffusion Policy, training 3** | **78.5 % (226)** | 93.1 % (268) | 5 | 42 | 15 |

**The marks,** fixed on cards 455 and 466 before anybody was opened, at 10 N, in points. For copying the interval is 97.5 %, because it is the second try:

| | difference | needed | |
|---|---:|---|---|
| 455, 1 (judged): copying, three together, against the script | -8.3 (-12.5 to -4.2) | whole interval above -10 | **missed** |
| 455, 2: copying, training 1 alone | -8.0 (-12.9 to -3.1) | the same | **missed** |
| 466, 1 (judged): Diffusion Policy, three together, against the script | -11.8 (-15.6 to -8.0) | whole 95 % interval above -10 | **missed** |
| 466, 2: Diffusion Policy against plain copying, three each | -3.5 (-6.9 to -0.1) | ahead, if 0 is left out | plain copying is ahead, only just |

Beside them, without a verdict, 95 % intervals:

| | at 10 N | at 15 N |
|---|---:|---:|
| copying, three together, against the script | see above | -3.8 (-6.4 to -1.3) |
| Diffusion Policy, three together, against the script | see above | -3.9 (-6.6 to -1.3) |
| copying, three together, against PPO | -4.2 (-8.6 to +0.3) | -4.2 (-6.9 to -1.5) |
| Diffusion Policy, three together, against PPO | -7.6 (-12.1 to -3.2) | -4.3 (-6.9 to -1.7) |
| PPO against the script | -4.2 (-8.5 to +0.1) | +0.3 (-2.3 to +3.0) |

- **Hardly any run ends too early now:** of the 61 runs of the six networks that kept to 10 N and left the sleeve on, 2 had only one ring left; the others had six or more of nine.
- **Most of what is left is the force.** 20 to 42 people for each network are met with 10 to 15 N, 9 with the script. A sleeve still stays on for 5 to 16 people. Why the networks press more is not shown here.
- **On bent arms they are mostly weakest** (looked at afterwards): bent and low 74, 79 and 75 % for copying, 90 % for the script; as it was 94, 94 and 86 against 93 %.
- **Every method has single very hard presses,** the script too (83 N; the networks 80 to 103 N).
- Not to be joined with the first test: other people, another computer, another hand.

## Why the sleeve stayed on (looked at afterwards, first test)

The robot is told the arm 2 cm wrong, so the arm seems to be out a little before it is out.

- **The script** goes on pulling for one more second then.
- **Our hand for the networks** stood still for that second and ended the run.
- In **73 of the 123 runs** with the sleeve still on, the run ended that way with one to three rings of nine left and at most 10 N. The script has no such run. The practice rows show the same: 6, 6 and 6 of 95 people.

So this is a fault of how the network's orders were carried out, not of what it learned. **It does not change the marks above.** With `|further=1` the hand goes on for a second with its last order. First try on 33 used people, laptop, training 1: 26 to 30 good at 10 N, 29 to 33 at 15 N, nobody worse, the same largest forces. PPO has the old end too; there it cost one person.

## By the posture of the arm (looked at afterwards), good at 10 N

| | people | script | PPO | copying, trainings 1, 2, 3 |
|---|---:|---:|---:|---:|
| as it was | 69 | 91 % | 96 % | 83, 80, 78 % |
| low | 73 | 82 % | 89 % | 90, 85, 85 % |
| bent | 73 | 96 % | 96 % | **68, 84, 63 %** |
| bent and low | 70 | 90 % | 81 % | **70, 76, 59 %** |

All three stand below the script on both bent postures and on the arm as it was, and above it on low arms.

## What this does not say

- Not that copying cannot work here, see the fault above. It is one recipe with one small network.
- **In practice the networks were closer to the script:** on 95 used people they had 81, 82 and 73 % at 10 N and the script 82 %, on the laptop. Learned policies give other numbers on another machine; how much of the difference is the people and how much the machine is not known. Within this test all methods ran on the Nano.
- The networks learned from runs of the laptop.
- PPO had about 1 million moments with a reward, the networks recorded runs of the script: recipes are compared, not equal amounts of data.
- The intervals (t, 284 degrees of freedom) are about other people, not about other trainings; the three trainings differ by up to 10 points.
- In sleeve on, copying was as good as its script (`COPYING_RESULTS.md`): there no fingers have to close.

Practice rows: `results/copying_off/used_usual.csv`. Rows of the first test: `results/copying_off/test_603000-603299_nano.csv`, of the second: `results/copying_off/test_605000-605299_laptop.csv` (code 3397aa6); practice of Diffusion Policy with both repairs: `results/diffusion_off/used_usual_further.csv`. Networks: SHA-256 in `policies/SHA256SUMS_sleeve_off_copying`.

Again: `ASSISTIVE_FRICTION=true python -m tools.compare.run --step 0.005 --task "sleeve off" --people 603000-603299 --methods "script|slow=0.03;copy=tools/compare/policies/sleeve_off_copied0.npz|slow=0.03" --out rows.csv`, and so on for 1 and 2.

Recounted by Codex (gpt-6.3-astra) from the rows: holds, with the changes it asked for. It also found the first sign of the fault above. It recounted the second test too: holds, two interval ends and four sentences were corrected.

Signed: Claude (Anthropic), on Naveen's laptop
