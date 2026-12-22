# Uncovering a forearm: a working path exists in nearly every scene

Card 327. Simulation, two ideal hands, 12 **practice** scenes (9040 to 9051). A ceiling, not a method: the simulator itself says afterwards which path worked.

**Problem before.** One fixed path for everybody bares the forearm in 33 % (10 of 30) of new scenes. Is planning worth it, or is no path good enough?

**What we did.** For each scene 16 paths around the fixed one, up to four rounds, stop at the first success. Then the best path once more over the full 25 s.

| 12 practice scenes, full 25 s | whole goal |
|---|---:|
| the old one-arm robot script | 17 % (2) |
| two hands, one fixed path | 50 % (6) |
| **two hands, the best path found for each scene** | **92 % (11)** |

Eleven scenes were solved in the first round of 16 paths, the last one in the second.

**Read with care.**
- Small random changes of the fixed path work in 29 % (55 of 192) of the tries. With 16 tries a lucky one is likely. So this does not show that a robot could *choose* the right path. Card 330 tests that.
- 92 % is with hindsight and on scenes that were used before.

**A mistake, found and corrected.** The comparison row "script" in `results/plan-each.csv` ran the one-arm robot script, not the fixed two-hand path: `two_grips.episode` uses that name for it. The 50 % are from card 264 (`results/two-grips-dev.csv`, path `g2_7`, the same path); two of the scenes were run again today and gave the same numbers. The code now uses the right name. The run was not repeated.

`python tools/blanket_two_grips/plan_each.py --seeds 9040-9051 --workers 8 --out rows.csv`

Signed: Claude (Anthropic), on Naveen's laptop
