"""Optional official LeRobot local writer. Requires a separately installed LeRobot.

This bridge uses the public LeRobotDataset.create/add_frame/save_episode/finalize
interface, validated with LeRobot 0.4.4, and never pushes to Hugging Face. Do not use fabricated Piper features for this dataset.
"""
import argparse
import os
from pathlib import Path
from reader import CareDataset
from schema import FPS


def convert(source,out,repo_id,with_grip_force=False):
    if os.environ.get("HF_HUB_OFFLINE")!="1" or os.environ.get("HF_DATASETS_OFFLINE")!="1":
        raise RuntimeError("set HF_HUB_OFFLINE=1 and HF_DATASETS_OFFLINE=1 for a strict local export")
    data=CareDataset(source,with_grip_force=with_grip_force)
    if Path(out).exists():raise ValueError('choose a new output path')
    try:
        from lerobot.datasets.lerobot_dataset import LeRobotDataset
    except ImportError as e:
        raise SystemExit('LeRobot unavailable; use validated local intermediate/reader or separate LeRobot dataset environment') from e
    ds=LeRobotDataset.create(repo_id=repo_id,root=out,fps=FPS,features=data.features,
                             robot_type='assistive_gym_dual_stretch_native_order',use_videos=False)
    if not hasattr(ds,'finalize'):raise RuntimeError('requires modern LeRobot v3 writer')
    for ei in range(len(data.ranges)):
        for frame in data.episode(ei):ds.add_frame(frame)
        ds.save_episode()
    ds.finalize()
    # No push_to_hub or model initialization.
    check=LeRobotDataset(repo_id=repo_id,root=out,download_videos=False)
    if len(check)!=len(data):raise RuntimeError('LeRobot converted length mismatch')
    print('saved and reopened local v3 dataset:',len(check),'frames')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--data',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--repo-id');p.add_argument('--with-grip-force',action='store_true')
    a=p.parse_args();repo_id=a.repo_id or ('local/assistive-gym-care-pilot-force' if a.with_grip_force else 'local/assistive-gym-care-pilot-noforce');convert(a.data,a.out,repo_id,a.with_grip_force)
