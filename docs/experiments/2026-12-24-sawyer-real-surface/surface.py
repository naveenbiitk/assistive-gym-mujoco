"""Native capsule-surface waypoint projection and tip-specific force feedback."""
import mujoco
import numpy as np
from tools.benchmark_weak_scratch import ScratchController, unit, cap

class SurfaceController(ScratchController):
    def __init__(self,e,a):
        super().__init__(e,a)
        m,d=e.sim.model,e.sim.data
        self.limb_geom=next(g for g in e.human_geoms if m.geom_bodyid[g]==e.limb and m.geom_type[g]==mujoco.mjtGeom.mjGEOM_CAPSULE)
        self.tip_geom=next(g for g in e.tool_target_geoms if m.geom(g).name.endswith("scratcher_tip"))
        self.r=float(m.geom_size[self.tip_geom,0])
        self.offset=self.r+.020
    def action(self):
        e,a=self.e,self.a
        m,d=e.sim.model,e.sim.data
        g=self.limb_geom
        axis=d.geom_xmat[g].reshape(3,3)[:,2]
        center=d.geom_xpos[g]
        half=float(m.geom_size[g,1]); rad=float(m.geom_size[g,0])
        def surface(p):
            c=center+axis*np.clip((p-center)@axis,-half,half)
            n=unit(p-c)
            return c+rad*n,n
        target,n=surface(e.target_pos)
        tangent=unit(axis-n*(n@axis))
        if np.linalg.norm(tangent)<.01: tangent=unit(np.cross(n,[1.,0.,0.]))
        across=unit(np.cross(tangent,n))
        pos=d.site_xpos[e.tool_tip_site]
        if np.linalg.norm(pos-(target+(self.r+.020)*n))<.035 or e.iteration>=a.approach:
            self.ready=True
        if self.ready:
            # Only tip contacts at the target drive the normal-force adjustment;
            # shaft contact still counts in the unchanged native environment.
            tip_f=sum(f for gt,gh,p,f in e.sim.contacts(e.tool_geoms,e.human_geoms) if gt==self.tip_geom and gh==g and np.linalg.norm(p-e.target_pos)<.025)
            if e.tool_force_at_target>8:
                adj=.003
            elif tip_f<.1:
                adj=-.0012
            else:
                adj=.0007*np.clip(tip_f-a.force,-2,5)
            self.offset=float(np.clip(self.offset+adj,self.r-.006,self.r+.020))
            if tip_f>.1 or self.phase>0 or e.iteration>a.approach+20:
                self.phase+=1
        phase=2*np.pi*self.phase/a.period
        flat=target+a.amp*(np.sin(phase)*tangent+a.aspect*np.cos(phase)*across)*min(self.phase/8,1)
        surf,normal=surface(flat)
        goal=surf+self.offset*normal
        mujoco.mj_jacSite(m,d,self.jp,self.jr,e.tool_tip_site)
        jp=self.jp[:,e.robot_dofadr]
        err=cap(a.k*(goal-pos),.14)
        dq=jp.T@np.linalg.solve(jp@jp.T+.002*np.eye(3),err)
        scale=e.ACTION_SCALE*e.ACTION_REPEAT*e.action_scale()
        return np.clip(dq/scale,-1,1)
