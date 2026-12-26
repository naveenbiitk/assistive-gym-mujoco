# Sleeve-off bridge step 1 (#476): negative result, stopped before models

**The predeclared gate failed: 0/10 of the bounded teacher's matched practice attempts retained a removed sleeve within either 10 N or 15 N.** Native script removed and retained all 10 but passed the force criterion on 8/10 at 10 N and 9/10 at 15 N. The fixed path took 5 sleeves off but all five exceeded 10 N. The no-motion floor removed none. We did not tune, repeat the cohort, start a model, or open a protected test cohort.

## Complete paired outcomes

Each of four methods on the same ten USED people, total **40/40 valid physics episodes**, 10/10 eligible starts, exact audited staged-state hashes match across all four methods for every person. MuJoCo 4.2.0, usual tube body, true friction, dry sleeve. This is a development preflight; not a clinical validation.

| Method | Rings clear at native endpoint | Rings remained clear after release | Strict good <=10 N | Strict good <=15 N | Over 10 N | Median peak N | Max peak N |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Native script (0.1-s steps) | 10/10 | 10/10 | 8/10 | 9/10 | 2/10 | 3.570 | 76.146 |
| Bounded teacher (1-s actions) | 0/10 | 0/10 | 0/10 | 0/10 | 1/10 | 0.928 | 39.721 |
| Bounded fixed mean path | 5/10 | 5/10 | 0/10 | 4/10 | 5/10 | 9.037 | 44.678 |
| No motion, fingers open | 0/10 | 0/10 | 0/10 | 0/10 | 0/10 | 0.815 | 7.850 |

Native endpoint and strict retained-off counts happened to be identical at both force caps for every method. Endpoint = original controller returns before releasing the final held edge; strict retention = endpoint clear, **all ten subsequent 0.1 s release-hold ticks** still have zero true rings on the arm, and the peak including this extra hold satisfies the force cap. No release-hold increased the prior peak or changed a success classification. The grasp is explicitly opened (if held) and robot receives zero low-level joint command for one simulated second in all methods. If no edge was held, opening does not release the shoulder anchor. The model would never get the private ring-evaluation signal.

The measured force maxima are sums of cloth contact-force norms plus native robot-human contact force per **physics substep** (0.01 s) during sleeve removal and the extra hold. The native setup's `on_n`, `moved_n`, and `before_n` are its original sampled fields, not part of the removal scoring. The numbers are simulated contact metrics, not transferable physical-human safety limits.

Force failures are separate from geometry failures:
- Native Panda seed 421008: 76.146 N worst combined peak in the down phase (robot component peak 68.817 N, cloth component peak 7.850 N); **did remove** the sleeve, but fails 10 and 15 N. Native Baxter 421010 removed it at 10.131 N, so passes only 15 N.
- Bounded teacher on 421008 peaked 39.721 N (robot 32.663 N, cloth 7.850 N), also during down, and left all nine rings. Its other nine attempts were below 10 N **because little removal was achieved, not evidence of safer dressing**.
- Fixed path removed sleeves on 421004, 421010, 421011, 421013 and 421014; all five >10 N. Fixed Panda 421013 peaked 44.678 N (robot component peak 37.080 N, cloth peak 22.059 N; maxima need not occur together) and also failed 15 N. The other four removals passed 15 N. The five remaining attempts never acquired an edge under the shared grip rule.
- No-motion retained the shoulder anchor (three constraints) and no endpoint robot grab; all nine rings remained on all ten, despite 59 s of idle time and explicit terminal open/hold.

## Why this bounded bridge failed

The private per-decision trace shows **10/10 top-edge acquisitions**, zero rejected explicit close attempts in the teacher, but only **1/10** reached the cuff acquisition/pull phase. All ten ran out of 59 active one-second decisions before final explicit open/hold, leaving all nine rings on the arm. Median macro decisions in initial shoulder/down phase 47, final approach/reach 12, and pull 0. The one cuff acquisition (PR2 421007) happened at decision 53, leaving just six active commands before release. 184 of 590 active commands were saturated at the 6 cm Euclidean norm; median sum of per-decision net measured hand displacements was 1.573 m. The native script's median removal was 295.5 native control steps (~29.55 s), not 590. This bridge spends most of its budget approaching, taking the upper edge down, and reaching again.

**Do not over-attribute this to cadence alone.** The bridge uses fixed absolute 6 cm targets held for 1 s, and the original script's 0.1-s rest/tremor/moment loops are now sampled only at macro boundaries. The native model has different selected vertex/pinch/offset-aware grasp semantics from the common nearest-edge assisted grip. These are bundled changes. The benchmark establishes that this particular macro-translation of the native route is inadequate and a collision force failure also exists. It does not show that every 1-Hz action policy or every 6 cm action interface must fail.

A future separately approved bridge development card could convert the native path to a compact nonblocking macro state machine with dwell times as simulated seconds rather than scaling each native loop by ten, preserve explicit open/close and the same 6 cm Euclidean target cap, and verify native-vs-macro phase progress on a development set before any blinded model trial. No such revision was made or evaluated in this pass.

## Fairness / observation boundary

- Source: independently pinned public experimental branch `card-389-final` SHA `877ac6c085e1174367ea6588635ae42ce46c7f6e`, because main `59b84a7477ddfa3a5c22c2255a878f714c4f4add` **does not have the newer sleeve-off scene**. No merges/default changes.
- Ten seeds are the first ten sorted prior valid-start IDs from #390 practice log, not selected by score (421004, 421006–421014). Robot and arm use current #389's deterministic mapping; some historical #390 arm labels differ (e.g. 421007). Prior score history is not reproduced; these are already-used development people, with a freshly staged current scene. Native `Kept` staged once per person and restored qpos/qvel, control, time, model equality/mass arrays, mocap, RNG and relevant saved state. These audited hashes match exactly; no claims of every unlogged variable being bit-identical. Original setup puts on the sleeve, returns robot to start, person moves arm, shoulder anchor holds sleeve; all current starts eligible.
- Native script is the existing privileged geometry-aware script with its original loose-grip and `seems_on` stopping logic. The teacher bridge instead intercepts its direct control goals and finger requests; never passes selected vertices, and disables its ring-clear shortcut. Fixed and teacher employ the same disclosed **assisted grasp**: on an explicit closed command, nearest true edge within 8.5 cm of tip is coupled at three adjacent nodes, releasing the shoulder anchor only if acquisition succeeds. This is not a physical finger-contact grasp. No hidden mid-block snap or ring-clear stop; open only at explicit macro command. Zero-motion applies zero motor commands and never tries to grip.
- The assisted native IK layer still uses nullspace link-clearance (6 cm room/gain 4; human geometry with 2 cm localization error) from PPO's classical controller. It is disclosed and shared by the two moving bounded methods, not model input. A future no-eyes row is not truly devoid of geometry assistance; this limitation must remain explicit. Native script's direct grasp differs (5 cm offset-aware selected points, sometimes one-point pinch).
- Strict JSON action schema: only three-dimensional hand delta in cm and explicit finger state; **Euclidean** norm limited 6 cm. The target is fixed for all ten native ticks. Max commanded norm 6 cm up to floating-point tolerance; max measured excursion within any macro one-second block about 6.75 cm, so the action target cap is **not** a hard physical displacement guarantee.
- Two fixed world cameras at nominal cuff/arm area, no subject-specific auto-centering: [near-overhead start](camera_samples/decision-00-view0.jpg), [oblique start](camera_samples/decision-00-view1.jpg), [near-overhead pull approach](camera_samples/decision-20-view0.jpg), [oblique approach](camera_samples/decision-20-view1.jpg). Actual inspection: overhead shows cuff, arm, gripper clearly; Sawyer's links partly obscure the oblique at the start but sleeve/arm appear during later motion. Camera quality not validated across other robots; improve/revalidate second angle before a blinded comparison. See all 12 rendered synthetic JPEGs and [12 actual schema snapshots](camera_samples/envelopes.json), two envelope variants per time. No camera errors.
- Positive-list observation fields: task, decision clock, hand tip, last action, optional two camera JPEGs; optionally **robot gripper reaction vector** from grab equality constraints, explicitly not aggregate person force. No true person geometry, seed, rings, script orders, cloth target, or reward. Force field absent when off (not zero placeholder). The live sampled snapshots were all between held intervals so the optional force was zero in those saved frames; the unit test verifies nonzero force serialization but there is no live loaded-sensor validation here. No model saw any of these observations; private trace includes truth metrics for evaluation only.

## Reproduce

The exact plan is [PLAN.md](PLAN.md), frozen in local commit 159d3e6 before any physics; runner/bridge/tests frozen in 23d7915. SHA-256:
- plan: `8685b90925719885cd9f931d73fe3e780a2cb917ac3f8243a2b45356621fdee8`
- bridge: `8365f4f156d3f44fc28ae6020dcb788f81a93fc6437bfab0359434dc60d0d1ef`
- runner: `edf4f95794224b342619d54d09ada30a1919c3a240f1bd658302e38b40aa582f`
- tests: `cdeb8b97e553b553b9db4ad0209628ccaab6c327f266ad7eb72487b103ec2391`

On PR checkout, from the repository root, use the same isolated known source, **not** main:

```bash
ROOT="$(git rev-parse --show-toplevel)"
BASELINE=/tmp/card476-sleeve-pinned
git fetch --depth=1 origin 877ac6c085e1174367ea6588635ae42ce46c7f6e
git worktree add --detach "$BASELINE" 877ac6c085e1174367ea6588635ae42ce46c7f6e
python3.12 -m venv /tmp/card476-sleeve-env
PY=/tmp/card476-sleeve-env/bin/python
"$PY" -m pip install 'mujoco==4.2.0' 'numpy==2.3.5' 'Pillow==13.0.0' 'gymnasium==1.4.0' 'scipy==1.17.0'
cd "$ROOT/docs/experiments/2026-12-26-sleeve-off-476"
SLEEVE476_BASE="$BASELINE" "$PY" -m unittest -v test_bridge.py
MUJOCO_GL=egl "$PY" run.py --baseline "$BASELINE" --out /tmp/sleeve-new-rows.jsonl --samples /tmp/sleeve-new-views --workers 3
"$PY" score.py /tmp/sleeve-new-rows.jsonl --out /tmp/sleeve-new-summary.json
"$PY" diagnose.py /tmp/sleeve-new-rows.jsonl --out /tmp/sleeve-new-diagnosis.json
```

Actual environment: Python 3.12.16, MuJoCo/mujoco-core 4.2.0, NumPy 2.3.5, Pillow 13.0.0, Gymnasium 1.4.0, SciPy 1.17.0, PyOpenGL 4.0.0, GLFW 2.11.1; cloud x86_64 CPU, EGL renderer. Three workers, 354.34 s wall (not a real-time/model benchmark), 4/4 tests passed. No new trial or retry after the frozen matched 40. The validator checks source SHA, clean tracked source, frozen seed provenance, engine/body/true friction configuration, matched staged fingerprints, full per-substep sampled contact peaks, every macro action norm/target/1-second duration, every retention ring value and strict score. A failed start/error would be counted in the denominator, not silently replaced.

**Recount archived results without simulation**:
```bash
gzip -dc rows.jsonl.gz > /tmp/sleeve476-recount.jsonl
"$PY" score.py /tmp/sleeve476-recount.jsonl --out /tmp/sleeve476-recount-summary.json
"$PY" diagnose.py /tmp/sleeve476-recount.jsonl --out /tmp/sleeve476-recount-diagnosis.json
cmp summary.json /tmp/sleeve476-recount-summary.json
cmp diagnosis.json /tmp/sleeve476-recount-diagnosis.json
```

Artifacts: [all 40 complete rows (gzip)](rows.jsonl.gz), [row checksums](rows-sha256.txt), [paired summary](summary.json), [phase and grip diagnostics](diagnosis.json), [terminal output](run-output.txt), [camera/force envelopes](camera_samples/envelopes.json). The compressed raw rows round-trip byte-exact and the summary/diagnosis recount matches byte-for-byte. No real patient data, no paid tools/API, no models, no held-out/locked seeds, no merge.

Signed: Dot (OpenAI), cloud.
