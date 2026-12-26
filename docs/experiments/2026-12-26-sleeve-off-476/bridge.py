"""One-second physical-unit sleeve-off bridge, card 476 (no model run)."""
from dataclasses import dataclass
from hashlib import sha256
import base64
import io
import json
import math
from numbers import Real
from contextlib import contextmanager
import numpy as np

MAX_DELTA_CM=6.0
TICKS=10
MAX_ACTIVE=59
REACH_M=0.085
ROOM_M=0.06
# Fixed cameras relative to the published nominal arm, not the actual subject.
VIEWS=((([0.24,-0.09,0.93]),1.20,90,-75),
       (([0.24,-0.09,0.93]),1.15,155,-20))


@dataclass(frozen=True)
class Action:
    delta_cm: tuple
    fingers: str

    def __post_init__(self):
        if len(self.delta_cm)!=3 or any(isinstance(v,bool) or not isinstance(v,Real) or not math.isfinite(v) for v in self.delta_cm):
            raise ValueError("delta_cm must contain three finite numbers")
        if math.hypot(*self.delta_cm)>MAX_DELTA_CM+1e-10:
            raise ValueError("Euclidean hand delta must be <=6cm")
        if self.fingers not in ("open","closed"):
            raise ValueError("fingers must be open or closed")

    @classmethod
    def from_json(cls,raw):
        if not isinstance(raw,str) or len(raw)>4096:
            raise ValueError("expected bounded JSON string")
        def unique(pairs):
            out={}
            for k,v in pairs:
                if k in out: raise ValueError("duplicate key")
                out[k]=v
            return out
        a=json.loads(raw,object_pairs_hook=unique)
        if not isinstance(a,dict) or set(a)!={"delta_cm","fingers"} or not isinstance(a["delta_cm"],list):
            raise ValueError("expected only delta_cm and fingers")
        return cls(tuple(a["delta_cm"]),a["fingers"])

    @classmethod
    def toward(cls,tip_m,goal_m,fingers):
        delta=(np.asarray(goal_m,dtype=float)-np.asarray(tip_m,dtype=float))*100
        if delta.shape!=(3,) or not np.isfinite(delta).all():
            raise ValueError("invalid teacher target")
        n=float(np.linalg.norm(delta))
        if n>MAX_DELTA_CM: delta*=MAX_DELTA_CM/n
        return cls(tuple(map(float,delta)),fingers)

    def to_json(self):
        return json.dumps({"delta_cm":self.delta_cm,"fingers":self.fingers},allow_nan=False,separators=(",",":"))

    def target(self,tip_m):
        return np.asarray(tip_m,dtype=float)+np.asarray(self.delta_cm)/100


def tip(u):
    return u.sim.data.site_xpos[u.ee_site].copy()


def grip_reaction(u,held):
    """Robot's reaction vector on its own grasp equality constraints, not skin force."""
    from tools.classic.hands import pull_on_hand
    ties=[u.sleeve.grab_eq[k] for k in held]
    return pull_on_hand(u.sim,ties,-1.0) if ties else np.zeros(3)


class Cameras:
    def __init__(self,u):
        import mujoco
        self.u,self.r,self.cams=u,mujoco.Renderer(u.sim.model,256,256),[]
        for look,dist,az,el in VIEWS:
            c=mujoco.MjvCamera()
            c.lookat[:],c.distance,c.azimuth,c.elevation=look,dist,az,el
            self.cams.append(c)

    def take(self):
        from PIL import Image
        out=[]
        for c in self.cams:
            self.r.update_scene(self.u.sim.data,c)
            arr=self.r.render().copy()
            if arr.shape!=(256,256,3) or arr.dtype!=np.uint8:
                raise ValueError("invalid camera frame")
            b=io.BytesIO()
            Image.fromarray(arr).save(b,format="JPEG",quality=90)
            out.append(b.getvalue())
        return out

    def close(self):
        self.r.close()


def observation(u,step,last_action,held,images=None,include_force=False):
    """Trusted positive-list envelope; no simulator internals or seed."""
    obs=dict(task="Take the sleeve off the person's left arm, then open the fingers.",
             decision_step=int(step),hand_tip_xyz_m=[float(x) for x in tip(u)],
             last_action=json.loads(last_action.to_json()))
    if images is not None:
        if len(images)!=2: raise ValueError("two images required")
        obs["camera_jpeg_base64"]=[base64.b64encode(x).decode("ascii") for x in images]
    if include_force:
        obs["gripper_reaction_force_n"]=[float(x) for x in grip_reaction(u,held)]
    return json.dumps(obs,allow_nan=False,separators=(",",":"))


class SharedGrasp:
    """Disclosed nearest-edge helper based on rl_off.Fingers; no ring clear."""
    def __init__(self,u):
        self.u,self.s=u,u.sleeve
        self.held=[]
        # Save actual methods before teacher interception.
        self.release=self.s.release
        self.hold=self.s.hold
        self.let_go=self.s.let_go

    def command(self,fingers):
        if fingers=="open":
            event={"type":"open","held_before":len(self.held)}
            if self.held:
                self.let_go()
                self.held=[]
            return event
        if self.held:
            return {"type":"stay_closed","held":len(self.held)}
        k=np.array(self.s.edge_points())
        p=self.s.positions()
        distances=np.linalg.norm(p[k]-tip(self.u),axis=1)
        j=int(np.argmin(distances)); v=int(k[j]); distance=float(distances[j])
        event={"type":"close","distance_m":distance,"edge":"top" if v<self.s.N_AROUND else "cuff","acquired":False}
        if not np.isfinite(distance):raise FloatingPointError("nonfinite grip distance")
        if distance<=REACH_M:
            n=self.s.N_AROUND
            first=0 if v<n else len(p)-n
            self.held=[first+(v-first+i)%n for i in (-1,0,1)]
            self.release()
            self.hold(self.held,tip(self.u))
            event.update(acquired=True,held=len(self.held))
        return event


class BudgetReached(Exception):
    pass


class Pilot:
    """Trusted target executor. A relative target is computed exactly once per second."""
    def __init__(self,u,t,go,*,snapshot_camera=None):
        from tools.sleeve_off import run as off
        self.u,self.t,self.go=u,t,go
        self.hand=SharedGrasp(u)
        self.native_toward=off.toward
        self.n=0
        self.trace=[]
        self.last_action=Action((0.,0.,0.),"open")
        self.snapshot_camera=snapshot_camera
        self.budget_reached=False

    def _audit_sensor(self):
        if self.snapshot_camera and self.n in (0,10,20,30,40,50):
            self.snapshot_camera(self)

    def apply(self,action,*,idle=False,requested_goal=None):
        if self.n>=MAX_ACTIVE:
            self.budget_reached=True
            raise BudgetReached
        a=Action.from_json(action.to_json())
        self._audit_sensor()
        start=tip(self.u)
        target=a.target(start)
        before=float(self.u.sim.data.time)
        event=self.hand.command(a.fingers)
        self.t.room,self.t.gain=ROOM_M,4.0
        self.t.slow=None
        travel=0.0
        for _ in range(TICKS):
            # Idle is real zero joint command, not IK or human-aware avoidance motion.
            control=np.zeros(self.u.action_robot_len,np.float32) if idle else self.native_toward(self.u,self.t,target)
            self.go(control)
            travel=max(travel,float(np.linalg.norm(tip(self.u)-start)))
        duration=float(self.u.sim.data.time-before)
        if abs(duration-1.0)>1e-6:
            raise RuntimeError(f"non-one-second action {duration}")
        self.trace.append(dict(decision=self.n,action=json.loads(a.to_json()),target_xyz_m=target.tolist(),
             initial_tip_xyz_m=start.tolist(),final_tip_xyz_m=tip(self.u).tolist(),
             requested_teacher_goal_xyz_m=None if requested_goal is None else np.asarray(requested_goal).tolist(),
             commanded_delta_cm=math.hypot(*a.delta_cm),actual_max_travel_m=travel,
             grip_event=event,seconds=duration,teacher_phase=str(getattr(self.t,"phase",""))))
        self.last_action=a
        self.n+=1

    def hold_after_release(self):
        """Last explicit open/zero decision then one second no robot motion."""
        a=Action.from_json(Action((0.,0.,0.),"open").to_json())
        self._audit_sensor()
        start=tip(self.u)
        before=float(self.u.sim.data.time)
        event=self.hand.command(a.fingers)
        self.t.phase="pull"
        for _ in range(TICKS):
            self.go(np.zeros(self.u.action_robot_len,np.float32))
        duration=float(self.u.sim.data.time-before)
        if abs(duration-1.)>1e-6:
            raise RuntimeError("wrong retention duration")
        self.trace.append(dict(decision=self.n,action=json.loads(a.to_json()),target_xyz_m=start.tolist(),
            initial_tip_xyz_m=start.tolist(),final_tip_xyz_m=tip(self.u).tolist(),
            commanded_delta_cm=0.,grip_event=event,seconds=duration,teacher_phase="retention"))
        self.n+=1


@contextmanager
def replaceattrs(obj,changes):
    sentinel=object()
    old={k:obj.__dict__.get(k,sentinel) for k in changes}
    for k,v in changes.items():setattr(obj,k,v)
    try:yield
    finally:
        for k,v in old.items():
            if v is sentinel: obj.__dict__.pop(k,None)
            else: setattr(obj,k,v)


def teacher_run(pilot,taking):
    """Use native path planner, but force all motions and finger requests through JSON.

    Native direct shoulder release is queued/no-op; actual shoulder anchor
    release occurs only within a successful shared close. No rings-based
    stop: script route done or fixed active budget.
    """
    from tools.sleeve_off import run as off
    native_walk=off.Walk
    desired="open"

    class MacroWalk(native_walk):
        def __init__(self,*a,**kw):
            super().__init__(*a,**kw)
            self.step=min(.06,self.step*10)

    def request_close(*_a,**_k):
        nonlocal desired
        desired="closed"

    def request_open(*_a,**_k):
        nonlocal desired
        desired="open"

    def go(goal):
        action=Action.toward(tip(pilot.u),goal,desired)
        pilot.apply(action,requested_goal=goal)

    with replaceattrs(off,dict(Walk=MacroWalk,toward=lambda _u,_t,goal:np.asarray(goal).copy(),
                                          seems_on=lambda _u:1)), \
         replaceattrs(pilot.u.sleeve,dict(release=lambda:None,hold=request_close,let_go=request_open)):
        try:
            off.undress(pilot.u,pilot.t,go,**taking)
            return "path_complete"
        except BudgetReached:
            return "budget"


def unit(v):
    a=np.asarray(v,float)
    return a/max(float(np.linalg.norm(a)),1e-9)


def fixed_run(pilot):
    """Fixed mean-person path from #390; only own robot tracking plus shared grasp."""
    from tools.classic.numbers import MEAN
    v=MEAN["sleeve off"]
    s,e,w=[np.array(v[k]) for k in ("shoulder","elbow","wrist")]
    along=unit(w-e)
    end=w+2*.043*along
    place=np.array(v["cuff"])
    away=np.array([0.,0.,.07])+.04*along
    over=np.array([0.,0.,.0495])
    base=pilot.u.robot_base_frame()[0]-end  # own robot base, not actual human
    side=unit([base[0],base[1],0.])
    out=end+away+np.array([0.,0.,.0582])
    path=[(end+away+over,"open"),(place+away+over,"open"),(place+away,"open"),
          (place+away,"closed"),(out,"closed"),(out+.32*unit(along+.7*side),"closed")]
    pilot.t.phase="reach"
    try:
        for i,(goal,fingers) in enumerate(path):
            if i>=3:pilot.t.phase="pull"
            # An explicit command at least once per waypoint; no hidden grasp.
            while True:
                pilot.apply(Action.toward(tip(pilot.u),goal,fingers))
                if np.linalg.norm(tip(pilot.u)-goal)<.02:
                    break
        return "path_complete"
    except BudgetReached:
        return "budget"


def idle_run(pilot):
    pilot.t.phase="pull"
    for _ in range(MAX_ACTIVE):
        pilot.apply(Action((0.,0.,0.),"open"),idle=True)
    return "planned_idle_horizon"
