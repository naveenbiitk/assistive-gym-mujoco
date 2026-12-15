"""Render a scratch evaluation success with displayed task counter."""
import argparse,csv
from types import SimpleNamespace
from pathlib import Path
import numpy as np
import gymnasium as gym
import mujoco
from PIL import Image,ImageDraw
from assistive_mujoco.train_sb3 import RetryFailedReset
from tools.benchmark_weak_scratch import ScratchController

def main(a):
    folder=a.data_dir
    ref=list(csv.DictReader((folder/f'final{a.robot}.csv').open()))
    row=min((r for r in ref if r['success']=='1'),key=lambda r: float(r['peak_n']))
    seed=int(row['seed'])
    e=RetryFailedReset(gym.make('assistive_mujoco/ScratchItch'+a.robot+'-v0'),10)
    b=e.unwrapped; e.reset(seed=seed)
    opt=SimpleNamespace(approach=40,adapt=True,force=3.5,press=-.024,period=18,amp=.022,circle=True,
                        event=False,rot=0.,k=3.,joint=False)
    ctl=ScratchController(b,opt)
    cam=mujoco.MjvCamera()
    cam.lookat[:]=.65*b.target_pos+.35*b.sim.data.xpos[b.shoulder_id]
    # Back away enough to show the seated person and the contact tool together.
    cam.distance=1.68; cam.azimuth=61; cam.elevation=-20
    frames=[]
    with mujoco.Renderer(b.sim.model,height=288,width=416) as renderer:
        for t in range(200):
            _,_,term,trunc,i=e.step(ctl.action())
            if t%3==0 or i['task_success']:
                renderer.update_scene(b.sim.data,camera=cam)
                img=Image.new('RGB',(416,330),'#111923')
                img.paste(Image.fromarray(renderer.render()),(0,25));d=ImageDraw.Draw(img)
                d.text((8,6),f'ASSISTIVE GYM / SCRATCHITCH {a.robot.upper()} / SEED {seed}',fill='white')
                d.text((8,313),f'Scratches: {b.task_success} / 25   |   t={.1*(t+1):.1f} s',fill='#65E6C4' if i['task_success'] else 'white')
                frames.append(img)
            if i['task_success']: break
    e.close()
    if not i['task_success']: raise RuntimeError('did not reproduce success')
    palette=frames[len(frames)//2].quantize(colors=96)
    ims=[f.quantize(palette=palette,dither=Image.Dither.NONE) for f in frames]
    durations=[110]*len(ims);durations[0]=350;durations[-1]=1000
    ims[0].save(folder/f'scratch-{a.robot.lower()}.gif',save_all=True,append_images=ims[1:],loop=0,duration=durations,optimize=True)
    print(a.robot,seed,'first success step',t+1,'match peak',row['peak_n'])

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data-dir',type=Path,default=Path('.'));p.add_argument('--robot',choices=['Panda','Sawyer'],required=True);main(p.parse_args())
