import numpy as np, collections, mujoco
from tools.arm_pose.hand import PoseHand
for el,sh in ((90,30),(75,30),(90,45)):
    top=collections.Counter(); chair=[]; when=[]
    for p in range(5000,5012):
        h=PoseHand(el,sh,True,p); e=h.env; h.reset(); m=e.sim.model; best=(0,None); ch=0; at=False
        for h.n in range(200):
            h.goal=h.hand.copy() if at else h.target('adaptive'); e.sim.step(); a=h.arm()
            c=collections.Counter()
            for g,_,f,_ in e.sleeve.contacts(e.human_geoms): c[m.body(m.geom_bodyid[g]).name.split('/')[-1]]+=np.linalg.norm(f)
            ch=max(ch,sum(np.linalg.norm(f) for _,_,f,_ in e.sleeve.contacts(e.furniture_geoms)))
            if sum(c.values())>best[0]: best=(sum(c.values()),c.most_common(1)[0][0],(h.centre()-a.elbow)@((a.shoulder-a.elbow)/np.linalg.norm(a.shoulder-a.elbow)) , h.n)
            from assistive_mujoco.envs.util import sleeve_on_arm
            s=sleeve_on_arm(*e.sleeve.triangle_points(),a.shoulder,a.elbow,a.wrist,*(h.radius,)*3); at=at or (s['upperarm_in_sleeve'] and s['distance_along_upperarm']>=.08)
        top[best[1]]+=1; chair.append(ch); when.append(best[2] if len(best)>2 else np.nan)
    print(el,sh,'body part with most of the force at the peak',dict(top),'| cloth on chair, median peak %.1f N'%np.median(chair),'| sleeve middle past the elbow at the peak, median %.2f m'%np.median(when),flush=True)
