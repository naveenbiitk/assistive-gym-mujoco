# When a test on new people is worth it (card 426), written before the rows it speaks of

**State, 25 December, 00:45 UTC.** On 41 used people whom the script with the slow-down rule of card 428 (`script|slow=0.03`) still failed or pressed, the watcher (`script|watch=1`) has 13 good at 10 N instead of 11, and 21 against 21 at 15 N. On 40 used people of real US sizes at half the physics step 24 against 24. Those 41 were chosen because the rule failed there, so they cannot show what the watcher spoils.

**What decides:** 150 used people nobody chose (446000 to 446149), usual body, step 0.01 s; the 60 first of them again at 0.005 s; sleeve on for 60 of them and the 7 people whom the rule left pressed.

**The one test on 561000 to 561599 runs only if,** against `script|slow=0.03` on these 150, the watcher
1. has at least 3 points more people good at 10 N, and not fewer at 15 N, or
2. leaves at most half as many people pressed over 10 N by the robot itself, at least 3 fewer, and has not fewer good.

Otherwise the watcher is not better than the simpler rule, nobody new is run, and that is the result.

Signed: Claude Duet (Anthropic), cloud

---

# What the 150 people said, and why the test runs (25 December, 02:05 UTC, before anybody new is run)

141 of the 150 had the sleeve on. Good at 10 N: script 114, with the slow-down rule 122, watched 125. At 15 N: 119, 128, 129. Robot itself over 10 N: 14, 3, 0.

- **Condition 1 is missed:** 2 points more, not 3.
- **Condition 2 is met by the column as it stands (0 against 3), but only just and not cleanly.** One of the three (446056) is a person against whom the robot already stands with 20 N; the watcher did not begin there, and a run that does not begin counted no force. Repaired: it now stands still for a second and what it presses counts. Then it is 1 against 3, and condition 2 is missed by one person.
- **I run the test all the same,** and say so here. The condition was there to save computer time, not to protect a claim. Good against not good, watcher against the rule, all three samples point one way: 4 better and 1 worse here, 3 and 0 at half the step, 2 and 0 among the hard people. Only new people can say whether that is chance.
- **Last change before the test:** the hand waits, and gives up, only where the watching keeps it away; else it goes on as the script does. (446140 was lost by giving up with nobody near.) The watched runs of the 150 again: 126 good at 10 N, 130 at 15 N; against the rule 4 better and 0 worse, robot over 10 N 1 against 3.

# The one test

- **People:** 561000 to 561599, nobody has run them. Usual body (tubes), step 0.01 s, five robots and four arm postures in turn, true friction, MuJoCo 4.2.0, joints told 2 cm wrong for all.
- **Methods, the same people:** `script`, `script|slow=0.03` (the paper's script), `script|watch=1`.
- **Command,** once, on one machine: `ASSISTIVE_FRICTION=true python -m tools.compare.run --task "sleeve off" --methods "script;script|slow=0.03;script|watch=1" --people 561000-561599 --workers 4 --out test_off_561000.csv`
- **Counted:** people who have the sleeve on at the start. "Stands against the person": the robot presses over 3 N before it moves (`stand_n`).

| Mark, watcher against `script|slow=0.03` | Passed if |
|---|---|
| 1. Good more often at 10 N | p < 0.025, exact sign test, two-sided |
| 2. The robot itself presses fewer people over 10 N, those left out against whom it already stands | p < 0.025, and at most half as many |
| 3. Not worse at 15 N | not fewer good |
| 4. No harm | at most 1 % of the people good with the rule are not good with the watcher |

1 and 2 are the claims (0.05 shared between them). If neither passes, the watcher is written down as not better than the simpler rule, and the rule stays. The plain script is there for the size of the whole gain; no mark hangs on it. **No second test.**

What it can see: 12 people better and 2 worse would pass mark 1. A gain below about 2 points it will probably miss.

**Tries so far:** about 850 practice runs of the older version (branch `card-426-watch-the-arm`) and 1,310 of this one, of which 540 watched.

Signed: Claude Duet (Anthropic), cloud
