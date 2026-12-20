"""Paired parked vs wheel-assisted raised blanket carry on cloud CPU."""
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import mujoco
import numpy as np
from stretch_feedback import FeedbackRelease
from stretch_scene_run import CloserParkedStretch

SEEDS = (171053, 171054)
HORIZON = 260


class MobileCarry(FeedbackRelease):
    def reset(self, env):
        super().reset(env)
        self.roll_start = None
        self.roll_steps = 0
        self.roll_delta = np.zeros(3)
        self.roll_complete = False
        self.roll_abort = None
        self.robot_geoms = list(env.robot_geoms)+list(env.tool_geoms)
        floor = mujoco.mj_name2id(env.sim.model, mujoco.mjtObj.mjOBJ_GEOM, 'floor')
        self.bed_geoms = [i for i in env.furniture_geoms if i!=floor]

    def act(self, env):
        if self.index == 3 and self.attached and not self.roll_complete:
            tip = env.tool_tip()
            pos, _ = env.robot_base_frame()
            if self.roll_start is None:
                self.roll_start = pos.copy()
            self.roll_delta = pos-self.roll_start
            zero_index = np.zeros(env.action_robot_len)
            human = env.sim.min_distance(self.robot_geoms, env.human_geoms, .10)
            bed = env.sim.min_distance(self.robot_geoms, self.bed_geoms, .10) if self.bed_geoms else .10
            if (human < .02 or bed < .02 or abs(self.roll_delta[0]) > .015
                    or self.roll_steps >= 36 or tip[2] < self.lift_gate_height-.008):
                self.roll_abort = 'roll_clearance_drift_or_timeout'
                return zero_index, True  # caller aborts and does not simulate a drop
            if self.roll_delta[1] >= .07:
                self.roll_complete = True
                p = list(self.points)
                p[3] = p[3]+[0.,self.roll_delta[1],0.]
                self.points = tuple(p)
                if self.ik.solve(p[3])[1] > .018:
                    self.roll_abort = 'carry_endpoint_unreachable_after_roll'
                    return zero_index, True
            else:
                self.roll_steps += 1
                zero_index[:2] = .30
                return zero_index, True
        return super().act(env)


def evaluate(seed, mobile):
    e = CloserParkedStretch()
    try:
        e.reset(seed=seed)
        reset_sha = hashlib.sha256(np.r_[e.sim.data.qpos,e.sim.data.qvel,e.initially_covered].tobytes()).hexdigest()
        p = MobileCarry() if mobile else FeedbackRelease()
        p.reset(e)
        trace=[]
        abort = None
        for i in range(HORIZON):
            command,grasp=p.act(e)
            if getattr(p,'roll_abort',None):
                abort=p.roll_abort
                break
            assert np.isfinite(command).all()
            row=e.blanket_step(command,grasp)
            row['base_m']=e.robot_base_frame()[0].tolist()
            row['phase']=p.index
            trace.append(row)
            if row['robot_person_force']>1.:
                abort=f'contact_above_1N_phase_{p.index}'
                break
        final=trace[-1]
        force=max(r['robot_person_force'] for r in trace)
        head=max(r['head_covered'] for r in trace)
        passed=(abort is None and len(trace)==HORIZON and p.deliberate_release
                and final['target_exposed']>=.8 and final['unintended_exposed']<=.1 and force<=1. and head==0
                and (not mobile or p.roll_complete))
        d=dict(seed=seed,mode='mobile' if mobile else 'parked',steps=len(trace),reset_sha256=reset_sha,
               released=p.deliberate_release,grasped=any(r['grasp'] for r in trace),abort=abort,
               roll_delta_m=p.roll_delta.tolist() if mobile else [0.,0.,0.],
               roll_complete=p.roll_complete if mobile else False,target_exposed=final['target_exposed'],
               unintended_exposed=final['unintended_exposed'],max_head_coverage=head,
               max_sampled_contact_n=force,coverage_gate=passed)
        return d,trace
    finally:
        e.close()


def pair(seed):
    out=[]
    for mobile in (False,True):
        d,trace=evaluate(seed,mobile)
        raw=(json.dumps(dict(result=d,trace=trace),indent=2,allow_nan=False)+'\n').encode()
        f=Path('stretch-mobile-dev')/f"{seed}-{d['mode']}.json"
        with f.open('xb') as w:
            w.write(raw)
        out.append(dict(trace_sha256=hashlib.sha256(raw).hexdigest(),**d))
        print(json.dumps(out[-1]),flush=True)
    assert out[0]['reset_sha256']==out[1]['reset_sha256']
    return out


def main():
    with ProcessPoolExecutor(max_workers=2) as pool:
        pairs=list(pool.map(pair,SEEDS))
    advance=all(b['coverage_gate'] and b['target_exposed']>=a['target_exposed']
                and b['unintended_exposed']<=a['unintended_exposed']+.01 for a,b in pairs
               ) and any(b['target_exposed']>a['target_exposed'] for a,b in pairs)
    with Path('stretch-mobile-dev/summary.json').open('x') as f:
        json.dump(dict(advance=advance,pairs=pairs),f,indent=2,allow_nan=False)


if __name__=='__main__':
    main()
