"""The same for the two sleeve tasks, one arm held out to the side, real sizes (hub card #453). Needs ``tools/compare/sizes.py``, which is on the branches of the paper's program (card-389-final and later).

    ASSISTIVE_CHEST=measured python -m tools.own_arm.sleeves 446000-446059 > rows.csv        # the robot stands 5 m away
"""
import os,sys
os.environ.update(ASSISTIVE_BODY='real',ASSISTIVE_SIZES='real',ASSISTIVE_FRICTION='true',ASSISTIVE_STEP='0.005')
import mujoco,numpy as np
def one(p):
    from tools.compare import sizes
    from tools.dressing_path.run import ROBOTS,SIX
    from tools.tuned_script import run as s
    sizes.finer('0.005')
    robot,cond=ROBOTS[p%5],SIX[p//5%6]
    env=s.env_of(robot,sizes.scene(robot,cond,p)); u=env.unwrapped
    s.see_person(env,p)
    m,d,J=u.sim.model,u.sim.data,[u.elbow_id,u.wrist_id]; seen=d.xpos[J].copy()
    def away(*a,**k):
        u.sim.model.body_pos[u.robot.base_id]=u.sim.model.body_pos[u.robot.base_id]+[5.,0,0]
        u.ik_success,u.ik_restarts,u.init_pose_samples,u.toc_goals_reached,u.init_human_clearance=True,0,1,None,1.
        mujoco.mj_kinematics(u.sim.model,u.sim.data)
    u.init_robot_pose=away
    def press():
        m,d=u.sim.model,u.sim.data; f=np.zeros(6); out=[0]
        for i in range(d.ncon):
            g=d.contact[i].geom; nm=[m.body(m.geom_bodyid[k]).name for k in g if k>=0]
            if len(nm)==2 and all(x.startswith('human/') for x in nm): mujoco.mj_contactForce(m,d,i,f); out.append(np.linalg.norm(f[:3]))
        return max(out)
    env.reset(seed=p); a=press(); mv=1000*np.linalg.norm(u.sim.data.xpos[J]-seen,axis=1); b=0
    for _ in range(20):
        u.update_human_targets(); u.sim.step(); b=max(0,press())
    b=press(); mv2=1000*np.linalg.norm(u.sim.data.xpos[J]-seen,axis=1)
    A=sizes.about(p,u.gender)
    return p,robot,cond,u.gender,A['arm_cm'],A['waist_cm'],round(a),round(b),*mv.round().astype(int),*mv2.round().astype(int),getattr(u.human,'opened',{}).get('left',0.0)
if __name__=='__main__':
    from multiprocessing import get_context
    lo,hi=map(int,sys.argv[1].split('-'))
    print('person,robot,posture,gender,arm_cm,waist_cm,press_start,press_after_2s,elbow_mm,wrist_mm,elbow2_mm,wrist2_mm,opened')
    with get_context('spawn').Pool(4) as pool:
        for r in pool.imap(one,range(lo,hi+1)): print(*r,sep=',',flush=True)
