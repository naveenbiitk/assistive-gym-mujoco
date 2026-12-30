"""Blinded-controller file IPC for one explicit development episode.

This is a transport, not a model. A separate helper is given only the exchange
directory; must not inspect simulator, source, hidden metrics or other files.
No model endpoint, API key or billing. A timeout or malformed action is a
failed episode, even if the resulting native release happens to cover cloth.
"""
import argparse
import base64
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from action_interface import Action, VisionPilot
from run import SOURCE_SHA, PEOPLE, WAY


PUBLIC_INSTRUCTIONS="""Task: place the towel over the person's lower legs. Two
native Stretch robots already hold the towel. Use only the two cameras (0:
overhead, 1: oblique), the two current hand tip positions in metres, prior
action, clock, and optional hand pull (N). Do not access the simulator, source,
other files, hidden scores/teacher labels, or seed. No hardware calls or API.

Output exactly one JSON object in the current request directory as action.json
(write temporary file and rename atomically).
{"hands":[{"forward_cm_s":0,"side_offset_cm":0,"up_offset_cm":0},
          {"forward_cm_s":0,"side_offset_cm":0,"up_offset_cm":0}],
 "release":false}

Hand 0 and hand 1 match the two hand positions listed in observation.json.
Forward +y (toward the person's head) or negative back, range +-30 cm/s.
Side offset +x or -x, and up offset +z or -z, each +-10 cm. Offsets are
relative motion targets recomputed at each native 0.1-second tick, not
absolute positions or distances guaranteed to be reached. The same action is
held for ten such ticks (1 simulated second) per decision. Zero means hold
current hand tips. release=true opens both pre-attached grips immediately
and ends the controller. Aim for coverage of the lower legs, avoid pulling
the towel over the person's head and excessive pressure; native safety and
coverage evaluation happens after release. There is no score feedback.
Request folders are generated one at a time; READY marks a complete request.
"""


class FilePolicy:
    def __init__(self,exchange,decision_timeout=120.,total_timeout=600.,max_decisions=20):
        self.exchange=Path(exchange)
        self.exchange.mkdir(mode=0o700,parents=False,exist_ok=False)
        (self.exchange/"INSTRUCTIONS.txt").write_text(PUBLIC_INSTRUCTIONS)
        self.t0=time.monotonic()
        self.decision_timeout=decision_timeout
        self.total_timeout=total_timeout
        self.max_decisions=max_decisions
        self.n=0
        self.trace=[]

    def __call__(self,raw):
        if self.n>=self.max_decisions or time.monotonic()-self.t0>=self.total_timeout:
            raise ValueError("interactive policy decision or wall-time budget exceeded")
        obs=json.loads(raw)
        request=self.exchange/f"request-{self.n:03d}"
        request.mkdir(mode=0o700)
        images=obs.pop("camera_jpeg_base64")
        obs["camera_files"]=[]
        for k,image in enumerate(images):
            name=f"camera{k}.jpg"
            (request/name).write_bytes(base64.b64decode(image,validate=True))
            obs["camera_files"].append(name)
        (request/"observation.json").write_text(json.dumps(obs,indent=2,allow_nan=False))
        (request/"READY").touch()
        t=time.monotonic()
        print("REQUEST",request,flush=True)
        response=request/"action.json"
        while not response.is_file():
            if time.monotonic()-t>=self.decision_timeout or time.monotonic()-self.t0>=self.total_timeout:
                raise ValueError("interactive policy response timed out")
            time.sleep(0.15)
        if response.is_symlink() or response.stat().st_size>4096:
            raise ValueError("invalid interactive response file")
        answer=response.read_text()
        a=Action.from_json(answer)
        self.trace.append(dict(decision=self.n,control_step=obs["control_step"],wall_response_s=round(time.monotonic()-t,3),
                               observation_keys=sorted(obs),action=json.loads(a.to_json())))
        self.n+=1
        return a.to_json()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline",required=True,type=Path)
    p.add_argument("--exchange",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    p.add_argument("--seed",type=int,choices=PEOPLE,default=PEOPLE[0])
    p.add_argument("--force",action="store_true")
    p.add_argument("--decision-timeout",type=float,default=120.)
    p.add_argument("--total-timeout",type=float,default=600.)
    p.add_argument("--max-decisions",type=int,default=20)
    args=p.parse_args()
    if not (0<args.decision_timeout<=300 and 0<args.total_timeout<=1800 and 1<=args.max_decisions<=42):
        p.error("timeouts/decision budget must be positive and bounded")
    baseline,exchange,out=args.baseline.resolve(),args.exchange.resolve(),args.out.resolve()
    if subprocess.check_output(["git","-C",str(baseline),"rev-parse","HEAD"],text=True).strip()!=SOURCE_SHA:
        p.error("incorrect baseline")
    if subprocess.check_output(["git","-C",str(baseline),"status","--porcelain","--untracked-files=no"],text=True).strip():
        p.error("baseline tracked files modified")
    if exchange.exists() or out.exists():
        p.error("exchange and output must be new")
    if exchange==out or exchange in out.parents:
        p.error("private evaluation output must not be inside exchange")
    sys.path.insert(0,str(baseline))
    os.chdir(baseline)
    import mujoco
    import assistive_mujoco
    from tools.towel import run as towel
    if mujoco.__version__!="4.2.0" or baseline not in Path(towel.__file__).parents or baseline not in Path(assistive_mujoco.__file__).parents:
        p.error("wrong source/engine")
    policy=FilePolicy(exchange,args.decision_timeout,args.total_timeout,args.max_decisions)
    pilot=VisionPilot(policy,include_force=args.force)
    checked={}
    def watch(scene,_phase):
        if not checked:
            m=scene.sim.model
            checked.update(cone=int(m.opt.cone),impratio=float(m.opt.impratio),body=scene.human.size.shape,mattress=float(scene.way.mattress))
            if checked!={"cone":1,"impratio":100.0,"body":"real","mattress":1.0}:
                raise RuntimeError("unexpected physics")
    start=time.monotonic()
    try:
        row=towel.episode((args.seed,"lower legs",WAY),watch=watch,pilot=pilot)
    finally:
        pilot.close()
    result=dict(row=row,physics=checked,controller_invalid=pilot.invalid,forced_release=pilot.forced_release,force_visible=args.force,
                decision_trace=policy.trace,total_wall_s=round(time.monotonic()-start,3))
    for cap in (10,15):
        try:
            result[f"native_good_{cap}"]=bool(towel.good(row,force=cap))
        except (TypeError,ValueError,KeyError):
            result[f"native_good_{cap}"]=False
        result[f"valid_controller_good_{cap}"]=bool(result[f"native_good_{cap}"] and not pilot.invalid and not pilot.forced_release)
    with out.open("x") as f:
        json.dump(result,f,allow_nan=False,indent=2)
    (exchange/"FINISHED").touch() # no metrics, just tells the helper to stop
    print("FINISHED",out,flush=True)


if __name__=="__main__":main()
