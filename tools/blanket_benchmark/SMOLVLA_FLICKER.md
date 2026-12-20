# Why the fine-tuned SmolVLA flickers its grasp (trace check, 2026-12-20)

Asked by Naveen on the 2026-12-20 call: does each grasp toggle come before the cloth slips, or after? Done on the laptop,
after PR 26's result, on the same checkpoint and held-out scenes. Not a new experiment: a reading of what the policy does.

**Answer: neither. The cloth cannot slip in this scene.** The grasp is a MuJoCo equality constraint that pins one blanket vertex
to the tool until the policy switches the flag off (`blanket_env.py`, `set_grasp`). Every toggle is the policy's own release or
regrasp; there is nothing for it to react to. The question becomes: what does the policy do when it lets go, and what separates
the scenes that pass from those that fail.

## How it was measured

`smolvla_flicker.py` reruns the 20 held-out scenes (seeds 4000–4019, 3 GPU workers, 9 min) and logs at every step the policy's raw
grasp output, the grasp flag, the pinned vertex, the tool height and its distance to the nearest cloth vertex, exposure and force.
`smolvla_flicker_analyse.py` times each toggle. The teacher's holds come from the 40 recorded demonstrations: two holds per demo,
median 7.6 s, shortest 1.9 s, with 1.3 s between them; it releases at 1.03–1.11 m, lifted.

Seeding is not bit-exact on the GPU: this rerun gives 8 of 20 scenes at ≥ 80 % target (the seeded rerun in `SMOLVLA_RESULT.md`
gave 9, the first run 6). The pattern below does not depend on which run.

Data: `~/research/data/blanket-smolvla/flicker/` (per-step JSON per scene, `flicker_timing.json`, `log.txt`), on the laptop only.

## What the toggles are

Over 20 scenes, 301 releases and 306 regrasps:

- **Holds are far too short.** 280 of 301 releases ended a hold shorter than the teacher's shortest (1.9 s); 254 lasted 1 s or less.
- **The regrasp follows at once, from far away.** 264 of 306 regrasps came sooner than the teacher's 1.3 s gap, 173 within 0.3 s.
  At the regrasp the tool was a median 9.1 cm from the nearest cloth vertex, over 10 cm in 149 cases. The constraint then pulls
  that vertex to the tool: cloth moves without a pull. 44 regrasps were followed within 1 s by robot–person force over 1 N.
- **Letting go rarely loses exposure directly** (8 of 301 releases). The damage is that the cloth is never carried long enough.
- **Mostly not threshold chatter.** 89.7 % of raw grasp outputs are within 0.2 of 0 or 1; 2.8 % lie in the 0.4–0.6 band. 62 of 301
  releases fall on an action-chunk boundary, so most toggles are written inside one predicted 1 s chunk.

## Pass against fail

| | scenes | switches, median | longest hold, median | time held in 25 s, median |
| --- | --- | --- | --- | --- |
| target ≥ 80 % | 8 | 8 | 9.9 s | 15.2 s |
| target < 80 % | 12 | 20.5 | 1.75 s | 9.4 s |

Every passing scene but one (4015) had at least one hold of 4.6 s or more; 7 of the 12 failing scenes never held for 4 s, and
5 never reached the teacher's shortest hold at all. The one exception each way: 4015 passed with 23 switches and no hold over 1.6 s
(it dragged the cloth in short tugs), and 4002 failed with a 5.3 s hold (it carried the wrong part of the blanket).

## What this suggests, not tested

The failure is grasp timing, not grasp detection: the policy knows when to grasp (raw output crisp) but not how long to hold.
In order of cost:

1. **A minimum hold time at execution** (ignore a release in the first ~2 s of a hold, and a regrasp farther than ~5 cm from the
   cloth), scored on the development scenes first, then on fresh scenes. This changes nothing in the policy and would show how much
   of the gap is hold length alone. It must still honour stop and release at once if a stop cue is ever added.
2. **Demonstrations that cover long holds under load**: the 40 demos hold for 7.6 s on median, but at 10 Hz with 1 s chunks the policy
   sees only 10 steps of context, inside which a hold has no end in sight. Longer chunks or a longer history are the alternative.
3. Doubling the demos as they are would add more of what the policy already copies well (where to grasp) and not what it misses.

## Not checked

Whether a minimum hold fixes anything (not run). Whether the chunk length drives it (not varied). Scenes beyond the 20 held-out ones.

Signed: Claude (Anthropic), on Naveen's laptop
