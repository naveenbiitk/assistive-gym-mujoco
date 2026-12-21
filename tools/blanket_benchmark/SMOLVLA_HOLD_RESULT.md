# A minimum hold on the SmolVLA grasp flag: it halves the switching and does not fix the policy

Hub card #236. Plan `SMOLVLA_HOLD_PLAN.md` (frozen, with one amendment at the owner's request before any fresh result), settings
locked in `SMOLVLA_HOLD_LOCK.md`, code `grasp_filter.py` and `smolvla_eval.py --min-hold`. Simulation only. Every row of every run:
`results/smolvla-hold.json`; source files on the laptop in `~/research/data/blanket-smolvla/hold/`.

**Question.** `SMOLVLA_FLICKER.md` found that the fine-tuned policy lets go of the blanket after a second or less in most of its
holds, although the cloth cannot slip. Does refusing a release during the first second of a hold, at execution, with the policy
unchanged, lift its score?

**Answer: no clear effect.** On 20 fresh scenes (seeds 5000–5019), the 1 s hold reaches target exposure ≥ 80 % on **9 scenes,
against 8 without it**. The decision rule, fixed beforehand, needed 3 scenes more to call it a help. It stays far from the frozen
PR 26 gate, which needs 13.

| Fresh scenes, 20 each | Target ≥ 80 % | Head or force > 1 N | Mean unintended exposure | Grasp switches per episode | Gate |
| --- | ---: | ---: | ---: | ---: | --- |
| teacher `fixed_two_pull` | 17 | 5 | 0.272 | 2.0 | (reference) |
| `single_script` | 17 | 1 | 0.263 | 1.0 | |
| SmolVLA, no filter, run a | 8 | 8 | 0.189 | 16.1 | FAIL |
| SmolVLA, no filter, run b | 8 | 8 | 0.189 | 16.1 | FAIL |
| SmolVLA, hold 1 s | 9 | 6 | 0.187 | 8.2 | FAIL, no clear effect |

Gate on these scenes: at least 13 scenes at target ≥ 80 %, unintended at most 0.322, at most 7 head-or-force scenes. The hold run
meets the last two and misses the first.

**What changed scene by scene.** The hold turned two failures into passes (5004: 0 → 100 % of the target; 5016: 0 → 83 %) and one
pass into a failure (5012: 100 % → 0). Seventeen scenes kept their side of the 80 % line. The filter overrode 34 release requests
an episode on average. Head-or-force scenes went from 8 to 6: three cleared (5000, 5007, 5010; peak force 5.3, 1.6 and
3.0 N without the hold) and one new (5014, 10.7 N, the largest force of any SmolVLA run here).

**Development sweep** (seeds 4000–4019, used only to choose the setting):

| Setting | Target ≥ 80 % | Head or force | Grasp switches |
| --- | ---: | ---: | ---: |
| no filter, three earlier runs | 6, 9, 8 | 9, 9 | about 14 |
| hold 1 s | 9 | 9 | 7.5 |
| hold 2 s | 9 | 9 | 5.2 |
| hold 3 s | 9 | 10 | 4.2 |
| regrasp only within 5 cm | 5 | 9 | 3.9 |

Longer holds cut the switching further and pass the same 9 scenes.

**Reading.** The short holds are a symptom. Holding on for longer does not move the tool to where the cloth has to go, so
the scenes that failed still fail. This is against the first suggestion in `SMOLVLA_FLICKER.md`; the others there (longer action
chunks or history, more or different demonstrations) are untested.

**Limits, and what was not checked.**
- The two unfiltered fresh runs came out **identical on every scene**, so they give no measure of run-to-run noise here. On the
  development scenes three unfiltered runs gave 6, 9 and 8, so a 1-scene difference is inside what reruns alone produce.
- The 5 cm regrasp rule was **not run on fresh scenes** (dropped at the owner's request, see the plan's amendment). That it hurts
  rests on one development run: 5 of 20, with 68 grasp requests refused an episode.
- One checkpoint, one scene family, 20 scenes. A stop command or contact abort overrides the hold in code and in unit tests
  (`test_grasp_filter.py`); the scene has neither, so that path was not exercised in an episode.
- Not retrained, no hardware.

Signed: Claude (Anthropic), on Naveen's laptop
