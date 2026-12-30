# #483/#478: MuJoCo Warp cloth preflight on Dot Cloud

**Decision:** The existing blanket/towel scenes can run in **Warp CPU mode**, with the original native servo-row rule, without substituting rigid cloth, disabling contacts, or changing the true-friction configuration. The bounded checks support a GPU *measurement*, not a speed or training claim. **GPU test and PPO training are not run:** the cloud has no CUDA driver/device. The CUDA entry point correctly stops rather than silently running on CPU.

## Frozen configuration and protocol

- Code/PR base: Assistive Gym main `59b84a7477ddfa3a5c22c2255a878f714c4f4add`; the actual cloth task source is **`card-448-ppo-three-trainings` at `1bdcd4410caabf19a4df23b07330a6bb7655b836`**, because main does not yet contain `tools/blanket_cover` or `tools/towel`. A source-only archive of that exact commit was used in an isolated directory. No modification to the scene source or library. The blanket uses the branch's `real` controller and the towel the `ours` lower-legs controller. Both are actual native cloth tasks: two Stretch robots, deformable flex grid, existing connect-equality grips, contact settings and pre-staged cloth.
- Native MuJoCo 4.2.0, MuJoCo Warp 4.2.0, warp-lang 1.20.1, Python 3.12.16, NumPy 2.5.5. CPU AMD EPYC 9V74. `ASSISTIVE_BODY=real`, `ASSISTIVE_FRICTION=true` (elliptic cone, impratio 100); timestep 0.01s. Development seeds 441003 (blanket) and 441004 (towel), neither belongs to a locked cohort. No models trained.
- Following [#81](https://github.com/naveenbiitk/dot-tasks/issues/81), report 10mm RMS cloth landmark criterion, both 10/15 N gate classifications, exact force errors and constraint counts; contact parity is not accepted solely on RMS. Unlike old reference results there is no blanket claim that a force match on low-force samples verifies near-threshold safety. No body force upper-bound claim.
- Run each original native controller through completion. At step 0, first cloth/person resultant force >0.5 N, and every 200th native step with >0.5 N, copy full `mjSTATE_INTEGRATION` immediately before stepping. For each checkpoint native replay reproduces its original state within 1e-9 absolute qpos and original force within 1e-6 N, then Warp is measured from exactly that state.
- Compare a contiguous 64-physics-step (0.64 s) replay from the first contacting snapshot, using both backends' original custom reference acceleration rule `(rate*(ctrl-qpos)-qvel)/dt`, unchanged ctrl and equality activation per recorded step. This uses fixed native-recorded controls, not a closed-loop Warp controller. For continuous replay, both backends step the same way without the scene wrapper's per-control-step extra forward call. Existing per-substep clamps/hooks or mocap changes are rejected. All checked steps reject overflow and nonfinite coordinates.
- Force definition: sum of resultant magnitudes of active cloth-to-human contacts, including tangential components, native `mj_contactForce` vs Warp `contact_force`. No normal-force proxy or assumption that arbitrary constraint rows are consecutive. This equals the task's `Forces.cloth('person')` definition with its elliptic cone. Cloth RMS uses the task flex vertices' translational joint coordinates (same fixed model and initialization; vertex body has three slide DOFs). This tests only active fixed-mesh geometry across the compared states.
- Duplicate diagnostic distinguishes coincident points and normals on the exact geom/flex/element/vertex IDs (1 μm position / 1e-5 normal tolerance), plus a wider same-geom/flex check. Shared locations on adjacent elements may be physically meaningful; no contact records are removed. This is a diagnostic rather than a fix to prior #478 duplicate observations.
- Capacities: 1024 contacts/world, 3000 constraints/world, 200000 sparse Jacobian nnz/world, no overflow. On CUDA, aggregate contacts are shared; guard checks actual overflow and capacity counters every step, with sticky flags. CPU measurement is bounded 2-process smoke only since parallel agents share the cloud; future GPU run must use matched 12-worker native baseline on the same hardware.

## Actual results

Native original closed-loop task:

|Task|Recorded native physics steps|Final retention coverage minimum|Native peak cloth/person force|Robot/person peak|
|---|---:|---:|---:|---:|
|Blanket|2660|99.656%|8.4263 N|0 N|
|Towel, lower legs|1960|99.790%|5.2118 N|0 N|

Independent single-step matching:

|Task|Checkpoints with matching cloth/person active contact counts|Max force error|Max vertex RMS|10 N/15 N classification|
|---|---:|---:|---:|---:|
|Blanket|11/11|0.145257 N|0.069417 mm|11/11 each|
|Towel|9/9|0.019544 N|0.022271 mm|9/9 each|

All 20 snapshots reproduce the original native single step at the tolerances above. One blanket checkpoint at step 2200 has 1031 native vs 1027 Warp total constraint rows, with equal cloth/person active contact counts (38); no exact coincident duplicate or wider coincident geom/flex pair observed on either backend. This does not rule out the prior #478 duplicate-contact issue on other scenes.

Contiguous replay:

|Task|Native/Warp peak cloth force|Max absolute force error|Max / final vertex RMS|Matching contact counts|10 N/15 N classification|
|---|---:|---:|---:|---:|---:|
|Blanket|0.8972 / 0.8766 N|0.076857 N|0.3522 / 0.2055 mm|31/64|64/64 each|
|Towel|1.0789 / 1.0826 N|0.026990 N|0.5803 / 0.5648 mm|61/64|64/64 each|

Despite excellent geometry similarity, active contact counts diverge during continuous replay. All tested force samples are below both limits; they **do not establish correct classification of force breaches**. Near-threshold perturbation replicates (previous independent #478 note ran twenty nudges) and full-task contact/release/coverage parity remain necessary before a training adoption gate. No coincident duplicates were detected in either continuous window; this is not a global absence proof. No locked or held-out benchmark results reported.

CPU throughput entry point smoke (2 processes, 64 physics steps after warm-up, two repeated independent windows; unisolated cloud, simultaneous agents):

|Task|Aggregate steps/s trials|
|---|---:|
|Blanket|288.9, 457.1|
|Towel|1092.9, 1192.5|

These are not controlled CPU-vs-GPU benchmark results. The variance is visible, and these two scene windows have different model/constraint sizes. Warm-ups excluded. No training, runtime acceleration or GPU memory result. Initial CPU Warp first-ever compile plus one step took ~142 s in separate import/step smoke (informational only; no comparison timing, not a steady-state benchmark).

## Reproduction

From the PR checkout run the script with the **separate** #448 exact scene checkout on the Python import path. No third-party data download is needed.

```sh
git fetch origin card-448-ppo-three-trainings
git worktree add --detach /tmp/gym448-scene 1bdcd4410caabf19a4df23b07330a6bb7655b836
python -m venv /tmp/gym-warp
/tmp/gym-warp/bin/pip install 'mujoco==4.2.0' 'mujoco-warp==4.2.0' 'warp-lang==1.20.1' 'numpy==2.5.5' 'scipy==1.18.1' 'gymnasium==1.4.0'
P="$PWD/docs/experiments/2026-12-26-deepmind-preflight/warp_cloth/preflight.py"
export PYTHONPATH=/tmp/gym448-scene
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
for TASK in blanket towel; do
  /tmp/gym-warp/bin/python "$P" --task "$TASK" --mode parity --steps 64 --out "/tmp/${TASK}-parity.json"
  /tmp/gym-warp/bin/python "$P" --task "$TASK" --mode cpu-throughput --workers 2 --steps 64 --repeats 2 --out "/tmp/${TASK}-cpu2.json"
done
cd "$(dirname "$P")"
/tmp/gym-warp/bin/python -m unittest -v test_preflight.py
```

On a separately authorized CUDA machine with a compatible driver and no conflicting training job, measure both entry points **on the same machine**:

```sh
for TASK in blanket towel; do
  /tmp/gym-warp/bin/python "$P" --task "$TASK" --mode cpu-throughput --workers 12 --steps 512 --repeats 3 --out "/tmp/${TASK}-cpu12.json"
  /tmp/gym-warp/bin/python "$P" --task "$TASK" --mode cuda-throughput --batches 64 256 1024 --steps 512 --repeats 3 --out "/tmp/${TASK}-gpu.json"
done
```

The optional CUDA mode uses real fixed control windows resident on device, not host copies per physics step; native servo update is a Warp kernel. It uses conservative allocation skip, available-memory readings, explicit synchronization, warm-up outside measurement, sticky overflow flags, constraint/contact capacity maxima and nonfinite checks. The input and guard kernels passed CPU unit tests, not CUDA tests. If the chosen GPU cannot support CUDA 13.x build, install a **verified compatible** warp-lang CUDA 12 build before testing (do not upgrade the laptop system driver without permission). Actual CUDA allocation and timing are **unverified**. The timed window only measures repeated physics, servo/ctrl/guard kernels and synchronization, not the production policy, reward/coverage or host transfer loop. Batch worlds repeat one identical scene, not diverse bodies. Use >=2x aggregate median throughput over 12 native CPU workers as the next gate, only after real GPU parity is checked; never use GPU evaluations as paper rows. If 512 consecutive steps are unavailable after first contact the runner fails explicitly; choose the same smaller length on both backends.

## Tests and limitations

Three unit tests pass: development seed exclusions, duplicate detection, and actual CPU execution of the device control and overflow kernels. Native replay original-state reconstructions and full native tasks passed; actual paired Warp CPU steps and 64-step trajectories completed. No CUDA GPU was present (Warp initialized only `cpu`, NVIDIA driver unavailable; `--mode cuda-throughput` failed immediately with `No CUDA device: GPU timing not attempted`). No GPU billing, no laptop action, no PPO. Record files are synthetic simulation metrics only. No changes to Gym defaults, task assets, external data, prior branches or heldout cohorts.

Signed: Dot (OpenAI), cloud
