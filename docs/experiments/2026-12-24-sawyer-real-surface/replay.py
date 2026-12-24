"""Physics replay, full 200 controls, candidate only, verifies native success and trace."""
import argparse,csv,hashlib
import numpy as np
import gymnasium as gym
import mujoco
from PIL import Image,ImageDraw
from surface import SurfaceController
import assistive_mujoco

p=argparse.ArgumentParser()
p.add_argument('--csv',required=True);p.add_argument('--seed',type=int,required=True);p.add_argument('--out',required=True)
a=p.parse_args()
row=next(r for r in csv.DictReader(open(a.csv)) if int(r['seed'])==a.seed)
assert row['success']=='1'
env=gym.make('assistive_mujoco/ScratchItchSawyer-v0')
e=env.unwrapped
obs,_=env.reset(seed=a.seed)
assert hashlib.sha256(obs.tobytes()).hexdigest()==row['start_sha']
cfg=argparse.Namespace(robot="Sawyer",press=-.024,force=3.5,approach=40,rot=0.,k=3.,period=18,amp=.022,circle=True,standoff=False,event=False,joint=False,adapt=True,aspect=.5)
policy=SurfaceController(e,cfg)
cam=mujoco.MjvCamera();cam.lookat[:]=.65*e.target_pos+.35*e.sim.data.xpos[e.shoulder_id];cam.distance=1.58;cam.azimuth=61;cam.elevation=-20
frames=[];peak=0.;forces=[];term=trunc=False
with mujoco.Renderer(e.sim.model,height=384,width=560) as renderer:
 for t in range(200):
  obs,r,term,trunc,info=env.step(policy.action());force=info['total_force_on_human'];peak=max(peak,force);forces.append(force)
  if t%2==0 or t==199:
   renderer.update_scene(e.sim.data,camera=cam)
   im=Image.new('RGB',(560,432),'#101820');im.paste(Image.fromarray(renderer.render()),(0,22))
   d=ImageDraw.Draw(im);d.text((8,6),f"SAWYER / REAL BODY / MuJoCo 4.2 / SEED {a.seed}",fill='white')
   d.text((8,407),f"Scratches {e.task_success} / 25 | Total human force {force:.2f} N | t={(t+1)*.1:.1f}s",fill='#82dfc8' if info['task_success'] else 'white')
   frames.append(im)
assert term or trunc
assert info['task_success'] and e.task_success==int(float(row['scratches']))
assert abs(peak-float(row['peak_n']))<1e-6
env.close();frames[0].save(a.out,save_all=True,append_images=frames[1:],duration=200,loop=0,optimize=True)
print(a.seed,'success',e.task_success,'peak',peak,'frames',len(frames))
