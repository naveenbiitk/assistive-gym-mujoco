# Frontier-model action interface: cloud preflight (card 476)

**Outcome: passed the original interface gate, not a frontier model benchmark.** A separate [one-episode blinded helper pilot](HELPER_PILOT.md) was subsequently completed; it is not part of the 40-run table below. 40/40 simulations completed with no errors on ten matched practice people. The teacher-script adapter achieved 8/10 successful lower-leg towel placements, native script 8/10, idle 0/10, and a fixed-action sequence 6/10, at the agreed 10 N simulated cloth-force threshold. Seven unit tests pass. No model endpoint was accessed.

| method | successful (10 N) | successful (15 N) | over 10 N | median / maximum cloth-person force (N) | mean retained coverage |
| --- | ---: | ---: | ---: | ---: | ---: |
| Native script | 8/10 | 8/10 | 0 | 4.8314 / 6.1978 | 96.79% |
| Privileged script via bounded JSON | 8/10 | 8/10 | 0 | 4.4781 / 8.0363 | 96.57% |
| Observation-only idle | 0/10 | 0/10 | 0 | 0 / 0 | 0% |
| Frozen fixed action sequence | 6/10 | 7/10 | 1 | 5.501 / 11.2729 | 90.61% |

Both native and bridged teacher succeed on the same eight. Fixed sequence succeeds on four in common and two missed by both scripts; the teacher wins four and loses two head-to-head. Even a basic frozen open-loop trajectory does fairly well: future models must outperform this control before attributing performance to model intelligence. One fixed-sequence attempt violates the 10 N gate. Idle success of zero is not proof of model utility.

The 8/10 teacher and 0/10 idle preflight gate is satisfied exactly. Thirty observation-only idle decisions really rendered two frames each (three decisions for each of ten seeds); first-pair camera JPEG hashes are 20 distinct hashes, and every live idle observation omitted hand-force readings. A mocked observation test separately verifies the same envelope with and without grip-force readings, with strict positive-list keys. No real-policy force ablation yet, no model tested.

See [PLAN.md](PLAN.md) for frozen design, [rows.jsonl](rows.jsonl) for all 40 episodes, [summary.json](summary.json) for a strict paired scorer, and [run-output.txt](run-output.txt) for terminal results. The experiment ran in 108.19 s wall time using two separate CPU worker processes (concurrent cloud load, not a performance benchmark). Per-method median episode wall times: 5.342 s native script, 5.526 s teacher bridge, 3.592 s idle, 5.127 s fixed. No retries; no unexpected stops, forced horizon releases, invalid actions or missing physics metadata. All measured robot-person, robot-bed, inter-robot and head-contact/coverage fields were zero. This is a development pilot; neither forces nor any simulated gate establish clinical safety.

## Failures retained

- Seeds 441007 and 441008: native script missed >=90% retained coverage (86.79%, 86.29%), while bridged teacher missed the same people (87.00%, 83.41%). All four remained below 10 N.
- Fixed sequence: inadequate retained coverage on 441002 (80.58%), 441003 (73.19%), 441006 (66.94%); 441005 covered the target but exceeded 10 N (11.2729 N).
- Idle produced no coverage (release only after two seconds of no commanded motion).
- The bridge does not guarantee trajectory equivalence: it uses the existing native `orders()/follow()` callback rather than the native `drive=False` lift branch; even matching normalized commands can invoke a slightly different motor path. The same-success result is an interface check, not a bit-exact physics comparison.

## What the controller gets

The trusted bridge converts a two-hand action into the native seven primitive orders used by earlier learning work. Each hand may move forward/backward at up to 30 cm/s and command a bounded side/up displacement of up to 10 cm relative to its current position; an explicit boolean releases both. The JSON validation rejects extra keys, duplicates, incorrect types, NaN, infinities and out-of-range values. The observation callback only receives a serialized JSON string containing:
- one task instruction, two 256x256 camera JPEGs from card #403, clock tick, proprioceptive hand tip positions, and previous action;
- optional per-hand grip force magnitude (NOT exact person-contact forces).

It does not receive the seed, script labels, exact human state, contact list, phase, future pose or reward. The teacher adapter **does** receive the script orders, and is a separately labelled privileged control. Observations are produced from the trusted simulator, and action execution uses the native motor limits; the pilot repeats commands for ten native 0.1-s control ticks between decisions, with a ceiling of 420 ticks. Invalid actions trigger the simulator's existing release/exit path rather than being executed. This is not a safe hardware controller. In-process Python policy callbacks are not a hostile-code security sandbox; future model integration must place the controller in a separate process with only the serialized observations.

The native `Cover.run(pilot=...)` still handles hidden teacher bookkeeping and common automatic retreat after release. The scripted camera-only controller never sees those teacher fields or their switching event. The scene still starts with ideal pre-grasped cloth, no cloth-robot collisions, and a fixed person; these are important limitations inherited from #403, not new engineering accomplishments.

## Exact reproduction

The implementation files live on a branch from the main repository but **main at `59b84a7477ddfa3a5c22c2255a878f714c4f4add` does not contain the newer towel and blanket scenes**. The independent baseline is the pinned public `card-403-smolvla` experimental branch `bf9833666927a14460e495183449c11000d7a835` (source also used by the #403 comparison). Do not merge the branch to run the pilot. From the PR worktree:

```bash
ROOT="$(git rev-parse --show-toplevel)"
BASELINE=/tmp/card476-pinned
git fetch --depth=1 origin bf9833666927a14460e495183449c11000d7a835
git worktree add --detach "$BASELINE" bf9833666927a14460e495183449c11000d7a835
python3.12 -m venv /tmp/card476-env
PY=/tmp/card476-env/bin/python
"$PY" -m pip install 'mujoco==4.2.0' 'numpy==2.3.5' 'Pillow==13.0.0' \
  'gymnasium==1.4.0' 'scipy==1.17.0'
cd "$ROOT/docs/experiments/2026-12-26-deepmind-preflight/frontier_action"
"$PY" -m unittest -v test_action_interface.py
MUJOCO_GL=egl "$PY" run.py --baseline "$BASELINE" --out /tmp/card476-rows.jsonl --workers 2
"$PY" score.py /tmp/card476-rows.jsonl --out /tmp/card476-summary.json
```

This example needs an EGL-compatible render backend (actual cloud EGL works; OSMesa not available). The preflight itself used Python 3.12.16, MuJoCo/mujoco-core 4.2.0, numpy 2.3.5, Pillow 13.0.0, gymnasium 1.4.0, scipy 1.17.0; no torch or paid endpoint. The runner verifies the exact source SHA and tracked-clean status, imports Gym and the task only from that checkout, audits real body/elliptic cone/impratio 100/mattress 1.0, and permits only the frozen ten non-locked seeds. It uses the native task's success definition with limits at 10 N and 15 N in parallel. The plan and action code were frozen in local commits 62eb190 and 176c75d before the simulations. No locked test participants, no training, no changes to native defaults.

## Next gate

Step 2 of #476 is independent model evaluation, not scripted teacher imitation. A legitimate model path requires authorized access and a genuinely blinded controller that receives only the JSON+images. No paid model keys or runtime have been used or solicited here. Freeze the prompt/model/version and identical cadence; evaluate first on these ten practice people with and without grip force, matched to fixed sequence; keep error/timeout rows and report median decision latency. The action bridge must not hand the model teacher labels. If a model fails the card's predeclared thresholds, stop. Only then consider other tasks, force ablations, held-back people or `playground eval` packaging. No Google Playground registry compatibility is claimed here: the native hook has been exercised, not exported as an EvalSpec.

Signed: Dot, OpenAI cloud, 26 December 2026.
