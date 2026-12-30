# Supplemental one-episode blinded OpenAI helper pilot

**One exploratory model-driven episode passed on one already-used easy scenario.** This was separately authorized after the 40-run preflight passed. It is not a model comparison, not an independent held-out validation, and not a force ablation. Do not report 100% model success from this single demonstration. The frozen four-control cohort and its score have not been altered.

The pilot uses the same native lower-leg towel scene on allowed development seed **441000**, which all three moving controls passed. A newly spawned OpenAI high-reasoning helper started with no inherited task conversation (`fork_turns=none`); it received only the task instruction, public action schema, observations in its exchange directory, two native simulated camera JPEGs per decision, hand positions and prior command. Grip force was withheld. No script orders, simulator state, hidden feedback, actual person contact forces, or seed were provided to that helper. It was explicitly forbidden from inspecting source or other files. The helper reported that it inspected both camera images every decision and exclusively accessed the permitted exchange files; this is instruction-level blinding, not a hardened security isolation claim. No external model endpoint, paid model API, or new service was accessed.

The trusted adapter ran exactly one helper-controlled episode, with preselected limits: at most 18 decisions, 45 s per decision and 240 s total wall budget. It requested a valid JSON action, then ran up to ten native 0.1-s control ticks before the next observation, never sending model decisions to real hardware. No timeout, rejected action, retries, or forced release occurred.

| Single seed 441000, garment-person force gate 10 N | Native script | Privileged JSON bridge | Fixed sequence | Blinded helper (no grip force) |
| --- | ---: | ---: | ---: | ---: |
| Successful | Yes | Yes | Yes | Yes |
| Final retained coverage | 100% | 100% | 100% | 100% |
| Peak cloth-person force (N) | 4.2326 | 4.1835 | 4.9002 | 5.1241 |
| Task simulated seconds including common retreat | 15.5 | 15.5 | 16.0 | 9.0 |

Helper total wall time: 51.84 seconds; six decisions; no force signal; 12 actual camera views. Response latencies (including writing, agent/tool calls and polling): 11.732, 6.318, 8.431, 5.110, 8.287 and 6.334 seconds. Both grips released explicitly at control tick 50. All measured robot-person, robot-bed, robot-robot and head-coverage values were zero. Native 10 N and 15 N passes were both true; no controller invalidity. This is a genuine image-conditioned helper-driven motion demonstration, **not proof of superior intelligence, real-time robot speed or human safety**. It had higher simulated peak cloth force than all three moving controls on this seed.

Exact chosen action trace for both hands (forward cm/s, lateral offset cm, up offset cm):
1. (30, 0, 0)
2. (30, 0, 0)
3. (20, 0, 3)
4. (30, 0, 0)
5. (7, 0, -5)
6. release (explicit).

The archived [helper-result.json](helper-result.json) has the complete evaluated row and decision timings. The exact [helper-instructions.txt](helper-instructions.txt) and all public per-decision observations/actions are recorded under `helper_observations/`; camera JPEGs are not distributed, but all 12 image hashes are in [helper-observation-sha256.txt](helper-observation-sha256.txt). Only simulated data is involved. [helper-output.txt](helper-output.txt) records request/finish events. [helper-replay.json](helper-replay.json) is a deterministic action replay, **not a fresh model run**: all non-wall-time simulation row fields and all 12 camera image hashes reproduced exactly. A second hash-only deterministic replay checked that reproduction does not depend on distributing camera images. Two deterministic replays are additional reproducibility checks of the single recorded trajectory, not independent evaluations or model decisions.

The prompt and model experiment do not establish model identity across providers, or any effect from forces. A future experiment requires a frozen model/prompt/cadence, all ten designated practice people with and without grip force, a fixed-sequence control, matched sensing and held-back cohorts authorized under the existing rules. No paid model or held-out test was run.

## Run commands

The pinned public #403 source checkout and Python 4.2.0 MuJoCo environment are described in [README.md](README.md). IPC code frozen before the live pilot: local commit 268b80d, SHA-256 of `interactive.py` 23ceb5e7b295407d6321b3af1e56213c9561a3c8d6f0609e5b2ba49fbaf34ece. The frozen 40-run code has SHA-256 of `action_interface.py`: 28b0b1d5bb90a8d5f16ea95217ce162d5ff4fcde8ed455ba28725ca0cf0a2dab and `run.py`: f84cbf67e353831f714627f13b5d0e33cada645fa892da1e0f49f7a6aad0c508.

Run unit tests:
```bash
"$PY" -m unittest -v test_action_interface.py test_interactive.py
```
Nine tests pass including both IPC tests (atomic exchange and decision timeout).

Launch a new exploratory interactive trial only with an independently blinded helper. The helper must receive only the new exchange directory and the strict instructions there (do not pass it this report or simulation paths). Use new non-existing exchange/output paths:
```bash
MUJOCO_GL=egl "$PY" interactive.py --baseline "$BASELINE" \
  --exchange /tmp/card476-new-exchange --out /tmp/card476-new-result.json \
  --seed 441000 --decision-timeout 45 --total-timeout 240 --max-decisions 18
```
To exactly replay recorded actions, not ask a new helper, without exposing raw cameras:
```bash
MUJOCO_GL=egl "$PY" replay_helper.py --baseline "$BASELINE" \
  --record helper-result.json --out /tmp/card476-recorded-replay.json
```

Signed: Dot, OpenAI cloud (26 December 2026).
