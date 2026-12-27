"""Card 499: every control step in which the robot presses the person: what the rule asks, what the joints are told, what link and arm do, how hard the motors push, what else the link touches.

    python tools/dressing_path/trace_presses.py OUTDIR usual|real WORKERS JOBS.json      # jobs as in limits_run.py; one pickle a run: (job, row, [step, ...])

Only for looking: rougher than the rest. ``pairs`` has for every contact the force (N), the real direction ``n``, the direction ``nt`` the robot is told, their cosine, and in mm a step what was wanted and what link and
person did along ``n``.
"""
import os,sys,json,pickle,multiprocessing as mp
GYM=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0,GYM)
S={}
def install():
    import numpy as np, mujoco
    from tools.dressing_path import damper
    from assistive_mujoco.envs.dressing import DressingEnv
    if hasattr(damper,'_t'): return
    old=damper._t=damper.damped; st=DressingEnv.step
    def damped(u,act,J,*a,**k):
        x=old(u,act,J,*a,**k); S['asked']=(np.array(act,float),np.array(x,float),x is not act); return x
    damper.damped=damped
    def contacts(u):
        m,d=u.sim.model,u.sim.data; out=[]; f=np.zeros(6); R=set(map(int,u.robot_geoms)); H=set(map(int,u.human_geoms))
        for i in range(d.ncon):
            c=d.contact[i]; g,h=int(c.geom[0]),int(c.geom[1])
            if g not in R and h not in R: continue
            if g in R: sg=-1
            else: g,h,sg=h,g,1
            mujoco.mj_contactForce(m,d,i,f)
            if abs(f[0])<.3: continue
            out.append((g,h,h in H,float(f[0]),sg*c.frame[:3].copy(),c.pos.copy(),float(c.dist)))   # normal points from other to robot link
        return out
    def step(u,action):
        m,d=u.sim.model,u.sim.data; dof=np.asarray(u.robot_dofadr); a=S.pop('asked',None)
        C=contacts(u); f0=float(u.robot_force_newtons); q0=d.qpos.copy(); cloth0=float(u.cloth_force_newtons); 
        rec=None
        if f0>3 or any(c[2] for c in C):
            w=u.__dict__.get('told_wrong'); w=np.zeros(3) if w is None else np.asarray(w).reshape(-1)[:3]
            rec=dict(it=u.iteration,f=f0,cloth=cloth0,act=np.asarray(action,float),rule=a,pairs=[],wrong=w)
            sc=u.ACTION_REPEAT*u.ACTION_SCALE*u.action_scale()
            nm=lambda g:m.body(m.geom_bodyid[g]).name.split('/')[-1]
            j=m.dof_jntid[dof]; q=q0[m.jnt_qposadr[j]]; lo,hi=m.jnt_range[j].T
            rec.update(q=q,lo=lo,hi=hi,servo=d.qfrc_constraint[dof].copy(),lim=m.dof_frictionloss[dof].copy())
            ne,nf=d.ne,d.nf; ids=d.efc_id[ne:ne+nf]; fr=np.zeros(m.nv); fr[ids]=d.efc_force[ne:ne+nf]; rec['motor']=fr[dof]
            for g,h,hu,fn,n,pos,dist in C:
                Jr=np.zeros((3,m.nv)); mujoco.mj_jac(m,d,Jr,None,pos,m.geom_bodyid[g]); Jh=np.zeros((3,m.nv)); mujoco.mj_jac(m,d,Jh,None,pos,m.geom_bodyid[h])
                seg=np.zeros(6)
                d.geom_xpos[h]+=w; z=mujoco.mj_geomDistance(m,d,g,h,.1,seg); d.geom_xpos[h]-=w
                nt=(seg[:3]-seg[3:])/z if hu and abs(z)>1e-6 and z<.1 else np.zeros(3)
                rec['pairs'].append(dict(link=nm(g),part=nm(h),human=hu,f=fn,n=n,told=z,nt=nt,cos=float(n@nt),Jn=n@Jr[:,dof]*sc,Jr=Jr,Jh=Jh,pos=pos))
        r=st(u,action)
        if rec:
            q1=d.qpos.copy(); dv=np.zeros(m.nv); mujoco.mj_differentiatePos(m,dv,1.0,q0,q1)
            rec.update(dq=dv[dof],f1=float(u.robot_force_newtons),want=rec['act']*sc)
            for p in rec['pairs']:
                Jr,Jh=p.pop('Jr'),p.pop('Jh'); p['link_v']=1000*float(p['n']@Jr@dv); p['part_v']=1000*float(p['n']@Jh@dv); p['want_v']=1000*.33*float(p['Jn']@rec['act'])
            fr=np.zeros(m.nv); ne,nf=d.ne,d.nf; fr[d.efc_id[ne:ne+nf]]=d.efc_force[ne:ne+nf]; rec['motor1']=fr[dof]
            S['T'].append(rec)
        return r
    DressingEnv.step=step
def f(j):
    from tools.dressing_path import limits_run as L
    install(); S['T']=[]; r=L.one(j); return j,r,S['T']
if __name__=='__main__':
    out,size,w,jobs=sys.argv[1:5]; os.makedirs(out,exist_ok=True); out=os.path.abspath(out); J=json.load(open(jobs)); os.chdir(GYM)
    os.environ.update(ASSISTIVE_FRICTION='true',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',ASSISTIVE_STEP='0.005',ASSISTIVE_SIZES=size,ASSISTIVE_LIMITS='',ASSISTIVE_ARM=os.environ.get('TRACE_ARM',''),ASSISTIVE_GIVES='',ASSISTIVE_WRONG='',ASSISTIVE_SCENE='')
    os.environ.pop('ASSISTIVE_BODY',None)
    if size=='real': os.environ.update(ASSISTIVE_BODY='real',ASSISTIVE_CHEST='measured')
    nm=lambda j:'_'.join(str(x).replace('/','-').replace(' ','_').replace('|','-') for x in j)[:150]+'.pkl'
    J=[j for j in J if not os.path.exists(os.path.join(out,nm(j)))]
    with mp.get_context('spawn').Pool(int(w),maxtasksperchild=8) as pool:
        for j,r,T in pool.imap_unordered(f,J):
            pickle.dump((j,r,T),open(os.path.join(out,nm(j)),'wb')); print(j,r['robot_n'],r.get('pair'),r['good'],r['up'],r['seconds'],flush=True)
