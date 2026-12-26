# One repaired sleeve-off bridge: card #476

**Scope:** one user-authorized, no-model comparison on ten previously used
development people, four matched conditions. The standalone plan was
committed before preparation/dry work; the source/controller and dry report
were frozen before any removal physics. This is not a model comparison,
a vision-only policy, a realistic friction-grasp validation, or a claim of
clinical safety.

Native source: `card-417-joined` commit
`d2f9557f773ea545d4a4200137ad78bbca8bf92a` (source unchanged in this PR).
MuJoCo 4.2.0, usual tubes body, dry skin 0.39, true friction
(elliptic cone, impratio100), 0.005s physics/0.1s native control, slow=0.03.
Seeds 421004 and 421006–421014 only. No locked people, no paid model,
no laptop, no merge.

The baseline is exactly native `script|slow=0.03`, including native
arm-estimation error, geometry-aware path, selected top/cuff/pinch hand
and 5cm offset-aware reach, ring-clear stop. All bounded methods use
the prior #476 shared 8.5cm nearest-edge helper with three adjacent equality
attachments, shoulder anchor released only on successful close. These
idealized grips intentionally differ from the native script's selection:
this is bridge feasibility, not an isolated cadence ablation or real
friction contact. The fixed path uses the previously defined mean pose and
no observed human geometry for its route; common low-level native IK and
clearance assistance use geometry and native slow-down. Idle commands are
zero motor deltas (no IK movement). Contact forces are evaluator-only.

## Dry removal, before the physical run

A native start requires actual preparation (sleeve on, robot reset path,
human reposition). Ten isolated native prepared models/snapshots retained
in worker memory, then **zero removal physics** with a perfect follower
and rigid translation proxy of held cloth. A dry grasp only approximates
nearest-edge acquisition geometrically. The proxy is not a cloth solver,
cannot predict forces, slip or success, and does not establish that the
adaptive physical path will fit the budget. Native state hashes are checked
before and after every dry removal; `Kept.back()` restores exact model and
simulation state for each physical method. Preparation stage metrics are
recorded separately and were not used to tune the controller.

| Dry round | Completed within 59 | Active order range |
|---|---:|---:|
| First translation | 9/10 | 42–59; 421013 exhausted 59 before completion |
| Repaired translation, frozen | 10/10 | 38–56 |

Only the translation work was revised in dry round two. Native waypoint
progress occurs before issuing a target; a continuously ordered polyline
is advanced to the first exit of a reachable sphere (6cm maximum Euclidean
delta) rather than wasting chord length at turns. The existing 3cm
native done tolerance permits requesting the final endpoint without
wasting another tiny step; the actuator command is still capped at 6cm.
This is a straight-line action approximation of a native polyline: it may
cut corners inside a macro step and is not a collision-free route proof.
A 1s command covers native rest/tremor sample windows below 1s; the 1.5s
rise uses two commands, not 15s; tremor windows take actual 0.1s samples
within the macro order. Pauses rounded up to 1s decision boundaries.
Both dry traces and matched start summaries are archived in
`dry_evidence/`. See `FREEZE.json` for hashes including the exact plan
and executable files. The final implementation was frozen as a separate
commit after dry evidence was complete.

## Physical action and evaluator

Each bounded action JSON is exactly `delta_cm` (three finite numbers,
Euclidean norm <=6) and `fingers` (open or closed). Over one simulation
second, ten 0.1s native IK target interpolants run from measured hand
position to capped endpoint. No mid-order autonomous grasp request
or privileged ring-clear policy stop. At most 59 active orders, then
an explicit zero/open command and ten neutral control ticks for retention.
The teacher sees simulator geometry as the native path planner; no model
ever received it. Record both native endpoint and strict retained-off.
Retained-off means zero true rings at endpoint and all ten retention
ticks, no unreleased grasp, peak combined person force <=10/15N.

Actual native force sampling is in `DressingEnv._follow_gripper` after
each physics step; it separately accumulates the maxima of cloth,
robot-person, and their simultaneous sum, then includes the control
endpoint in `largest_forces_newtons`. The simultaneous combined
maximum is not the sum of the separate maxima. The evaluator stores
the per-control maximum, ring counts, actual motor action and measured
hand poses. The bounded trace stores grip events, target interpolation,
actual tip travel, and command timing. These are **private evaluator
diagnostics**, not model inputs.

Two actual fixed-camera images sampled every ten orders in the first
bounded episode are stored with positive-list JSON fields: task,
decision clock, own hand tip, previous action, images; optional gripper
reaction vector from ideal grasp constraints only. No human aggregate/per-part
force, cuff position, seed, rings, teacher label, or evaluation outcome
in the public observation. Camera occlusion is possible in the oblique
view; the overhead view complements it. No claim that these observations
are enough for a generalizing policy.

## Reproduce

Install the pinned repo dependencies in an isolated environment, then
ensure MuJoCo 4.2.0 and Pillow. From this experiment directory:

```bash
python run.py --baseline /path/to/pinned-gym-checkout --out /tmp/sleeve476-replay --workers 4
```

The native checkout must have the pinned source unchanged, and the
output folder must not exist. Workers prepare the ten starts once and
perform the dry path check on the final repaired translation, then wait.
In a second terminal from this directory, after verifying ten
`dry-1-*.json` files and all passed, release the runner (a new physical
run is appropriate only when separately authorized):

```python
from pathlib import Path
import json, hashlib
p=Path('/tmp/sleeve476-replay')
f=json.loads(Path('FREEZE.json').read_text())
d=[json.loads(x.read_text()) for x in p.glob('dry-1-*.json')]
assert len(d)==10 and all(x['pass_path'] for x in d)
assert all(hashlib.sha256(Path(k).read_bytes()).hexdigest()==v
           for k,v in f['code_sha256'].items())
assert not list(p.glob('row-*.json')) and not (p/'RUN').exists()
(p/'RUN.tmp').write_text(json.dumps(f))
(p/'RUN.tmp').rename(p/'RUN')
```

Use `STOP` (empty file in output folder) instead if dry fails. The
historical execution was one dry process with round-two reload and then
one RUN marker. It did not regenerate the ten native starts. The final
translation should pass its first dry round on replay. No model or
API is needed. Evidence recount:

```bash
python score.py rows.jsonl.gz --out summary-recount.json
SLEEVE476_BASE=/path/to/pinned-gym-checkout python -m unittest -v test_bridge.py test_dry_evidence.py
```

## Physical results: complete 40/40, no errors

**Gate failed: bridge 5/10 at 10N (<8/10), despite all paths fitting the order budget. Native comparator 10/10 at 10N.** No third version, other people, model calls or further runs. The repaired bridge is not promoted.

| Method | Geometry retained off | Strict at 10N | Strict at 15N | Median / max peak N | Median active orders |
|---|---:|---:|---:|---:|---:|
| native_script | 10/10 | 10/10 | 10/10 | 2.62 / 8.90 | native 0.1s |
| bounded_teacher | 7/10 | 5/10 | 6/10 | 4.85 / 15.79 | 42.5 |
| fixed_path | 7/10 | 2/10 | 6/10 | 10.22 / 19.38 | 24.0 |
| no_motion | 0/10 | 0/10 | 0/10 | 0.87 / 4.86 | 59.0 |

All 40 removal episodes started from matched prep digests, 40/40 eligible starts, no error, no hidden ring-based early stopping for bounded conditions. All retained grasps were released. All 40 robot-person peak forces were 0.000 N; measured force-limit failures here are cloth, not direct robot contact. Worker wall time for the physical batch: 388.2 s including camera/logging; per-episode wall time in rows (not simulator speed claim). Native endpoint results equal retained-off 10/15N counts for all four methods.

| Person | Robot | Arm | Native: rings / N | Repaired bridge: rings / N | Bridge orders | Fixed: rings / N | Idle: rings / N |
|---|---|---|---:|---:|---:|---:|---:|
| 421004 | Sawyer | same | 0 / 2.39 ✓ | 0 / 2.43 ✓ | 41 | 0 / 9.93 ✓ | 9 / 0.84 |
| 421006 | Jaco | low | 0 / 5.76 ✓ | 0 / 6.32 ✓ | 42 | 9 / 1.63 | 9 / 1.63 |
| 421007 | PR2 | low | 0 / 7.62 ✓ | 0 / 4.83 ✓ | 35 | 9 / 0.74 | 9 / 0.74 |
| 421008 | Panda | low | 0 / 2.86 ✓ | 4 / 13.63 | 52 | 0 / 10.50 | 9 / 2.86 |
| 421009 | Sawyer | low | 0 / 4.86 ✓ | 0 / 4.86 ✓ | 48 | 9 / 4.86 | 9 / 4.86 |
| 421010 | Baxter | bent | 0 / 2.37 ✓ | 0 / 14.78 | 42 | 0 / 11.86 | 9 / 0.89 |
| 421011 | Jaco | bent | 0 / 1.79 ✓ | 0 / 1.98 ✓ | 43 | 0 / 9.55 ✓ | 9 / 0.63 |
| 421012 | PR2 | bent | 0 / 0.93 ✓ | 0 / 15.79 | 42 | 0 / 12.03 | 8 / 0.93 |
| 421013 | Panda | bent | 0 / 8.90 ✓ | 9 / 0.84 | 56 | 0 / 19.38 | 9 / 0.84 |
| 421014 | Sawyer | bent | 0 / 1.45 ✓ | 9 / 0.69 | 49 | 0 / 11.08 | 9 / 0.69 |

✓ = strict retained-off at 10N (unrounded threshold); full unrounded 10/15N results and separate cloth and robot peaks in summary.json and rows. A low force on a sleeve still on is not success.

### Bridge failure diagnosis at 10N (overlapping categories)

| Person | Failure | Evidence |
|---|---|---|
| 421008 | Fit + cloth-force | 4 rings at endpoint/retention; 13.6324N cloth; nearest-edge helper acquired top edge for both requests instead of cuff at second, transient 0 rings occurred earlier, not retained |
| 421010 | Cloth-force | Off and retained; 14.7818N cloth; passes only 15N |
| 421012 | Cloth-force | Off and retained; 15.7906N cloth; both gates fail |
| 421013 | Cuff not acquired / sleeve remained | First top acquired; second close was 85.7145mm from nearest cuff (>85mm gate); 9 rings remained, 0.8401N cloth |
| 421014 | Cuff not acquired / sleeve remained | First top acquired; second close was 91.7709mm from nearest cuff (>85mm gate); 9 rings remained, 0.6880N cloth |

All 10 bridge paths ended path_complete in 35–56 active commands plus explicit terminal opening/retention; none timed out. Unlike prior translation (0/10 at 10N), the corrected interface can fit the planned task horizon and gives 5/10 strict passes. The historical run used older source, larger timestep and no slow-down rule; changes are bundled, so do not attribute gain entirely to timing or any one change. Native result improved 8/10 →10/10 under the updated settings; again not a controlled single-variable comparison. Remaining issue is actual contact/cloth geometry/grasp acquisition, not repeated waypoint timing. This does not prove a better physical grip or general model can solve it. With fewer than 8, close bridge work as specified.

Fixed-path control: 2/10 strict at 10N, 6/10 at 15N, 7/10 geometrically off; three retained geometric failures and five >10N cloth peaks. Idle: 0/10 both gates, all ten retained sleeve. Full per-person cause lists in summary.json.

### Artifacts and tests

- rows.jsonl.gz stores all 40 raw episodes with endpoint, force series, ring history, actual 0.1s motor commands, explicit bounded orders, grip captures/releases and timings; compare against rows-sha256.txt.
- execution.json records the actual one-time RUN release timestamp, frozen hashes and 40 rows.
- camera_samples/: ten actual JPEGs (five decision times, two views) and observation envelopes with/without gripper reaction; zero camera errors, all hashes verified.
- score.py recomputes all gates and validates every row, matched digest, force series, 59+1 timing, interpolated 6cm command bounds and retention metrics.
- Tests: 5 pre-physics bridge/dry tests + 2 physical-evidence checks. No extra physics replay was run after the 40 episodes.

Signed: Dot (OpenAI), cloud.
