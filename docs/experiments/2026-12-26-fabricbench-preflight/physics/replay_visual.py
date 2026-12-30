"""Render a separate exact V3 central native replay (not an extra evaluation row).
No external video or frames; draw both cameras at native simulation states.
Run: MUJOCO_GL=egl python replay_visual.py --mode pinch --out /tmp/pinch.gif
"""
import argparse
import os
from pathlib import Path
import json

os.environ.setdefault("MUJOCO_GL","egl")
import fixture as f
import mujoco
import numpy as np
from PIL import Image,ImageDraw

P=f.PROFILES["v3"]
PHASES=[("settle",P["settle_s"]),("close",P["close_s"]),("confirm contact",P["confirm_s"]),
        ("lift",P["lift_s"]),("carry over tabletop",P["travel_s"]),("hold",P["hold_s"]),
        ("open",P["open_s"]),("tilt lower jaws away",P["tilt_s"]),("released cloth",P["release_s"])]


def phase(t):
    for name,seconds in PHASES:
        if t<=seconds+1e-8:
            return name
        t-=seconds
    return PHASES[-1][0]


def render(mode,out):
    f.verify_freeze("v3")
    original=f.contacts
    frames=[];renderer=None;count=0
    cams=[]
    for az,el,dist in ((135,-23,.85),(90,-4,.85)):
        c=mujoco.MjvCamera();c.lookat[:]=[0,.14,.20]
        c.distance=dist;c.azimuth=az;c.elevation=el;cams.append(c)
    option=mujoco.MjvOption()
    option.flags[mujoco.mjtVisFlag.mjVIS_FLEXFACE]=True
    def callback(m,d):
        nonlocal renderer,count
        result=original(m,d)
        count+=1
        if count==1 or count%50==0:
            if renderer is None:
                renderer=mujoco.Renderer(m,height=340,width=420)
                # Visual-only changes; no changes to dynamics.
                m.geom_rgba[m.geom("floor").id]=[.08,.08,.08,1]
            imgs=[]
            for c in cams:
                renderer.update_scene(d,camera=c,scene_option=option)
                renderer.scene.flags[mujoco.mjtRndFlag.mjRND_SHADOW]=False
                renderer.scene.flags[mujoco.mjtRndFlag.mjRND_REFLECTION]=False
                imgs.append(Image.fromarray(renderer.render().copy()))
            sheet=Image.new("RGB",(840,382),(0,0,0))
            sheet.paste(imgs[0],(0,42));sheet.paste(imgs[1],(420,42))
            draw=ImageDraw.Draw(sheet)
            n=result[0].reshape(2,2)
            draw.text((10,6),f"MuJoCo 4.2 | {mode} | {d.time:04.1f}s | {phase(d.time)}",fill="white")
            draw.text((10,22),f"normal forces N, L lower/upper: {n[0,0]:.2f}/{n[0,1]:.2f}   R lower/upper: {n[1,0]:.2f}/{n[1,1]:.2f}",fill="white")
            frames.append(sheet)
        return result
    f.contacts=callback
    try:
        result=f.trial("v3",("VISUAL_REPLAY_CENTER",0.,0.,0.),mode)
    finally:
        f.contacts=original
        if renderer:
            renderer.close()
    if not frames:
        raise RuntimeError("no frames rendered")
    frames[0].save(out,save_all=True,append_images=frames[1:],duration=100,loop=0,optimize=True)
    out.with_suffix(".json").write_text(json.dumps(result,indent=2)+"\n")
    print(f"actual native replay: {len(frames)} frames / {result.get('steps')} steps / {result.get('passed')}, {out.stat().st_size} bytes")
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode",choices=["pinch","attach"],default="pinch")
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    if a.out.exists():
        raise FileExistsError(a.out)
    render(a.mode,a.out)
