"""Deterministic replay of the *recorded* exploratory model actions; no model call."""
import argparse
import base64
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from action_interface import VisionPilot, Action
from run import SOURCE_SHA, PEOPLE, WAY


def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--baseline",type=Path,required=True)
    a.add_argument("--record",type=Path,required=True)
    a.add_argument("--out",type=Path,required=True)
    p=a.parse_args()
    baseline=p.baseline.resolve()
    record=p.record.resolve()
    out=p.out.resolve()
    if subprocess.check_output(["git","-C",str(baseline),"rev-parse","HEAD"],text=True).strip()!=SOURCE_SHA:
        a.error("incorrect baseline")
    if subprocess.check_output(["git","-C",str(baseline),"status","--porcelain","--untracked-files=no"],text=True).strip():
        a.error("modified baseline tracked files")
    result=json.loads(record.read_text())
    seed=result["row"]["person"]
    if seed not in PEOPLE:
        a.error("outside development cohort")
    if out.exists():
        a.error("output must be new")
    trace=result["decision_trace"]
    hashes={line.split()[1]:line.split()[0] for line in (record.parent/"helper-observation-sha256.txt").read_text().splitlines()}
    if not trace or not trace[-1]["action"]["release"]:
        a.error("record must contain explicit final release")
    observed=[]
    def replay(raw):
        obs=json.loads(raw)
        n=len(observed)
        if n>=len(trace) or trace[n]["control_step"]!=obs["control_step"]:
            raise ValueError("replay decision cadence differs")
        prev=f"helper_observations/request-{n:03d}"
        camera_matches=[sha256(base64.b64decode(x)).hexdigest()==hashes[f"{prev}/camera{i}.jpg"]
                         for i,x in enumerate(obs["camera_jpeg_base64"])]
        observed.append(dict(decision=n,camera_exact=camera_matches,control_step=obs["control_step"]))
        return Action.from_json(json.dumps(trace[n]["action"])).to_json()
    sys.path.insert(0,str(baseline))
    os.chdir(baseline)
    import mujoco
    import assistive_mujoco
    from tools.towel import run as towel
    if mujoco.__version__!="4.2.0" or baseline not in Path(towel.__file__).parents or baseline not in Path(assistive_mujoco.__file__).parents:
        a.error("wrong source/engine")
    pilot=VisionPilot(replay,include_force=result["force_visible"])
    checked={}
    def watch(scene,_phase):
        if not checked:
            checked.update(cone=int(scene.sim.model.opt.cone),impratio=float(scene.sim.model.opt.impratio),
                           body=scene.human.size.shape,mattress=float(scene.way.mattress))
            if checked!=result["physics"]:
                raise RuntimeError("unexpected physics")
    try:
        row=towel.episode((seed,"lower legs",WAY),pilot=pilot,watch=watch)
    finally:
        pilot.close()
    keys=set(row)&set(result["row"])-{"seconds"}
    matching={k:row[k]==result["row"][k] for k in sorted(keys)}
    outcome=dict(row=row,physics=checked,camera_exact=observed,controller_invalid=pilot.invalid,
                 forced_release=pilot.forced_release,recorded_metrics_exact=matching,
                 all_game_fields_exact=set(row)==set(result["row"]) and all(matching.values()) and len(observed)==len(trace))
    with out.open("x") as f:
        json.dump(outcome,f,allow_nan=False,indent=2)
    print(json.dumps(outcome,allow_nan=False,indent=2))


if __name__=="__main__": main()
