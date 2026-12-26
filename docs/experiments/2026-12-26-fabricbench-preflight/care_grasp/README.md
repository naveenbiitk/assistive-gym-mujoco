# Native two-Stretch physical grasp feasibility (FabricBench #485)

This is a **negative preflight** for a physical grip in an actual Assistive Gym
caregiving scene, not a FabricBench solver reproduction. The external grasp
algorithm was not released in the available source. We reuse the sibling
physics lane's read-only GripMonitor, native deformable towel and full native
Stretch robots. Neither custom attachment is stock Stretch hardware. Neither
physical attempt got past initial geometry feasibility.

## Reproduction and configuration

- Native source: public assistive-gym-mujoco commit
  `bf9833666927a14460e495183449c11000d7a835` (card-403-smolvla snapshot;
  newer native towel source absent from the integration base).
- Development person seed 441000, already used in card #476, lower-leg towel,
  actual real body (`ASSISTIVE_BODY=real`), dry cloth friction option
  (`ASSISTIVE_FRICTION=true`), MuJoCo 4.2.0, physics 0.01 s, control 0.1 s.
  Way `ours|chin=0.06|wrong=0.02|sees=0.01`, unchanged.
- Native controller stages the towel sloping from the tray up to two wrist
  sites. This is a known prepositioned pickup, not autonomous acquisition.
  Native cloth: 104 vertices, one internal equality. Baseline is original
  wrist-flex equality assistance. Physical variants keep those two original
  equalities disabled from initial stage and never create a cloth attachment.
- Exact same initial cloth centers, tip positions and human geometry positions
  in both variants versus equality baseline (0 m maximum position offset).
- Baseline command and candidate run bundled together; both replays verified
  identical baseline result. Freeze plans before runs; do not reclassify the
  failed candidates or tune on this sample.

Run from this directory in an isolated environment, with the native
repository installed at the above commit and a sibling physics lane directory
containing `grip_monitor.py` (SHA256 verified by both scripts). The code
requires NumPy, Pillow, MuJoCo 4.2.0, and native dependencies. Example:

```bash
git clone https://github.com/naveenbiitk/assistive-gym-mujoco /tmp/native-care
git -C /tmp/native-care checkout --detach bf9833666927a14460e495183449c11000d7a835
python -m pip install -e /tmp/native-care 'mujoco==4.2.0' pillow
MONITOR="$(realpath ../physics)"
python care_grasp.py --baseline /tmp/native-care --monitor-dir "$MONITOR" --out-dir /tmp/care-v1-run
python replacement_grasp.py --baseline /tmp/native-care --monitor-dir "$MONITOR" --out-dir /tmp/care-v2-run
python test_evidence.py
```

The scripts check source version and clean tracked files and monitor SHA;
output must be new. EGL render uses simulation frames, black background,
shadows disabled, two views, not animation or extrapolated motions.
`attempt_v*/physical.frames.json` lists frame time and failed stage; raw
GIFs live outside git and have only two frames (initial and abort).
They are failure diagnostic clips, **not full-cycle videos**.

## Measured outcome

| Metric | Native equality-assisted (both repeats) | V1 added pads | V2 replaced fingers |
| --- | ---: | ---: | ---: |
| Strict full-task outcome | native pass at 10/15 N | fail before motion | fail before motion |
| Target retained coverage minimum/final | 100% / 100% | not tested | not tested |
| Combined cloth+robot person peak | 4.232571 N | unmeasured | unmeasured |
| Native robot-person / robot-bed peak | 0 / 0 N | unmeasured | unmeasured |
| Wrist attachment force peak | 5.941039 N (equality) | unmeasured | unmeasured |
| Native duration | 15.5 s | no transfer | no transfer |
| Custom tool unintended solid overlap | n/a | 16.125070 mm | 8.999866 mm |
| Initial limiting pair | n/a | pad 1 high vs robot 2 left fingertip | brace 0 vs robot 1 wrist-yaw |
| Closure / grip confirmation / release retention | ideal assisted / released | not attempted | not attempted |
| Actual accepted contact samples | baseline native monitor | 0 | 0 |

Unchanged 3 mm penetration gate rejects both modeled mounts. V1 attempted
one post-abort release/settle substep; it failed to emit a contact sample,
and the incidental secondary exception was not preserved by the V1 harness.
V2 did not step an invalid assembly, and explicitly logs any secondary
settle error. **The initialized zero peaks/coverage/slip in raw results are
not measured zeros**. See the table above and `measurement_summary.json` for
nulls, rather than treating those defaults as safe contact or failed fit.
No physical grasp, cloth transport, retention, or release forces have been
validated. Neither candidate can be called successful under the 10 or 15 N
gates, irrespective of apparent force defaults.

### Geometry and limits

V1 added 70 x 90 x 12 mm pads at 35 g each to the native grasp-center body;
500 N/m, 8 Ns/m finite slide actuators, 12 N individual actuator cap,
friction 1.2, open/closed offsets 22/13 mm. Real native robot collisions
were enabled with cloth and checked against each pad. V2 retained those
identical settings but removed original finger and fingertip collision
and visual geoms (not hidden in rendering). The native finger joints and
residual inertial masses remain as controller compatibility placeholders.
Each added 10 g moving finger strut supports the pad, and a colliding
22 g rail, 60 g brace, and 8 g joint connector form replacement hardware
on each wrist. V2 checks all custom geometry against both robots' stock
collision links, all custom parts including opposing tools, human, bed,
tray, floor. Mechanical interfaces alone are exempted from distance audit
as described in REVISION_PLAN. In V2 the 9 mm brace-vs-wrist-yaw collision
is not an exempted interface: fail. This is a design model requiring a
real mount redesign, not a validated mechanical gripper.

For a valid future assembly, the predeclared monitor requires >=0.1 N
on both physical pads for 20 native substeps; penetration <=3 mm; pad
resultant <=15 N; material slip <=25 mm; actual robot-person and interrobot
forces <=1 N; pad-other furniture <=0.5 N, native robot-bed <=5 N;
combined person forces reported at 10/15 N; native >=90% retained target,
zero head coverage, both pads released <=0.05 N for 20 substeps, and four
seconds retention. These later gates were unexercised by the two attempts,
and the contact/force callback path needs independent validation before a
future physical run. No real-world safety inference is warranted.

The next step is an independent mechanical CAD mounting/clearance design and
validating actual substep measurement callbacks before new physics trials,
not increasing the tolerated overlap or reintroducing a hidden attachment.

Signed: Dot (OpenAI), cloud.
