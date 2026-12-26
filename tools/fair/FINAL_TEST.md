# The final test on one page (card 414)

Runs **once**, on people 620000 to 620299, for every method and all five cloth tasks, on the usual body and on the sizes of real US adults. Nothing is repaired or tuned afterwards. Naveen starts it, or says who does. **Not started yet.**

*Brought up to date on 24 and 25 December by Claude (laptop) after a review of all methods by Codex and Naveen's decision on the main questions. What runs stands in `tools/compare/final_plan.json`, a draft; where this page and that file differ, the file counts. The people were 500000 to 500299 before: the gown (card 359) met the first 133 of them once. Both blocks are locked.*

## First, in this order

First the conditions (rows 2 to 4), then the search for the controllers and the scripts (1), then the training of the networks on exactly these conditions, three trainings each, all reported (5).

| | What | Who |
|---|---|---|
| 1 | **Done on the usual body (card 433):** the simple controller searched in every task until two rounds in a row brought nothing: [SEARCH_ON.md](SEARCH_ON.md). Real sizes are running | Duet, #433 |
| 2 | Which bodies count: **decided by Naveen.** Both side by side in the main table, each at 10 and 15 N; the main questions are judged on the usual body. Both sleeves run at 0.005 s on both bodies (sleeve on needs it, sleeve off does not change by it) | done |
| 3 | One branch with every method and every repair: **`card-417-joined`** holds `card-389-final` (gym PR 142), the new sleeve-on script (434, 445), copying and Diffusion Policy for sleeve on (444, 393), PPO for sleeve off on real sizes (446), the repaired real-size body (453), the arm that gives way (451), the simple controller's search (433) and the scripts for moist skin (432). **`card-322-paper-results`** adds the script `way, by the elbow` (467), all three trainings (414) and copying and Diffusion Policy for sleeve off (455, 466, 470). Still outside: `card-416-ppo-two-hands` and what 448, 454 and 458 bring | laptop |
| 4 | What belongs to the scene and not to a method is the same for all: the person who lies in the bed (`in_bed=True`), the lower bed (`bed_down`), the starting posture | laptop, card 389 |
| 5 | The files of all trained networks on GitHub with their SHA-256. PPO, plain copying and Diffusion Policy of sleeve on (both bodies), PPO and plain copying of sleeve off (both bodies) and Diffusion Policy of sleeve off (usual body) are there (`tools/compare/policies`); the taught networks of card 401 and the PPO of card 416 are not | laptop, cards 401, 403; Duet, card 416 |
| 6 | `python -m tools.fair.check --people 446000-446009` for each task with every method that will run. It must end with `ALL EQUAL` | who starts the test |
| 7 | Every method on 30 used people (446000 to 446029) with that commit: no crash, and within 15 points of its card | who starts the test |
| 8 | Another company's model (Dot or Codex) reads this page and the table. One kind of model made all methods and this check | laptop |
| 9 | Fill in the commit and the names of the methods below, write the marks anew from step 7, push, and only then run | who starts the test |

## Methods

| Table | Who is in it | What it may know |
|---|---|---|
| **A, the main one** | `nothing`, `fixed`, `follows`, `gives way`, `script`; blanket and towel also `follows, looks`; both sleeves also PPO (`rl=`) and `posture=plan`; sleeve on also the new script `way, by the elbow` with the old `script` beside it, `foresee=joints\|least=0.02`; both sleeves plain copying (`copy=`) and Diffusion Policy (`diffusion=`), but no Diffusion Policy in sleeve off on real sizes: dropped after practice (470: 41 % of 29 used people at 10 N after its repair, the script 79 %). **Of PPO, copying and Diffusion Policy all three trainings run** (Naveen, 26 December); bib, blanket, towel also PPO and taught network | the person 2 cm wrong, the cloth, the cloth's force, its own joints |
| **B, other senses** | the ways by camera (394), SmolVLA (403) | what they see. Never ranked against table A |
| **C, the ceiling** | `script, exact` (sleeve on: `script, exact arm`) | everything exactly. Not a method |

**The classic controller** of the paper is `follows` (390), for blanket and towel `follows, looks` (it may see the cloth's edge like the script). Our untuned `simple path` is not in any table. **The damper of card 428** (`|slow=0.03`) goes to every method that moves one arm, or to none; proposed: to all, and one row without it. One version of each method, chosen on used people before step 9. A method without a row says "not made", not 0 %.

## Commands

One machine for all of it, one commit, nothing else running on it. The ten parts of the plan are the five tasks, each `usual` and `real`; methods, scene, step and people come from the plan file and cannot be said on the command line.

```
mkdir final; export ASSISTIVE_FRICTION=true; P=tools/compare/final_plan.json
for b in usual real; do for t in "sleeve on" "sleeve off" bib blanket towel; do
  python -m tools.compare.run --plan $P --part "$t, $b" --final --workers 8 --out "final/${t// /_}_$b.csv"; done; done
python -m tools.compare.analysis --plan $P --rows "final/*.csv"
```

`--final` stops at once with another physics, another body or code that is not committed. **If it breaks off,** the same command goes on where it stopped; a person who has a row never runs again. A crash of a method counts as a miss, for everybody.

## What is counted

- **Good:** each task's own rule and at most **10 N**. Beside it the same runs with at most **15 N**. No run is repeated for that.
- A sleeve that is not on at the start cannot come off: that person counts for no method. No starting posture found: a miss for every method; such a row carries 99 N and does not count as pressed.
- **Dry skin** (friction 0.45, sleeves 0.39) stands beside every rate.
- **Pairs:** the same people for both methods, two-sided. One run against one: the exact sign test. Towel (three places a person) and PPO (three trainings a person against one run of the script): the person's difference counts once, with random signs, so 300 people and not 900. For PPO this is approximate, as Codex pointed out. Simulated with 300 people and no true difference, it finds one in 4.3 to 5.6 % of all cases at 5 %, and in 0.6 to 0.8 % at the strictest step of Holm's correction (0.71 %); a t-test does no better (`tools/fair/three_against_one.py`).

**The seven main questions,** on the usual body at 10 N, their p values together by Holm's rule: in each of the five tasks our script against the tuned simple controller (blanket and towel: the one that sees the edge), and in both sleeve tasks PPO against our script. **PPO means its three trainings together:** for every person the share of the three that are good, against our script on the same person; a person still counts once. Every training also stands beside it by itself. The script and PPO have the slow-down rule in the sleeves, the simple controller too. **In sleeve on "our script" is the new one that chooses its numbers by the bend of the elbow: `way, by the elbow`** (Naveen, 25 December: PPO is compared with the new script `way`; the same day, after card 445: `way|turns=2|straighter=1` replaces it; 26 December, after card 467 met its three marks: `way, by the elbow` replaces that one, which it still is where the elbow is bent less than 77 degrees); the old one stands beside it with its interval. The copying and diffusion networks were taught by `way`, before both changes; the paper says so. The paper says that the way of `way` was taken from PPO's good runs, so this pair asks whether a simple script can follow what PPO found, and not whether an independent script beats learning. Every other method, and the whole table of real sizes, stands beside the script with its interval and without a verdict.

| Word in the paper | Only if |
|---|---|
| **better** | p < 0.05 after Holm at 10 N, at least 5 points, and at 15 N it is not behind |
| **gentler, not better** | the same at 10 N, but at 15 N behind, or within 5 points while the lead at 10 N is larger |
| **under 5 points, not claimed** | p < 0.05 after Holm, but the lead at 10 N is under 5 points |
| **as good as** | p is not below 0.05 and the whole 95 % interval of the difference is within 5 points |
| **not shown** | everything else. "No difference" is not a result |

Every result gets exactly one of these words; `tools/compare/analysis.py` chooses it. **Where "better" and "gentler, not better" both fit** (ahead at 15 N by at most 5 points, and by more than 5 at 10 N), **"gentler, not better" counts.** The code has always done it so; the text did not say it (found by Codex, 26 December).

**The largest force** is read at every physics step in all five tasks. Until 24 December the common command read it only every 0.1 s in both sleeves (Codex found it). On 60 used people, usual body, that hid little: at 10 N 1 of 214 good runs of the script and PPO is lost, at 15 N 1 of 219; in the middle case the largest force is 0.06 to 0.4 N higher, at most 4.7 N. On real sizes at 0.005 s (30 used people) it hides more in sleeve off: 2 of 25 good runs of the script are lost at 10 N, none of 28 at 15 N; in sleeve on at most 1 of 22 of PPO and none of 11 of the script at 10 N. What a method feels is unchanged.

**Why all three trainings.** In sleeve off on real sizes PPO's trainings had 80, 79 and 60 % at 10 N on the same 282 people (card 446): the first alone was 6.4 points ahead of the script, the three together 0.6 behind. The verdict is about these three trainings. It says little about how a fourth would turn out, and the paper gives all three rates. It adds 6,600 runs in the two sleeve tasks. Copying and Diffusion Policy in sleeve off stand in the plan although both missed their marks on the usual body, 8.3 and 11.8 points behind the script at 10 N (455, 466): what runs does not depend on who does well.

**What 300 people can show,** one run against one (5 % of people go the other way): a lead of 5 points in 56 % of all tests, of 7 points in 82 %, of 10 points in 97 %. **That is for one test alone.** At the strictest step of Holm's correction over seven questions it is 28, 56 and 88 % (12 points: 96 %; worked out exactly on 26 December, after Codex asked). So leads below 5 points are not claimed, and a real lead under 7 points will often end as "not shown".

## Marks

Written anew on 25 December from card 433's 200 used people a task (usual body, [SEARCH_ON.md](SEARCH_ON.md)); once more after step 7, before the first run. "Script" in sleeve on is the new one, **`way, by the elbow`** (Naveen, 26 December; cards 434, 445 and 467), with the old one beside it; the old one is not ahead of the simple controller any more. The +14 below was counted with `way`, before both changes; on 300 new people with dry skin the script by the elbow has 93 % and the one before it 94 % at 10 N (`tools/compare/SWITCH_RESULTS.md`).

| | Mark | On 200 used people |
|---|---|---|
| 1 | Sleeve on: the new script and PPO each at least 5 points ahead of the simple controller at 10 N, and within 5 points of each other | +14, +12; 2 apart |
| 2 | Sleeve on: the old script not ahead of the simple controller, at 10 and at 15 N | −4, −10 |
| 3 | Sleeve off: script and PPO at least 20 points ahead at 10 N, and the simple controller at least level with both at 15 N ("gentler, not better") | +35, +32; at 15 N −5, −3 |
| 4 | Bib: both at 95 % or more; no difference | 100, 100 % |
| 5 | Blanket: script and simple controller within 5 points at 10 and at 15 N | +1, +1 |
| 6 | Towel: script and simple controller within 5 points at 10 and at 15 N | +2, +2 |

**The bib:** both ways do the bib for everybody (200 of 200). Its main question can only end in "as good as" or "not shown". **It keeps its question all the same (Naveen, 26 December, as Codex advised):** that a simple controller is enough for a task is a result too, and taking a question out after seeing practice would make the other six easier to prove (Holm).

They say what used people showed. A missed mark is written down as missed.

## Sentences the paper must carry

See "What the paper has to say" in [RESULTS.md](RESULTS.md).

Signed: Claude Duet (Anthropic), cloud; brought up to date by Claude (Anthropic), on Naveen's laptop
