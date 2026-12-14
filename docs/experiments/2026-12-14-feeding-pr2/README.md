# FeedingPR2 checkpoint optimization

Starting revision: `c064f840963e21bcf0e9e350b6a4baf5449bfa83`. The supplied reference
is the card #73-settings PPO pilot's FeedingPR2-s0 checkpoint after 504,000
interactions. Use its paired `vecnormalize.pkl`; a policy without the matching
observation statistics is not this baseline. The archived evaluation was 42/100.
The source experiment's per-episode baseline is
[`FeedingPR2-s0.trained.csv`](../2026-12-13-task-pilot/pilot/eval/FeedingPR2-s0.trained.csv).

## Protocol

- Replay seeds 100000–100099 for comparison with the archived implementation.
  The primary comparison uses new matched scenes 130000–130099. Development
  scenes 120000–120035 are separate from both.
- Baseline: the supplied deterministic policy with original dynamics, rewards,
  resets and success criterion (six of eight pieces delivered).
- Inference-only search: baseline plus slow-near (1, .55), fast-near (1, 1.35),
  fast-far/slow-near (1.35, .65), slow-far (.7, 1), and zero commands after
  delivery of six pieces. Gains apply outside/inside 10 cm from the mouth.
  Make the development choice by most successes subject to average episode
  peak no more than 0.5 N above baseline and p95 peak no more than 2 N above
  baseline, then lowest mean peak, then highest original task return. Include
  the parent in the development set, so a weaker wrapper need not be selected.
  Neither force margin is a real-world safety threshold.
- Learning: two extensions of the same supplied checkpoint, each with seeds
  723 and 724. Keep actor, critic, optimizer and normalization. Each arm uses
  64,800 interactions, rollouts of 3,600, five epochs, learning rate 0.00005;
  one arm keeps the reward and one subtracts `0.5 * max(0, force_N - 2)`
  per step. There is no reward or physics change during evaluation. These are
  two continuation seeds from **one** starting policy, not independent
  fresh-training replications. The soft cost is not a force limiter.
- Report actual simulator force in newtons sampled at the control step, not
  continuous impact peaks, with mean/p95 of per-episode peaks, full-episode
  return, pieces delivered, counted successes, and paired comparisons by seed
  and start-observation checksum. No claim about real robot safety or transfer.
- Library checkpoint files are intentionally not committed. Only load a
  checkpoint and its normalization pickle if you trust its provenance.

## Reproduce

```bash
python -m pip install -e ".[mujoco,train]"
MODEL=/path/to/models/pilot/FeedingPR2-s0
mkdir -p run
python tools/feeding_checkpoint_search.py eval --checkpoint "$MODEL" \
  --first 130000 --count 100 --out run/base.csv
python tools/feeding_checkpoint_search.py tune --checkpoint "$MODEL" \
  --seed 723 --penalty .5 --out run/cost-723
python tools/feeding_checkpoint_search.py eval --checkpoint run/cost-723/final \
  --first 130000 --count 100 --out run/cost-723.csv
python tools/feeding_checkpoint_summary.py run/base.csv run/cost-723.csv
```

The evaluator skips the saved Python learning-rate callable, which is not
used by inference. Without this override, the supplied PPO archive's Python
3.13 callable crashed inside SB3 policy initialization on Python 3.12.
This does not change how the repository's standard resume path works.

## Independently screened geometric control

A second, nonlearning candidate uses the PR2 spoon-site Jacobian with
damped least squares. It holds the starting spoon orientation, moves toward
a fixed offset below the simulated mouth, and holds position after six
pieces are delivered. It does not inspect particles, modify physics, or
sample alternative futures. It does require simulator state (including
the exact mouth target and success counter), so it is not an
observation-matched RL comparison or a deployable controller.

The direct and staged variants were explored on seeds 120000–120015.
The direct variant was frozen before either fresh 100-episode block
(130000–130099 and 131000–131099). Both are compared to the same frozen PPO
on the same reset hashes.

```bash
python tools/feeding_geometric.py --first 130000 --count 100 --out run/geometric.csv
python tools/feeding_checkpoint_summary.py run/base.csv run/geometric.csv
```

### Render the GIF

From the repository root, on a headless machine with an EGL driver:

~~~bash
MUJOCO_GL=egl python -m tools.record_feeding_geometric --seed 130002 --out feeding-pr2.gif
~~~

The renderer replays the same policy and saves a full per-step CSV beside the
GIF. The camera and text overlay do not change dynamics. The committed
6.9-second GIF is an illustrative success selected from the primary test
block, not a replacement for the full benchmark.
