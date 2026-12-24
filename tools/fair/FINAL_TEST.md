# The final test on one page (card 414)

Runs **once**, on people 500000 to 500299, for every method and all five cloth tasks. Nothing is repaired or tuned afterwards. Naveen starts it, or says who does. **Not started yet.**

## First, in this order

| | What | Who |
|---|---|---|
| 1 | **Search on for the simple controller in every task until two rounds in a row bring nothing** (`tools.fair.tune --rounds`), on the final scenes. This changed the result most: [RESULTS.md](RESULTS.md) | #433, in the inbox |
| 2 | Say which bodies count: the usual body as the main table and the same people with US adults' sizes as the second one (the laptop's proposal on #414), or the other way round | Naveen |
| 3 | One branch with every method and every repair. `card-414-fair-check` holds 389, 390, 391, 401, 403, 413, 422, 428. Still outside: `card-423-real-sizes` (392, 394, 396, 411, 418), `card-416-ppo-two-hands`, `card-415-moist-skin` with `card-424-base-and-neck` | laptop, card 389 |
| 4 | What belongs to the scene and not to a method is the same for all: the person who lies in the bed (`in_bed=True`), the lower bed (`bed_down`), the starting posture | laptop, card 389 |
| 5 | The files of all trained networks on GitHub with their SHA-256. PPO of sleeve on is there (`tools/compare/policies`); the taught networks and the PPO of card 416 are not | laptop, cards 401, 403; Duet, card 416 |
| 6 | `python -m tools.fair.check --people 446000-446009` for each task with every method that will run. It must end with `ALL EQUAL` | who starts the test |
| 7 | Every method on 30 used people (446000 to 446029) with that commit: no crash, and within 15 points of its card | who starts the test |
| 8 | Another company's model (Dot or Codex) reads this page and the table. One kind of model made all methods and this check | laptop |
| 9 | Fill in the commit and the names of the methods below, write the marks anew from step 7, push, and only then run | who starts the test |

## Methods

| Table | Who is in it | What it may know |
|---|---|---|
| **A, the main one** | `nothing`, `fixed`, `follows`, `gives way`, `script`; blanket and towel also `follows, looks`; sleeve on also PPO (`rl=`), `posture=plan`, `foresee=least=0.02`, taught network (`net=`); bib, blanket, towel also PPO and taught network | the person 2 cm wrong, the cloth, the cloth's force, its own joints |
| **B, other senses** | the ways by camera (394), SmolVLA (403) | what they see. Never ranked against table A |
| **C, the ceiling** | `script, exact` (sleeve on: `script, exact arm`) | everything exactly. Not a method |

**The classic controller** of the paper is `follows` (390), for blanket and towel `follows, looks` (it may see the cloth's edge like the script). Our untuned `simple path` is not in any table. **The damper of card 428** (`|slow=0.03`) goes to every method that moves one arm, or to none; proposed: to all, and one row without it. One version of each method, chosen on used people before step 9. A method without a row says "not made", not 0 %.

## Commands

One machine for all of it, one commit, nothing else running on it. About 30 hours of one core for table A, 4 hours with 8 workers; twice that with both bodies. With US adults' sizes: the same commands with `--sizes real` (card 423), and `in_bed=True` for blanket and towel (card 424), or very thick people fall out of bed. The merge then has to let `--final` take the real body for the sleeves too (`made_by` in `run.py`).

```
ON="nothing;fixed;follows|slow=0.03;gives way|slow=0.03;script|slow=0.03;script;script, exact arm;rl=tools/compare/policies/sleeve_on_ppo0.npz|slow=0.03;posture=plan;foresee=least=0.02;net=..."
OFF="nothing;fixed;follows|slow=0.03;gives way|slow=0.03;script|slow=0.03;script;script, exact"
BEDS="nothing;fixed;follows;gives way;script;script, exact;net=...;rl=..."      # blanket and towel: also follows, looks. The scripts of card 415

mkdir final; export ASSISTIVE_FRICTION=true
python -m tools.compare.run --final --people 500000-500299 --workers 8 --task "sleeve on"  --methods "$ON"  --out final/sleeve_on.csv
python -m tools.compare.run --final --people 500000-500299 --workers 8 --task "sleeve off" --methods "$OFF" --out final/sleeve_off.csv
export ASSISTIVE_BODY=real
for t in bib blanket towel; do python -m tools.compare.run --final --people 500000-500299 --workers 8 --task $t --methods "$BEDS" --out final/$t.csv; done
```

`--final` stops at once with another physics, another body or code that is not committed. **If it breaks off,** the same command goes on where it stopped; a person who has a row never runs again. A crash of a method counts as a miss, for everybody.

## What is counted

- **Good:** each task's own rule and at most **10 N**. Beside it the same runs with at most **15 N**. No run is repeated for that.
- A sleeve that is not on at the start cannot come off: that person counts for no method. No starting posture found: a miss for every method; such a row carries 99 N and does not count as pressed.
- **Dry skin** (friction 0.45, sleeves 0.39) stands beside every rate.
- **Pairs:** the same people for both methods, exact sign test, two-sided. Towel: the three places of one person count together (random signs), so 300 people and not 900.

**The ten questions, fixed now:** in each of the five tasks (a) script against the classic controller, (b) the best other method of table A on used people against the script. The ten p values together by Holm's rule, at 10 N. All other pairs are shown with their interval and without a verdict.

| Word in the paper | Only if |
|---|---|
| **better** | p < 0.05 after Holm at 10 N, and at 15 N it is not behind |
| **gentler, not better** | p < 0.05 after Holm at 10 N, but at 15 N within 5 points or behind |
| **as good as** | the whole 95 % interval of the difference is within 5 points |
| **not shown** | everything else. "No difference" is not a result |

**What 300 people can show** (5 % of people go the other way): a lead of 5 points in half of all tests, of 7 points in 8 of 10, of 10 points nearly always. So leads below 5 points are not claimed.

## Marks

From the used people of 24 December; written anew after step 7, before the first run.

| | Mark |
|---|---|
| 1 | Sleeve on: PPO at least as good as the script, and the script at most 10 points ahead of the classic controller |
| 2 | Sleeve off: script ahead of the classic controller at 10 N, not ahead at 15 N |
| 3 | Bib: the classic controller at least as good as the script |
| 4 | Blanket and towel: script ahead of it by at most 10 points at 10 N, by at most 5 at 15 N |
| 5 | No method is more than 10 points ahead of the script in any task |

They say what used people showed. A missed mark is written down as missed.

## Sentences the paper must carry

See "What the paper has to say" in [RESULTS.md](RESULTS.md).

Signed: Claude Duet (Anthropic), cloud
