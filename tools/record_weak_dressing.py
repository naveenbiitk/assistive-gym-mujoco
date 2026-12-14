"""Render a seed from heldout-hold.csv. Run with MUJOCO_GL=egl."""
import argparse
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import gymnasium as gym
import mujoco
from tools.benchmark_weak_dressing import RetryFailedReset, register_envs, run

def record(seed,path):
 register_envs('assistive_mujoco')
 frames=[]; renderer=None; found=False; last=0
 cam=mujoco.MjvCamera()
 cam.lookat[:]=[.28,-.06,.89]; cam.distance=1.85; cam.azimuth=110; cam.elevation=-23
 def frame(b,i,progress,success):
  nonlocal found,renderer,last
  if renderer is None:
   renderer=mujoco.Renderer(b.sim.model,width=480,height=320)
  if success and not found: found=i
  if (i%3 and i!=found) or (found and i>found+12):return
  renderer.update_scene(b.sim.data,camera=cam)
  im=Image.new('RGB',(480,380),'#11202e')
  im.paste(Image.fromarray(renderer.render()),(0,33))
  draw=ImageDraw.Draw(im)
  font=ImageFont.truetype('DejaVuSans.ttf',14)
  draw.text((12,8),f'DressingJaco   |   Held-out simulation seed {seed}',font=font,fill='white')
  draw.text((12,358),f'{i*.1:4.1f}s     Sleeve progress {progress:.3f} m   '+('SUCCESS' if success else 'goal 0.400 m'),font=font,fill='#72eece' if success else 'white')
  frames.append(im);last=i
 args=argparse.Namespace(lead=.015,y=0.,z=0.,feedback=.35,hold=True,trace=False)
 with RetryFailedReset(gym.make('assistive_mujoco/DressingJaco-v0'),10) as env:
  try:r=run(seed,env,args,frame)
  finally:
   if renderer:renderer.close()
 assert r[1]==1
 palette=frames[-1].quantize(colors=96)
 images=[im.quantize(palette=palette,dither=Image.Dither.NONE) for im in frames]
 images[0].save(path,save_all=True,append_images=images[1:],duration=[140]*(len(images)-1)+[900],loop=0,optimize=True)
 print(r,'first success',found,'last shown',last,'frames',len(images),'bytes',Path(path).stat().st_size)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('--seed',default=154000,type=int)
 p.add_argument('--out',default='dressing-jaco-success.gif')
 a=p.parse_args();record(a.seed,a.out)
