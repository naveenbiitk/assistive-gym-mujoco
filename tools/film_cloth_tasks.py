"""Records the runs behind the README's cloth GIFs; tools/film.py then films them.

    ASSISTIVE_BODY=real python tools/film_cloth_tasks.py baxter|two|gown 1002|ask 305210|bent 186007|blanket 9202|stretch 110      # the README's people; writes runs/film/<name>.{mjb,npz,json}

Most scenes are still on branches: take tools/ from that branch and assistive_mujoco/ and tools/film.py from main, where the body with real legs is.
baxter: card-320-baxter-further; two, gown: card-263-two-robot-sleeves; ask: card-316-second-try; bent, stretch: card-318-baxter-two-sleeves;
blanket: card-264-blanket-two-grips, with its changes to assistive_mujoco/ too. It prints each run's result.
"""
import os, sys
sys.path[:0] = [os.getcwd()]; sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('OMP_NUM_THREADS','1')
import numpy as np
from film import Take
F = 'runs/film/'; os.makedirs(F, exist_ok=True)
which=sys.argv[1]
def pct(x): return '%.0f %%'%(100*x)
if which in ('baxter','two','gown'):
    from assistive_mujoco.envs.human_creation import body_name
    from tools.two_robot_sleeves.end import look
    SIDES=('left','right')
    def focus(g,extra=()):
        d,m=g.env.sim.data,g.env.sim.model
        return np.vstack([*(g.sleeves[s].positions().reshape(-1,3) for s in SIDES),*(g.hands[s] for s in SIDES),*(d.xpos[i] for s in SIDES for i in g.ids[s]),d.xpos[m.body(body_name('head')).id]+[0,0,.12],*extra])
    def film(name,who,every,extra=()):
        t=Take()
        def watch(g,i,now=None):
            if i%every and i!=200: return
            now=now or look(g); on={s:now[s][1] for s in SIDES}; both=all(on.values())
            t.add(g.env.sim.model,g.env.sim.data,focus(g,extra),who+(': both sleeves on' if both else ''),'good' if both else 'plain',
                  'left %s   right %s   %.0f s'%(*('%s up the arm'%pct(now[s][2]) if now[s][2]>0 else '...' for s in SIDES),i/10))
        return t,watch
if which=='baxter':
    from tools.one_robot_sleeves.run import episode,FIELDS
    t,w=film('baxter','One robot, two arms',3,[np.array([0,.8,1.5])]); print(dict(zip(FIELDS,episode((3000,0.0),w)))); t.save(F+'baxter')
if which=='two':
    from tools.two_robot_sleeves.run import episode,FIELDS
    t,w=film('two','Two robots',3); print(dict(zip(FIELDS,episode(('jaco+sawyer',0.0,4014),w)))); t.save(F+'two')
if which=='gown':
    from tools.two_arm_gown.gown import Gown
    p=int(sys.argv[2]); g=Gown(0.0,10,0,p); g.reset(p); m=g.env.sim.model
    t,w=film('gown','Hospital gown, ideal hands',3)
    for b in range(m.nbody):
        if m.body(b).name.startswith('robot/'): m.geom_rgba[m.geom_bodyid==b,3]=0
    m.geom_rgba[list(g.env.robot_geoms),3]=0
    for i in range(201):
        w(g,i)
        if i<200: done=g.step('adaptive')
    print(done,round(g.peak,2)); t.save(F+'gown')
if which=='ask':
    from tools.ask_pose import whole
    from tools.ask_pose.ask import Arm
    from tools.dressing_path.ring import ring_up
    real,takes=whole.run,[]
    def watched(env,p,limit,*args,**kw):
        u,step,t,s=env.unwrapped,env.unwrapped.step,Take(),dict(peak=0.,first=None,n=0); name=('Old robot','New robot')[len(takes)]; asks=args[1]>0
        def shot(last=False):
            now,up,d=Arm(u).angle(),ring_up(u)[0],u.sim.data; s['first']=now if s['first'] is None else s['first']
            good=up>=.6 and s['peak']<=limit; moving=asks and s['n']<60 and now>s['first']+2 and up<=0
            t.add(u.sim.model,d,np.vstack([u.sleeve.positions().reshape(-1,3),d.site_xpos[u.ee_site],*(d.xpos[i] for i in (u.shoulder_id,u.elbow_id,u.wrist_id)),d.xpos[u.sim.model.body('human/head').id]+[0,0,.08]]),
                  name+(': dressed' if good else ': not dressed' if last else ': "please raise your arm"' if moving else ''),'good' if good else 'bad' if last else 'ask' if moving else 'plain',
                  'sleeve %s   force up to %.0f N (limit %.0f)   %.0f s'%(pct(up)+' up' if up>0 else 'not on yet' if not last else 'not on',s['peak'],limit,s['n']/10))
        def look(a):
            if s['n']%3==0: shot()
            o=step(a); s['n']+=1; s['peak']=max(s['peak'],float(o[-1]['total_force_on_human_newtons'])); return o
        u.step=look
        try: row=real(env,p,limit,*args,**kw)
        finally: del u.step
        shot(True); takes.append(t); return row
    whole.run=watched
    for r in whole.scene((int(sys.argv[2]),[whole.OLD+', joints apart',whole.NEW+', joints apart'],'usual')): print(dict(zip(whole.FIELDS,r)))
    for t,n in zip(takes,('ask_old','ask_new')): t.save(F+n)
if which=='bent':
    import assistive_mujoco
    from tools.dressing_path import run as R
    from tools.dressing_path.teacher import PATHS,PathTeacher
    from tools.generalization import variants
    from tools.dressing_path.ring import ring_up
    for path,title,out in (('old','Old path','bent_old'),('adaptive','New path','bent_new')):
        env=variants.make('assistive_mujoco/DressingSawyer-v0',*R.CONDS['posture-'][1:]); env.reset(seed=int(sys.argv[2])); u=env.unwrapped; tch,t,peak,won=PathTeacher(u,**PATHS[path]),Take(),0.,None
        for i in range(201):
            if i%3==0 or i==200:
                d=u.sim.data; up=ring_up(u)[0]; good=won is not None
                t.add(u.sim.model,d,np.vstack([u.sleeve.positions().reshape(-1,3),d.site_xpos[u.ee_site],*(d.xpos[k] for k in (u.shoulder_id,u.elbow_id,u.wrist_id)),d.xpos[u.sim.model.body('human/head').id]+[0,0,.08]]),
                      title+(': dressed' if good else ': not dressed' if i==200 else ''),'good' if good else 'bad' if i==200 else 'plain','sleeve %s   force up to %.0f N   %.0f s'%(pct(up)+' up' if up>0 else 'not on' if i==200 else 'not on yet',peak,i/10))
            if i<200:
                info=env.step(np.clip(tch.action(),-1,1))[-1]; peak=max(peak,info['total_force_on_human_newtons'])
                if won is None and info['task_success']: won=i+1
        print(title,'dressed at step',won,'peak',round(peak,2)); t.save(F+out)
if which in ('blanket','stretch'):
    def bed(env,tip):
        m,d=env.sim.model,env.sim.data; near=[g for g in env.human_geoms if any(k in m.body(m.geom_bodyid[g]).name for k in ('head','right_shoulder','right_elbow','right_wrist','right_hand','right_forearm','right_pecs','waist'))]
        return np.vstack([d.geom_xpos[near],*([tip] if tip is not None else [])])
if which=='blanket':
    sys.path.insert(0,os.path.join(os.getcwd(),'tools/blanket_two_grips'))
    import json,mujoco
    from two_grips import episode,FIELDS
    two=json.loads(open('tools/blanket_two_grips/path.json').read())['paths']['two']['params']
    for method,params,title,out in (('script',None,'One robot arm','blanket_script'),('two',two,'Two ideal grips','blanket_two')):
        t=Take()
        def frame(env):
            if env.iteration==1: print({env.sim.model.body(env.sim.model.geom_bodyid[g]).name for g in env.human_geoms})
            if env.iteration%4!=1 and env.iteration<env.EPISODE_STEPS: return
            a,b=env.exposed[:2]; last=env.iteration+4>env.EPISODE_STEPS; free=a>=.8 and b<=.1; good=free and env.grasped is None
            t.add(env.sim.model,env.sim.data,bed(env,None),title+(': worked' if good and last else ': still holds the blanket' if last and free else ': bared too much' if last else ''),'good' if good and last else 'bad' if last else 'plain','forearm bare %s   rest bare %s   %.0f s'%(pct(a),pct(b),env.iteration/10))
        print(dict(zip(FIELDS,episode((method,params,int(sys.argv[2]),250),frame)))); t.save(F+out)
if which=='stretch':
    sys.path.insert(0,os.path.join(os.getcwd(),'tools/blanket_benchmark'))
    from stretch_closer_stance import CloserParkedStretch,FartherRelease
    e=CloserParkedStretch(); e.reset(seed=int(sys.argv[2])); p=FartherRelease(); p.reset(e); t=Take(); row=dict(target_exposed=0,unintended_exposed=0)
    for i in range(261):
        if i%4==0:
            a,b=row['target_exposed'],row['unintended_exposed']; last=i==260
            t.add(e.sim.model,e.sim.data,bed(e,e.tool_tip()),'Stretch robot'+(': worked' if last else ''),'good' if last else 'plain','forearm bare %s   rest bare %s   %.0f s'%(pct(a),pct(b),i/10))
        if i<260:
            c,on=p.act(e); row=e.blanket_step(c,on)
    print({k:row[k] for k in ('target_exposed','unintended_exposed')}); t.save(F+'stretch')
