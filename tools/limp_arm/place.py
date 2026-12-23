"""Where should the two arms stand, and in which posture? Kinematics only, along recorded paths of the ideal hands."""
import sys,time; sys.path.insert(0,'/home/claude/assistive-gym-mujoco')
from tools.limp_arm.robots import *; from tools.limp_arm.scene import *
from multiprocessing import Pool
class Dry(Scene):
    def __init__(s,who,arms,which): s.arms,s.which=arms,which; super().__init__(who,cloth=False)
    def tools(s,spec):
        w=s.arms; s.cup=slim.cup(float(spec.geom('human/left_hand').size[0]))
        for g in spec.geoms:
            if g.type==mujoco.mjtGeom.mjGEOM_PLANE: g.conaffinity|=TOOL_BIT
        if s.which=='a':
            s.r=Robot('a',w['base_a'],w['rest_a'],16,32,w['track_a'],0); t=s.r.build(spec,[0,0,w['long']],SLIM_ON_FLANGE); t.add_geom(name='tube', type=mujoco.mjtGeom.mjGEOM_CAPSULE, fromto=[0,-0.1,0,0,-w['long'],0], size=[0.018,0,0], mass=0.4, contype=8|16, conaffinity=32, gap=MARGIN)
        else:
            s.r=Robot('b',w['base_b'],w['rest_b'],32,16,w['track_b'],1); c=s.r.build(spec,[0,0,w['stem']],clamp_on_flange(w['lean'])); up=stem_way(w['lean'])
            c.add_geom(name='clamp_stem', type=mujoco.mjtGeom.mjGEOM_CAPSULE, fromto=[*(0.05*up),*(w['stem']*up)], size=[0.014,0,0], mass=0.35, contype=8|32, conaffinity=16, gap=MARGIN)
        for g in s.r.__dict__.get('x',[]): pass
    def bind_tools(s):
        s.r.bind(s.m); s.r.links|=np.array([s.m.geom(g).name.startswith(('clamp','tube')) for g in range(s.m.ngeom)]+[False])
def walk(s,P,which,stride=3,q0=None):
    m,d,r=s.m,s.d,s.r; k=14 if which=='a' else 26-0
    # layout: 0 t,1 holds,2:12 arm q,12:15 x,15:24 X,24:27 cx,27:36 cR,36:39 pull,39 jaw
    a=12 if which=='a' else 24
    miss=turn=0.0; room=9.0; lim=9.0; tq=0.0; path=[]
    sel=P[::stride]
    d.qpos[r.adr]=r.rest if q0 is None else q0
    def tick(row,n):
        nonlocal room
        d.qpos[s.adr]=row[2:12]; x,R=row[a:a+3],row[a+3:a+12].reshape(3,3)
        d.qpos[r.cadr]=r.stand(x-(s.arms['long']+0.126)*R[:,1] if which=='a' else x+R@stem_way(s.arms['lean'])*(s.arms['stem']+0.126))
        for _ in range(n):
            mujoco.mj_kinematics(m,d); mujoco.mj_comPos(m,d); mujoco.mj_collision(m,d)
            e=r.follow(m,d,x,R,2.0*r.clear(m,d,0.07),0.5,0.35)
        return e
    tick(sel[0],60)
    E=[]
    for row in sel:
        e=tick(row,6); E.append((e[0],e[1],r.room,float(np.min(1-np.abs(d.qpos[r.adr])/LIMIT)),
              float(np.max(np.abs(r.jacobian(m,d)[:3].T@row[36:39])/TORQUE)) if which=='a' else 0.0)); path.append(d.qpos[r.adr].copy())
    return np.array(E),np.array(path)
def score(E):
    ok=(E[:,0]<0.01)&(E[:,1]<0.12)&(E[:,2]>0.01)
    return ok.mean()+0.3*np.minimum(E[:,2],0.05).min()/0.05*0.2+0.15*min(E[:,3].min(),0.12)/0.12-0.1*max(0,E[:,4].max()-0.7)
SEEDS=[(a,b,0,c,0,d,0) for a in (0,1.2,-1.2) for b,c,d in ((0.6,-1.6,0.8),(0.2,-1.9,1.0),(-0.6,1.6,-0.8),(1.0,-1.2,0.6))]
def test(job):
    which,arms,people,stride=job
    try:
        D=np.load(PATHS); tot=[]; det=[]
        for p in people:
            s=Dry(draw(int(p)),arms,which); E,_=walk(s,D[p],which,stride); tot.append(score(E)); det.append((round(float(((E[:,0]<0.01)&(E[:,1]<0.12)&(E[:,2]>0.01)).mean()),2),round(float(E[:,0].max()),3),round(float(E[:,1].max()),2),round(float(E[:,2].min()),3),round(float(E[:,3].min()),2),round(float(E[:,4].max()),2)))
        return float(np.mean(tot)+0.5*np.min(tot)),arms,det
    except Exception as e: return -9.0,arms,repr(e)
STR=12
PATHS='/home/claude/w/paths.npz'
def cand(which,rng,c=None,sc=1.0):
    A=dict(ARMS)
    if which=='a':
        A['long']=float(rng.choice([0.36,0.38])) if c is None else c['long']
        if c is None: A['base_a']=(0.6,rng.uniform(-1.6,-0.7),rng.uniform(0.1,0.8)); off=rng.uniform(-0.5,0.7); A['track_a']=(off,0.0,1.1); A['rest_a']=SEEDS[rng.integers(len(SEEDS))]
        else: A['base_a']=tuple(np.array(c['base_a'])+rng.normal(0,0.08*sc,3)); A['rest_a']=tuple(np.array(c['rest_a'])+rng.normal(0,0.3*sc,7)); A['base_a']=(0.6,)+A['base_a'][1:]; A['track_a']=(c['track_a'][0]+rng.normal(0,0.1*sc),float(np.clip(c['track_a'][1]+rng.normal(0,0.08*sc),0.0,0.4)),float(np.clip(c['track_a'][2]+rng.normal(0,0.08*sc),0.8,1.3)))
    else:
        if c is None: A['base_b']=(rng.uniform(0.6,1.2),rng.uniform(-0.1,0.8),rng.uniform(0.3,1.3)); A['rest_b']=SEEDS[rng.integers(len(SEEDS))]; A['lean']=(rng.uniform(-0.2,1.2),rng.uniform(-0.3,0.8)); A['stem']=float(rng.uniform(0.2,0.36)); A['base_b']=(rng.uniform(0.85,1.2),0.05,rng.uniform(0.3,1.2)); A['track_b']=(rng.uniform(-0.6,0.8),-0.45,0.4)
        else: A['base_b']=tuple(np.maximum(np.array(c['base_b'])+rng.normal(0,0.08*sc,3),[0.85,-0.15,0.2])); A['rest_b']=tuple(np.array(c['rest_b'])+rng.normal(0,0.3*sc,7)); A['lean']=tuple(np.clip(np.array(c['lean'])+rng.normal(0,0.15*sc,2),[-0.2,-0.3],[1.2,0.8])); A['stem']=float(np.clip(c['stem']+rng.normal(0,0.03*sc),0.18,0.40)); A['track_b']=(c['track_b'][0]+rng.normal(0,0.1*sc),float(np.clip(c['track_b'][1]+rng.normal(0,0.08*sc),-0.45,0.0)),float(np.clip(c['track_b'][2]+rng.normal(0,0.08*sc),0.1,0.6)))
    k=lambda v: tuple(round(float(x),3) for x in v) if isinstance(v,tuple) else round(float(v),3) if isinstance(v,float) else v
    return {a:k(b) for a,b in A.items()}
if __name__=='__main__':
    import json
    which,seconds,seed=sys.argv[1],float(sys.argv[2]),int(sys.argv[3]); start=sys.argv[4] if len(sys.argv)>4 else None
    D=np.load(PATHS); people=sorted(D.files); rng=np.random.default_rng(seed); few=[people[i] for i in rng.permutation(len(people))[:(6 if start else 3)]]
    t=time.time(); best=[]
    with Pool(4) as pool:
        if start: best=[(x[0],x[1],x[2]) for x in json.load(open(start))][:6]; best=[(-1,b[1],b[2]) for b in best]
        n=0
        while time.time()-t<seconds:
            jobs=[]
            for _ in range(16):
                c=None if not best or (not start and time.time()-t<0.5*seconds) else best[rng.integers(min(4,len(best)))][1]
                jobs.append((which,cand(which,rng,c,rng.choice([0.3,1.0])),few,STR))
            if start and n==0: jobs+= [(which,b[1],few,STR) for b in best]; best=[]
            for r in pool.imap_unordered(test,jobs): best.append(r); n+=1
            best=sorted(best,key=lambda r:-r[0])[:12]
    json.dump(best,open('/home/claude/w/place_%s%d.json'%(which,seed),'w'))
    print(n,'tried',few)
    for r in best[:5]: print(round(r[0],3),{k:v for k,v in r[1].items() if k.endswith('_'+which) and k[:4] in('base','rest') or k in(('long','track_a') if which=='a' else ('lean','stem','track_b'))},r[2])
