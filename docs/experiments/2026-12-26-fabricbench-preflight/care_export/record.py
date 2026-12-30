"""Capture actual pilot commands with synchronized native robot proprioception and RGB."""
import argparse
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import time

# Set environment *before* importing any Assistive Gym or MuJoCo.
os.environ.update(ASSISTIVE_BODY='real',ASSISTIVE_FRICTION='true',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
os.environ.setdefault('MUJOCO_GL','egl')
os.environ.setdefault('MESA_SHADER_CACHE_DISABLE','true')

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from PIL import Image
from schema import *


def pin_source(path):
    path=Path(path).resolve()
    def git(*args): return subprocess.check_output(['git','-C',str(path),*args],text=True).strip()
    if git('rev-parse','HEAD')!=SOURCE_SHA or git('status','--porcelain','--untracked-files=no'):
        raise RuntimeError('expected tracked-clean pinned native source '+SOURCE_SHA)
    sys.path.insert(0,str(path))
    import mujoco
    import assistive_mujoco
    from tools.towel import run as towel
    from tools.compare import vla
    if (mujoco.__version__!='4.2.0' or path not in Path(towel.__file__).resolve().parents
        or path not in Path(vla.__file__).resolve().parents or path not in Path(assistive_mujoco.__file__).resolve().parents):
        raise RuntimeError('engine or import provenance mismatch')
    if vla.SIZE!=256 or tuple(vla.VIEWS['bed'])!=tuple((tuple(c['lookat_m']),c['distance_m'],c['azimuth_deg'],c['elevation_deg']) for c in CAMERAS.values()):
        raise RuntimeError('camera schema mismatch')
    return towel,vla


def physics_check(scene):
    m=scene.sim.model
    settings={'cone':int(m.opt.cone),'impratio':float(m.opt.impratio),'body':scene.human.size.shape,
              'mattress':float(scene.way.mattress),'dt':float(m.opt.timestep),'substeps':int(scene.sim.n_substeps),
              'robot_prefixes':[r.prefix for r in scene.robots], 'servo_joint_names':[r.servo_joint_names for r in scene.robots]}
    required={'cone':1,'impratio':100.,'body':'real','mattress':1.,'dt':DT,'substeps':SUBSTEPS,
              'robot_prefixes':['robot/','robot2/'], 'servo_joint_names':[[j for j,_ in SERVO_JOINTS]]*2}
    if settings!=required:
        raise RuntimeError('physics or embodiment mismatch: '+repr(settings))
    # Confirm each actual controlled joint's native address, no silent ordering errors.
    for robot,base in zip(scene.robots,scene.bases):
        expected=[m.jnt_qposadr[m.joint(robot.n(j)).id] for j,_ in SERVO_JOINTS]
        if not np.array_equal(expected,base.q): raise RuntimeError('servo qpos ordering mismatch')
    return settings


def robot_state(scene):
    d=scene.sim.data
    state=[]
    for i,b in enumerate(scene.bases):
        p,q=b.robot.base_pose()
        if abs(np.linalg.norm(q)-1)>1e-5: raise ValueError('invalid native base quaternion')
        state.extend(d.qpos[b.q]);state.extend(p);state.extend(q);state.extend(b.tip());state.append(float(d.eq_active[scene.grips[i]]))
    s=np.array(state,np.float32)
    if s.shape!=(STATE_SIZE,) or not np.isfinite(s).all(): raise ValueError('invalid robot state')
    return s


def current_forces(scene):
    f=scene.forces
    if f is None:
        return False,dict.fromkeys(FORCE_KEYS,0.)
    values=[f.grip([e]) for e in scene.grips]+[scene.now,f.between('both','person'),f.between('both','bed'),f.between('one','two')]
    if len(values)!=len(FORCE_KEYS) or not np.isfinite(values).all() or min(values)<-1e-9:
        raise RuntimeError('invalid native force reading')
    return True,dict(zip(FORCE_KEYS,map(float,values)))


def png(a):
    if a.shape!=(HEIGHT,WIDTH,3) or a.dtype!=np.uint8: raise ValueError('invalid source RGB image')
    b=io.BytesIO();Image.fromarray(a,'RGB').save(b,'PNG');return b.getvalue()


class NativeRecorder:
    """Wrap only the native force observer. Never modify dynamics, controller or state."""
    def __init__(self,episode,offset,vla,*,images=True,replay_actions=None):
        self.episode,self.offset,self.vla=episode,offset,vla
        self.images,self.replay_actions=images,replay_actions
        self.frames=[];self.pre=[];self.steps=[];self.started=False;self.pic=None

    def sample_substep(self):
        # The existing method remains authoritative and computes peak force at every native physics step.
        self.original_feel()
        valid,force=current_forces(self.scene)
        assert valid
        k=len(self.steps);ts=float(self.scene.sim.data.time-self.t0)
        if abs(ts-DT*(k+1))>1e-7: raise RuntimeError('native timestep mismatch or reset')
        self.steps.append({'episode_index':self.episode,'substep_index':k,'timestamp':ts,**force})

    def __call__(self,scene,teacher_order):
        k=len(self.frames)
        if k>=MAX_TICKS: raise RuntimeError('pilot exceeded bounded horizon without release')
        if not self.started:
            self.settings=physics_check(scene);self.scene=scene;self.t0=float(scene.sim.data.time)
            self.original_feel=scene.sim.on_substep
            if not callable(self.original_feel): raise RuntimeError('missing native force observer')
            scene.sim.on_substep=self.sample_substep
            if self.images: self.pic=self.vla.Pictures(scene)
            self.started=True
        ts=float(scene.sim.data.time-self.t0)
        if abs(ts-k/FPS)>1e-7:raise RuntimeError('controller and sensor synchronization violated')
        # Replay mode must never read the privileged teacher order.
        if self.replay_actions is None:
            action=valid_action(teacher_order)
        else:
            if k>=len(self.replay_actions):raise RuntimeError('replay action stream ended without release')
            action=valid_action(self.replay_actions[k])
        row={'index':self.offset+k,'episode_index':self.episode,'frame_index':k,'task_index':0,'timestamp':ts,
             'observation.state':robot_state(scene).tolist(),'action':action.tolist()}
        if self.pic is not None:
            images=self.pic.take()
            if len(images)!=2: raise RuntimeError('expected two native cameras')
            row.update({name:png(a) for name,a in zip(CAMERAS,images)})
        # Use the last actual physics-step reading consistently for every force.
        # Simulator.step() calls forward() at the boundary; equality rows then
        # predict next-step reaction under previous controls, while scene.now
        # and Forces caches still describe the last actual substep. Mixing those
        # times would give an ambiguous force-ablation feature.
        valid=bool(self.steps)
        force={name:self.steps[-1][name] for name in FORCE_KEYS} if valid else dict.fromkeys(FORCE_KEYS,0.)
        self.pre.append({'episode_index':self.episode,'frame_index':k,'timestamp':ts,'valid':valid,**force})
        self.frames.append(row)
        return action  # actual float32 values are all written before executing this order.

    def close(self):
        if self.pic is not None:self.pic.close()
        if self.started:self.scene.sim.on_substep=self.original_feel


def run_episode(towel,vla,seed,ep,offset,*,images=True,replay_actions=None,watch=None):
    if seed not in SEEDS: raise ValueError('only frozen development seeds allowed')
    rec=NativeRecorder(ep,offset,vla,images=images,replay_actions=replay_actions)
    wall=time.perf_counter()
    try:
        row=towel.episode((seed,'lower legs',WAY),pilot=rec,watch=watch)
    finally:
        rec.close()
    if row['error']: raise RuntimeError('native episode failed: '+row['error'])
    if len(rec.frames)<2 or [r['action'][6] for r in rec.frames]!=[-1.]*(len(rec.frames)-1)+[1.]:
        raise RuntimeError('missing or multiple terminal release labels')
    if replay_actions is not None and len(rec.frames)!=len(replay_actions):raise RuntimeError('extra replay actions after release')
    expected_native_steps=(len(rec.frames)-1+40)*SUBSTEPS
    if len(rec.steps)!=expected_native_steps:raise RuntimeError('native terminal retreat count mismatch')
    # Native accumulated peaks must equal measured full-cycle substep peaks.
    for column,key in [('cloth_person_n','cloth_n'),('robot_person_n','robot_person_n'),('robot_bed_n','robot_bed_n'),('inter_robot_n','robots_n')]:
        peak=max(r[column] for r in rec.steps)
        if abs(peak-row[key])>5.01e-5: raise RuntimeError('force-log peak != native score '+column)
    row={k:v for k,v in row.items() if k!='seconds'}
    row['success_10n']=bool(towel.good(row,force=10.0));row['success_15n']=bool(towel.good(row,force=15.0))
    return rec,row,time.perf_counter()-wall


def write_table(path,rows,schema):
    pq.write_table(pa.Table.from_pylist(rows,schema=schema),path,compression='zstd')
    return {'file':path.name,'sha256':file_sha(path),'bytes':path.stat().st_size,'rows':len(rows)}


def capture(baseline,out):
    towel,vla=pin_source(baseline)
    out=Path(out).resolve();out.mkdir(parents=True,exist_ok=False)
    import mujoco, PIL
    manifest={'schema_version':SCHEMA_VERSION,'source_sha':SOURCE_SHA,'experiment':'card485-care-export',
              'signature':'subagent of Dot (OpenAI), cloud','engine':mujoco.__version__, 'versions':{'python':sys.version.split()[0],'numpy':np.__version__,'pyarrow':pa.__version__,'Pillow':PIL.__version__},
              'teacher':'privileged native script orders -> float32 -> native follow; no learned policy', 'task':TASK,'way':WAY,
              'embodiment':'two native mobile Stretch robots; ideal pregrasp corner equality; no cloth-robot collision or physical grip-slip',
              'fps':FPS,'physics_dt_s':DT,'substeps_per_control':SUBSTEPS,'image_encoding':'PNG RGB HWC 8bit',
              'image_shape_hwc':[HEIGHT,WIDTH,3], 'camera_parameters':CAMERAS, 'state_fields':STATE_FIELDS,'action_fields':ACTION_FIELDS,
              'force_pre_keys':FORCE_KEYS,'force_observation_optional':FORCE_OBS_FIELDS,'force_semantics':'grip equality reaction magnitudes; cloth-person sum of vector magnitudes; robot contact sums of normals; native post-substep readings, not measured clinical forces',
              'force_initial_valid':False,'force_pre_semantics':'last physically applied native substep at preceding control interval (not new forward() equality prediction); t=0 invalid/zero masked', 'terminal_semantics':'last controller tick release, no native motion step on release invocation; then 40 native auto-retreat/retention control ticks, logged forces but no invented policy labels',
              'split':'already-used development only; never held-out or train/test evidence', 'episodes':[]}
    for ep,seed in enumerate(SEEDS):
        offset=sum(x['frames']['rows'] for x in manifest['episodes'])
        rec,row,wall=run_episode(towel,vla,seed,ep,offset,images=True)
        folder=out/f'episode-{ep:03d}';folder.mkdir()
        entry={'episode_index':ep,'seed':seed,'folder':folder.name,'native_physics':rec.settings,'native_outcome':row,
               'capture_wall_s':wall,'auto_retreat_ticks':40,'frames':write_table(folder/'frames.parquet',rec.frames,FRAME_SCHEMA),
               'force_pre':write_table(folder/'force_pre.parquet',rec.pre,PRE_SCHEMA), 'force_substep':write_table(folder/'force_substep.parquet',rec.steps,STEP_SCHEMA)}
        manifest['episodes'].append(entry)
        print(seed,len(rec.frames),len(rec.steps),row['success_10n'],row['cloth_n'],flush=True)
    json_write(out/'manifest.json',manifest)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--baseline',required=True,type=Path);p.add_argument('--out',required=True,type=Path)
    a=p.parse_args();capture(a.baseline,a.out)
