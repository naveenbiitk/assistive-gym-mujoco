"""One corner of the sleeve's cloth drawn along an arm with the gown's integrator: force over what it should be (hub cards #518, #527, #511). Contact arm, and the repaired one at two physics steps. Needs tools/skin_contact/plain.py of branch card-520-three-tasks."""
import math,mujoco,numpy as np
from assistive_mujoco.core import contact
from tools.skin_contact import plain,skin,spots
from tools.gown_final import shared
B=skin.BODIES['arm']
def corner(kind,tilt,n,speed,T,step):
    c=plain.CLOTHS['sleeve']; mid,turn=2*c['across'],np.zeros(4); mujoco.mju_quatZ2Vec(turn,np.array([0.,1.,0.])); ARM,DEPTH=.05,.005
    start=lambda x,y:(x*math.cos(tilt),y-mid,ARM+c['radius']-DEPTH+x*math.sin(tilt)+abs(y-mid)*math.tan(.35))
    def setc(m,k):
        contact.apply(m); m.opt.timestep=step; m.opt.integrator=mujoco.mjtIntegrator.mjINT_DISCRETE; skin.like_skin(m,*B,T)
    old,plain.set_contact=plain.set_contact,setc
    try: p=plain.Piece('sleeve',2,4,n,'arm',start,(mujoco.mjtGeom.mjGEOM_CAPSULE,[ARM,3.,0],[0,0,0],turn),.5/n)
    finally: plain.set_contact=old
    m,d=p.m,p.d; m.opt.timestep=step; m.opt.integrator=mujoco.mjtIntegrator.mjINT_DISCRETE; m.opt.gravity[:]=0; m.dof_armature[:]=1e4
    known=spots.points(m,*B[:2]); q=d.qpos.copy(); F=[]; dt=m.opt.timestep
    if kind=='shared': mujoco.set_mjcb_control(lambda mm,dd: shared.share(mm,d,known))
    try:
        for i in range(round(.3/dt)):
            d.qpos[:],d.qvel[:]=q,0; d.qpos[1::3]+=speed*(i+1)*dt; d.qvel[1::3]=speed; mujoco.mj_step(m,d)
            k=np.flatnonzero(d.contact.efc_address[:d.ncon]>=0); F.append((len(k),d.efc_force[d.contact.efc_address[k]].sum()))
    finally: mujoco.set_mjcb_control(None)
    a=np.array(F)[-10:].mean(0); return a[0],a[1]/DEPTH/known[3][p.grid[0,p.ny//2]]
for tilt in (.2,.9):
  for n in (1,2):
    for v in (0.,.05,.2):
        print('tilt %.1f mesh %d %.2f m/s'%(tilt,n,v),' | '.join('%s %.0f: %.2f'%(name,*corner(k,tilt,n,v,T,s)) for name,k,T,s in (('arm .005',"arm",None,.005),('arm .0025',"arm",None,.0025),('shared .0025',"shared",.005,.0025),('shared .005',"shared",.01,.005))),flush=True)
