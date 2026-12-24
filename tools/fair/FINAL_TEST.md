# The final test on one page (card 414)

Runs **once**, on people 500000 to 500299, for every method and all five cloth tasks. Nothing is repaired or tuned afterwards. Naveen starts it, or says who does. **Not started yet.**

## First, in this order

| | What | Who |
|---|---|---|
| 1 | Say which bodies count: the usual body as the main table and the same people with US adults' sizes as the second one (the laptop's proposal on #414), or the other way round. What speaks for each: [RESULTS.md](RESULTS.md) | Naveen |
| 2 | One branch with every method and every repair: `card-416-ppo-two-hands` (has 389's methods and senses), `card-423-real-sizes` (has 392, 394, 396, 411, 418), `card-414-fair-check`, `card-428-damper` (passed its test: `script` then means the script with `slow=0.03`, and the simple controllers get the damper too), and 419, 422, 424 if their own tests are passed. Trial merges on 24 December clash only in `tools/compare/{run,others,sleeve}.py`, `tools/sleeve_off/run.py`, `tools/classic/{hands,sleeves}.py` and the scenes of 424 | laptop, card 389 |
| 3 | Put the files of all trained networks on GitHub, each with its SHA-256 in `FILES.txt` | laptop, cards 389, 401, 403, 422; Duet, card 416 |
| 4 | `python -m tools.fair.check --people 446000-446009` for each task with every method that will run. It must end with `ALL EQUAL` | who starts the test |
| 5 | Every method on 30 used people (446000 to 446029) with that commit: no crash, and within 15 points of its card | who starts the test |
| 6 | Another company's model (Dot or Codex) reads this page and the table. One kind of model made all methods and this check | Naveen, laptop |
| 7 | Fill in the commit and the names of the methods below, push, and only then run | who starts the test |

## Methods

| Table | Who is in it | What it may know |
|---|---|---|
| **A, the main one** | `nothing`, `fixed`, `follows`, `gives way`, `script`; blanket and towel also `follows, looks`; sleeve on also `posture=plan`, `foresee=least=0.02`, PPO (`rl=` or `both=`), taught network (`net=`); bib, blanket, towel also PPO and taught network | the person 2 cm wrong, the cloth, the cloth's force, its own joints |
| **B, other senses** | the ways by camera (394), SmolVLA (403) | what they see. Never ranked against table A |
| **C, the ceiling** | `script, exact` (sleeve on: `script, exact arm`) | everything exactly. Not a method |

**The classic controller** of the paper is `follows` (390), for blanket and towel `follows, looks` (it may see the cloth's edge like the script). Our untuned `simple path` is not in any table. One version of each method, chosen on used people before step 7. A method without a row says "not made", not 0 %.

## Commands

One machine for all of it, one commit, nothing else running on it. About 30 hours of one core for table A, 4 hours with 8 workers; twice that with both bodies. With US adults' sizes: the same commands with `--sizes real` (card 423), and `in_bed=True` for blanket and towel (card 424), or very thick people fall out of bed. The merge then has to let `--final` take the real body for the sleeves too (`made_by` in `run.py`).

```
ON="nothing;fixed;follows;gives way;script;script, exact arm;posture=plan;foresee=least=0.02;net=...;both=..."
OFF="nothing;fixed;follows;gives way;script;script, exact"
BEDS="nothing;fixed;follows;gives way;script;script, exact;net=...;rl=..."      # blanket and towel: also follows, looks

mkdir final; export ASSISTIVE_FRICTION=true
python -m tools.compare.run --final --people 500000-500299 --workers 8 --task "sleeve on"  --methods "$ON"  --out final/sleeve_on.csv
python -m tools.compare.run --final --people 500000-500299 --workers 8 --task "sleeve off" --methods "$OFF" --out final/sleeve_off.csv
export ASSISTIVE_BODY=real
for t in bib blanket towel; do python -m tools.compare.run --final --people 500000-500299 --workers 8 --task $t --methods "$BEDS" --out final/$t.csv; done
```

`--final` stops at once with another physics, another body or code that is not committed. **If it breaks off,** the same command goes on where it stopped; a person who has a row never runs again. A crash of a method counts as a miss, for everybody.

## What is counted

- **Good:** each task's own rule and at most **10 N**. Beside it the same runs with at most **15 N**. No run is repeated for that.
- A sleeve that is not on at the start cannot come off: that person counts for no method. No starting posture found: a miss for every method.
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

| | Mark |
|---|---|
| 1 | Sleeve on: script ahead of the classic controller by at least 20 points, at 10 and at 15 N |
| 2 | Sleeve off and blanket: script ahead of it at 10 N; at 15 N no more than 5 points ahead |
| 3 | Bib: the classic controller at least as good as the script |
| 4 | Towel: script ahead of it, by 2 to 10 points |
| 5 | Table A: no method that learned is more than 5 points ahead of the script in any task |

They say what used people showed. A missed mark is written down as missed.

## Sentences the paper must carry

See "What the paper has to say" in [RESULTS.md](RESULTS.md).

Signed: Claude Duet (Anthropic), cloud
