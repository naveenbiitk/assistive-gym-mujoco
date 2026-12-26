"""Reusable read-only native MuJoCo flex grasp observer for assistive task adapters.

Supply actual collision pad geom names, flex name, moving wrist/body frame and
local flex vertex IDs from the chosen target neighborhood. Call after each
native physics substep. This only measures/contact-gates: it does not create
an equality, mutate the model/state, command a robot, or establish safety.
"""
from dataclasses import dataclass
import numpy as np
import mujoco


@dataclass(frozen=True)
class GripSpec:
    pad_geoms: tuple[str,str]
    flex_name: str
    frame_body: str
    local_vertices: tuple[int,...]
    min_normal_n: float=.10
    contact_steps: int=20
    release_max_n: float=.05
    release_steps: int=20


class GripMonitor:
    def __init__(self,model: mujoco.MjModel,spec: GripSpec):
        self.model=model;self.spec=spec
        self.pads=tuple(int(model.geom(name).id) for name in spec.pad_geoms)
        if len(set(self.pads))!=2:
            raise ValueError("two distinct actual pad collision geoms required")
        self.flex=int(mujoco.mj_name2id(model,mujoco.mjtObj.mjOBJ_FLEX,spec.flex_name))
        if self.flex<0:
            raise ValueError("unknown target flex")
        self.body=int(model.body(spec.frame_body).id)
        adr=int(model.flex_vertadr[self.flex]);n=int(model.flex_vertnum[self.flex])
        ids=np.asarray(spec.local_vertices,dtype=int)
        if ids.ndim!=1 or len(ids)==0 or len(set(ids))!=len(ids) or np.any(ids<0) or np.any(ids>=n):
            raise ValueError("distinct valid local material vertices required")
        if spec.contact_steps<1 or spec.release_steps<1 or spec.min_normal_n<=0 or spec.release_max_n<0:
            raise ValueError("invalid contact confirmation settings")
        self.vertices=adr+ids
        self.by_geom={g:i for i,g in enumerate(self.pads)}
        self.reference=None;self.consecutive=0;self.max_consecutive=0;self.clear=0
        self.peak_resultant=np.zeros(2);self.peak_normal=np.zeros(2);self.peak_penetration=np.zeros(2)
        self.peak_tangent=np.zeros(2)
        self.steps=0;self.last=None

    def _relative(self,data):
        center=data.flexvert_xpos[self.vertices].mean(axis=0)
        return data.xmat[self.body].reshape(3,3).T@(center-data.xpos[self.body])

    def observe(self,data):
        """Only actual active contact constraints on these two pads and this flex."""
        if self.model.nq!=data.qpos.size or self.model.nv!=data.qvel.size:
            raise ValueError("model/data dimension mismatch")
        if not np.isfinite(data.qpos).all() or not np.isfinite(data.qvel).all():
            raise RuntimeError("nonfinite native state")
        normal=np.zeros(2);force=np.zeros(2);tangent=np.zeros(2);pen=np.zeros(2)
        count=np.zeros(2,dtype=int)
        for i in range(data.ncon):
            c=data.contact[i]
            if c.efc_address<0 or self.flex not in c.flex:
                continue
            for g in c.geom:
                j=self.by_geom.get(int(g))
                if j is None:continue
                f=np.zeros(6);mujoco.mj_contactForce(self.model,data,i,f)
                normal[j]+=abs(float(f[0]));force[j]+=float(np.linalg.norm(f[:3]))
                tangent[j]+=float(np.linalg.norm(f[1:3]));pen[j]=max(pen[j],max(0.,-float(c.dist)))
                count[j]+=1
        self.steps+=1
        self.consecutive=self.consecutive+1 if np.all(normal>=self.spec.min_normal_n) else 0
        self.max_consecutive=max(self.max_consecutive,self.consecutive)
        self.clear=self.clear+1 if np.all(force<=self.spec.release_max_n) else 0
        self.peak_resultant=np.maximum(self.peak_resultant,force)
        self.peak_normal=np.maximum(self.peak_normal,normal)
        self.peak_penetration=np.maximum(self.peak_penetration,pen)
        self.peak_tangent=np.maximum(self.peak_tangent,tangent)
        local=self._relative(data)
        self.last=dict(normal_n=normal,resultant_n=force,tangent_n=tangent,penetration_m=pen,active_contact_count=count,
                       local_target_m=local,bilateral_confirmed=self.consecutive>=self.spec.contact_steps,
                       force_released=self.clear>=self.spec.release_steps,
                       slip_m=None if self.reference is None else float(np.linalg.norm(local-self.reference)))
        return self.last

    def latch_reference(self):
        """Store real confirmed material position, not a hidden physical latch."""
        if self.last is None or not self.last["bilateral_confirmed"]:
            raise RuntimeError("cannot capture reference before sustained bilateral actual contact")
        self.reference=self.last["local_target_m"].copy()

    def reset_reference(self):
        self.reference=None
