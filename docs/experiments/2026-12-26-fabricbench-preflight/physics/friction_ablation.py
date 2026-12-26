"""One preregistered center replay comparing normal+friction vs normal-only."""
import json
from pathlib import Path
import math
import numpy as np
import mujoco
import fixture as f

def one(mode):
    original_build,original_contacts=f.build,f.contacts
    dims=set()
    peak_tangent=np.zeros(4)
    integrated_tangent=np.zeros(4)
    stage_contact_steps=0
    # The experiment keeps count and forces per native step without altering
    # the frozen simulation's state or controller.
    def build(p,placement,variant):
        m,d,groups=original_build(p,placement,variant)
        if mode=="frictionless":
            for i in range(2):
                for side in ("lo","hi"):
                    g=int(m.geom(f"pad_{side}{i}").id)
                    m.geom_priority[g]=1
                    m.geom_condim[g]=1
                    m.geom_friction[g,:]=0.
            mujoco.mj_forward(m,d)
        return m,d,groups

    def read(m,d):
        nonlocal stage_contact_steps
        normal,mag,pen,tab,ct,cf,pp=original_contacts(m,d)
        step_tangent=np.zeros(4)
        names=["pad_lo0","pad_hi0","pad_lo1","pad_hi1"]
        gmap={int(m.geom(name).id):i for i,name in enumerate(names)}
        for i in range(d.ncon):
            c=d.contact[i]
            if c.efc_address<0 or max(c.flex)<0:
                continue
            for g in c.geom:
                if g in gmap:
                    v=np.zeros(6);mujoco.mj_contactForce(m,d,i,v)
                    step_tangent[gmap[g]]+=float(np.linalg.norm(v[1:3]))
                    dims.add(int(c.dim))
        if (normal>0).any():
            stage_contact_steps+=1
        peak_tangent[:]=np.maximum(peak_tangent,step_tangent)
        integrated_tangent[:]+=f.DT*step_tangent
        return normal,mag,pen,tab,ct,cf,pp
    f.build,f.contacts=build,read
    try:
        r=f.trial("v3",("MECH_CENTER",0.,0.,0.),"pinch")
    finally:
        f.build,f.contacts=original_build,original_contacts
    r.update(variant=mode,observed_active_pad_flex_contact_dimensions=sorted(dims),
             peak_pad_tangential_force_n=peak_tangent.tolist(),integrated_pad_tangential_load_ns=integrated_tangent.tolist(),
             steps_with_pad_flex_contact=stage_contact_steps)
    if mode=="frictionless" and dims-{1}:
        r.update(intervention_valid=False,intervention_error="non-normal-only pad contact observed")
    else:
        r["intervention_valid"]=bool(dims and (mode!="frictionless" or np.max(peak_tangent)<1e-10))
    return r

def main():
    f.verify_freeze("v3")
    path=Path("friction_ablation.json")
    if path.exists():
        raise FileExistsError(path)
    rows=[]
    for mode in ("standard","frictionless"):
        try:
            rows.append(one(mode))
        except Exception as e:
            rows.append(dict(variant=mode,error=repr(e),passed=False,numerical_valid=False,intervention_valid=False))
        path.write_text(json.dumps(dict(expected_attempts=2,rows=rows),indent=2)+"\n")
        print(json.dumps({k:v for k,v in rows[-1].items() if k not in ("stage_summary",)},indent=2),flush=True)
if __name__=="__main__":
    main()
