"""Physical-unit action schema and trusted pilot adapters for card 476.

Untrusted controller is invoked with an observation JSON string only; no scene,
teacher labels, private force on person or seed are arguments. In-process Python
callbacks are deliberately not a security sandbox. A real external controller
should be accessed over a separately isolated IPC process; not enabled here.
"""
from dataclasses import dataclass
import base64
import io
import json
import math
from numbers import Real

MAX_STEPS = 420
COMMAND_NAMES = ("forward_cm_s", "side_offset_cm", "up_offset_cm")
BOUNDS = (30.0, 10.0, 10.0)


@dataclass(frozen=True)
class Action:
    """Two hand commands in world axes (+y forward, +x side, +z up)."""

    hands: tuple
    release: bool = False

    def __post_init__(self):
        if type(self.release) is not bool:
            raise ValueError("release must be boolean")
        if len(self.hands) != 2:
            raise ValueError("exactly two hands required")
        for hand in self.hands:
            if len(hand) != 3:
                raise ValueError("exactly three channels per hand")
            for v, cap in zip(hand, BOUNDS):
                if isinstance(v, bool) or not isinstance(v, Real) or not math.isfinite(v) or abs(v) > cap:
                    raise ValueError("nonfinite or out-of-range action")

    @classmethod
    def from_json(cls, raw):
        if not isinstance(raw, str) or len(raw) > 4096:
            raise ValueError("action must be a JSON string at most 4096 chars")
        def unique_pairs(pairs):
            result = {}
            for k, v in pairs:
                if k in result:
                    raise ValueError("duplicate key " + k)
                result[k] = v
            return result
        obj = json.loads(raw, object_pairs_hook=unique_pairs)
        if not isinstance(obj, dict) or set(obj) != {"hands", "release"}:
            raise ValueError("action keys: hands, release")
        if not isinstance(obj["hands"], list) or len(obj["hands"]) != 2:
            raise ValueError("hands must have two objects")
        for hand in obj["hands"]:
            if not isinstance(hand, dict) or set(hand) != set(COMMAND_NAMES):
                raise ValueError("invalid hand keys")
        return cls(tuple(tuple(hand[k] for k in COMMAND_NAMES) for hand in obj["hands"]), obj["release"])

    @classmethod
    def from_teacher(cls, order):
        """Privileged adapter only. Maps the hook's seven normalized values."""
        if len(order) != 7 or any(not math.isfinite(float(v)) or abs(float(v)) > 1.0 for v in order):
            raise ValueError("invalid normalized order")
        return cls(tuple(tuple(float(order[i+j]) * BOUNDS[j] for j in range(3)) for i in (0,3)), bool(order[6] > 0))

    def to_json(self):
        return json.dumps({"hands":[dict(zip(COMMAND_NAMES,h)) for h in self.hands], "release":self.release},
                          allow_nan=False, separators=(",",":"))

    def to_native(self):
        return [v/b for hand in self.hands for v,b in zip(hand, BOUNDS)] + [1.0 if self.release else -1.0]


def wait_or_release(release=False):
    return Action(((0.,0.,0.),(0.,0.,0.)), release)


def public_observation(scene, pictures, previous, control_step, include_force):
    """Serialize #403's two views plus proprioception (and optional grip force).

    No _feel() or physics mutation; grip measures the equality-constraint
    forces via the same calculation as native Forces.grip.
    """
    import numpy as np
    from PIL import Image
    frames = pictures.take()
    if len(frames) != 2:
        raise ValueError("exactly two camera images required")
    images = []
    for f in frames:
        if f.shape != (256,256,3) or f.dtype != np.uint8:
            raise ValueError("expected uint8 RGB camera")
        data = io.BytesIO()
        Image.fromarray(f).save(data, format="JPEG", quality=90)
        images.append(base64.b64encode(data.getvalue()).decode("ascii"))
    obs = {"task": "Lay the towel over the person's lower legs.",
           "control_step":int(control_step),
           "hand_tip_xyz_m":[[float(x) for x in b.tip()] for b in scene.bases],
           "last_action":json.loads(previous.to_json()),
           "camera_jpeg_base64":images}
    if include_force:
        d=scene.sim.data
        eq_type, ids, f=d.efc_type[:d.ne], d.efc_id[:d.ne], d.efc_force[:d.ne]
        obs["hand_pull_n"]=[float(np.linalg.norm(f[(eq_type==0)&(ids==e)])) for e in scene.grips]
    return json.dumps(obs, allow_nan=False, separators=(",",":"))


class TeacherBridge:
    """Exactly the privileged script labels, only through action JSON."""
    def __init__(self):
        self.n=0
        self.forced_release=False

    def __call__(self, scene, teacher_order):
        if self.n >= MAX_STEPS:
            self.forced_release=True
            return wait_or_release(True).to_native()
        self.n+=1
        return Action.from_json(Action.from_teacher(teacher_order).to_json()).to_native()

    def close(self):
        pass


class FixedPilot:
    """A fixed action sequence independent of all observations and seeds."""
    def __init__(self):
        self.n=0
        self.forced_release=False

    def __call__(self,_scene,_teacher_order):
        k=self.n
        self.n+=1
        if k<10:
            a=Action(((0.,-4.,5.),(0.,4.,5.)))
        elif k<105:
            a=Action(((10.,0.,0.),(10.,0.,0.)))
        elif k<120:
            a=Action(((0.,0.,-6.),(0.,0.,-6.)))
        else:
            a=wait_or_release(True)
        return Action.from_json(a.to_json()).to_native()

    def close(self):
        pass


class VisionPilot:
    """Trusted transport to a controller that sees only serialized observations.

    Calls every 10 native control ticks (1 s), repeats prior action between;
    force is explicitly selectable. Fails closed at max horizon or bad action.
    """
    def __init__(self,policy,include_force=False,pictures_factory=None):
        self.policy=policy
        self.include_force=include_force
        self.pictures_factory=pictures_factory
        self.pictures=None
        self.n=0
        self.decisions=0
        self.previous=wait_or_release()
        self.first_obs=None
        self.forced_release=False
        self.invalid=None

    def __call__(self,scene,_teacher_order):
        if self.n>=MAX_STEPS:
            self.forced_release=True
            return wait_or_release(True).to_native()
        if self.n%10==0:
            if self.pictures is None:
                if self.pictures_factory is None:
                    from tools.compare.vla import Pictures
                    self.pictures_factory=Pictures
                self.pictures=self.pictures_factory(scene)
            raw=public_observation(scene,self.pictures,self.previous,self.n,self.include_force)
            if self.first_obs is None:
                from hashlib import sha256
                o=json.loads(raw)
                self.first_obs={"keys":sorted(o),"image_bytes":[len(base64.b64decode(i)) for i in o["camera_jpeg_base64"]],
                    "image_sha256":[sha256(base64.b64decode(i)).hexdigest() for i in o["camera_jpeg_base64"]]}
            self.decisions+=1
            try:
                self.previous=Action.from_json(self.policy(raw))
            except (ValueError,TypeError,KeyError,OverflowError) as e:
                self.invalid=type(e).__name__ + ": " + str(e)
                self.previous=wait_or_release(True)
            # When invalid, release rather than execute an invalid command.
        self.n+=1
        return self.previous.to_native()

    def close(self):
        if self.pictures is not None:
            self.pictures.close()


def no_motion_policy(observation_json):
    obs=json.loads(observation_json)
    return wait_or_release(obs["control_step"]>=20).to_json()
