"""No-touch control: how much of the person the blanket uncovers by itself, over 60 s after the drape."""
import sys, os
os.environ['OMP_NUM_THREADS']='1'
sys.path[:0]=['tools/blanket_benchmark','.']
import numpy as np, csv, time
from concurrent.futures import ProcessPoolExecutor
CF=(('fine',None),) if len(sys.argv)>3 else (('coarse',None),('coarse',1.5))
def one(j):
    cloth,seed,fr=j
    import one_arm_path as P
    e=P.env_of(cloth); e.reset(seed=seed); m=e.sim.model; a=np.zeros(e.action_robot_len); out=[]; prev=e.vertices().copy(); c0=e.initially_covered.copy()
    if fr is not None: m.geom_friction[:,0]=np.where(np.isin(np.arange(m.ngeom),list(e.human_geoms)+list(e.furniture_geoms)),fr,m.geom_friction[:,0]); m.flex_friction[e.flex_id,0]=fr
    for t in range(0,61,5):
        cov=e.covered(); o=e.other_initial; lost=e.point_parts[o&~cov]; v=e.vertices().copy()
        out.append((cloth,seed,fr,t,round(float((o&~cov).sum()/o.sum()),3),round(float(np.linalg.norm(v-prev,axis=1).max()),3),round(float(np.linalg.norm(v-prev,axis=1).mean()),4),int((e.target_initial&~cov).sum()),' '.join('%s:%d'%(k,n) for k,n in zip(*np.unique(lost,return_counts=True))))); prev=v
        if t<60:
            for _ in range(50): e.take_step(a)
    return out
if __name__=='__main__':
    jobs=[(c,s,f) for c,f in CF for s in range(4000,4020)]
    with ProcessPoolExecutor(int(sys.argv[1])) as ex, open(sys.argv[2],'w') as f:
        w=csv.writer(f); w.writerow('cloth seed friction t rest_lost max_move mean_move target_lost parts'.split()); R=[]
        for r in ex.map(one,jobs): w.writerows(r); f.flush(); R+=r
    for c,fr in CF:
        print(c,'friction',fr); 
        for t in range(0,61,10):
            v=[r for r in R if r[0]==c and r[2]==fr and r[3]==t]; print('  %2d s: rest lost mean %.3f, scenes above 0.10: %d of %d, mean move in 5 s %.1f cm'%(t,np.mean([r[4] for r in v]),sum(r[4]>.1 for r in v),len(v),100*np.mean([r[6] for r in v])))
