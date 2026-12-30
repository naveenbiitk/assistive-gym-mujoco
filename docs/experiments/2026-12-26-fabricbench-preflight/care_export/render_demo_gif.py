"""Assemble *actual* native rollout frames and replay the terminal auto-retreat for GIF.

The dataset stores every pre-action decision image, including the pre-release
frame. It deliberately omits labels/images from automatic retreat. Reapply the
recorded actions through native `follow` to render the 40 retreat frames, verify
native outcome identity, and concatenate at the actual 10Hz timeline. No fake
motion, no policy-generated animation, no alteration of native lights/materials.
"""
import argparse
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from reader import CareDataset,decode_image
from record import pin_source,run_episode
from schema import *


def layout(images,seed,time,release):
    w,h=2*WIDTH+20,HEIGHT+70
    panel=Image.new('RGB',(w,h),(0,0,0));d=ImageDraw.Draw(panel)
    d.text((10,4),f'Care towel | Native two-Stretch | Seed {seed}',fill='white')
    d.text((10,20),'Cloth held by ideal grasp equalities until release',fill='white')
    d.text((10,38),f'{time:05.1f}s | '+('AUTOMATIC RETREAT / RETENTION' if release else 'Recorded teacher commands'),fill='white')
    for i,(name,a) in enumerate(zip(('Overhead','Oblique'),images)):
        x=5+i*(WIDTH+10);panel.paste(Image.fromarray(a),(x,55));d.text((x+4,HEIGHT+56),name,fill='white')
    return panel


class RetreatCapture:
    def __init__(self,vla): self.vla=vla;self.pic=None;self.images=[]
    def __call__(self,scene,phase):
        if phase!='let go':return
        if self.pic is None:self.pic=self.vla.Pictures(scene)
        self.images.append(self.pic.take())
    def close(self):
        if self.pic is not None:self.pic.close()


def render(baseline,data,out,which=None):
    dataset=CareDataset(data,validate_images=True)
    towel,vla=pin_source(baseline)
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    for ep,(start,stop) in enumerate(dataset.ranges):
        seed=dataset.manifest['episodes'][ep]['seed']
        if which is not None and seed not in which:continue
        old=dataset.frames[start:stop];cap=RetreatCapture(vla)
        try:rec,row,wall=run_episode(towel,vla,seed,ep,start,images=False,replay_actions=[r['action'] for r in old],watch=cap)
        finally:cap.close()
        if len(cap.images)!=40 or row!=dataset.manifest['episodes'][ep]['native_outcome']:
            raise RuntimeError('retreat replay did not reproduce native outcome')
        if max(abs(np.array([r['observation.state'] for r in old])-np.array([r['observation.state'] for r in rec.frames])).ravel())>1e-6:
            raise RuntimeError('replay state mismatch')
        if max(abs(np.array([[r[k] for k in FORCE_KEYS] for r in dataset.steps[ep]])-np.array([[r[k] for k in FORCE_KEYS] for r in rec.steps])).ravel())>1e-6:
            raise RuntimeError('replay force mismatch')
        # Last pre-release frame is the terminal release command. First retreat image
        # is sampled after 0.1 s. The resulting movie contains t=0 and the final
        # native state at t=seconds_task; displayed frame duration is 100 ms.
        frames=[layout([decode_image(r[k]) for k in CAMERAS],seed,r['timestamp'],False) for r in old]
        for i,images in enumerate(cap.images):frames.append(layout(images,seed,(len(old)+i)/FPS,True))
        path=out/f'native_stretch_care_{seed}.gif'
        if path.exists():raise FileExistsError(path)
        frames[0].save(path,save_all=True,append_images=frames[1:],duration=100,loop=0,disposal=2,optimize=False)
        with Image.open(path) as im:
            if im.n_frames!=len(frames):raise RuntimeError('GIF frame count mismatch')
            metadata={'seed':seed,'frame_count':im.n_frames,'gif_duration_ms':sum((im.seek(i) or im.info['duration']) for i in range(im.n_frames)),
                      'native_seconds_task':row['seconds_task'],'dimensions':list(im.size),'sha256':file_sha(path),'bytes':path.stat().st_size,
                      'native_outcome':row,'source':'actual synchronized pre-action images + verified actual native replay post-release frames'}
        json_write(out/f'native_stretch_care_{seed}.json',metadata); print(path,metadata['frame_count'],metadata['bytes'],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--baseline',type=Path,required=True);p.add_argument('--data',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--seed',type=int,choices=SEEDS,action='append')
    a=p.parse_args();render(a.baseline,a.data,a.out,a.seed)
