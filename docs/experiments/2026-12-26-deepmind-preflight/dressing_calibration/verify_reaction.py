"""Additional actuator-free force-balance diagnostic using known applied 0.5 N lateral load.

Not human-force ground truth and not a fit to the trials. Checks equality Jacobian projection.
"""
import json
import mujoco
import numpy as np
from replay import fixture, reaction, stable_step, DT, G


def run():
    sleeve,sim,holds,_,_=fixture('baseline',False)
    mass=sim.model.body_mass[sleeve.bodies].sum()
    out={}
    for label,applied in [('gravity_only',np.zeros(3)),('lateral_pull',np.array([0.,.5,0.]))]:
        sim.data.xfrc_applied[sleeve.bodies,:3]=applied[None,:]/len(sleeve.bodies)
        samples=[]
        for i in range(round(20/DT)):
            stable_step(sim)
            if i>=round(10/DT):
                samples.append(reaction(sim,holds,sleeve))
        expected=applied+np.array([0.,0.,-G*mass]); mean=np.asarray(samples).mean(axis=0)
        err=np.linalg.norm(mean-expected)/np.linalg.norm(expected)
        out[label]={'measured_mean_n':mean.tolist(),'expected_n':expected.tolist(),
                    'relative_vector_error':float(err),'pass':bool(err<=.02)}
    out['warnings']=int(sum(w.number for w in sim.data.warning))
    print(json.dumps(out,indent=2))
    if out['warnings'] or any(not out[k]['pass'] for k in ('gravity_only','lateral_pull')):
        raise SystemExit(1)

if __name__=='__main__':
    run()
