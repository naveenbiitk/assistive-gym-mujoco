"""Convert recorded demo .npz files (smolvla_record.py) into a local LeRobotDataset for SmolVLA fine-tuning.

Run with the LeRobot environment. Frames are stored as images (no video codec needed).
"""
import argparse
import json
from pathlib import Path

import numpy as np
from lerobot.datasets.lerobot_dataset import LeRobotDataset

from smolvla_common import FPS, IMAGE_SIZE, TASK

CAMERA_KEY = 'observation.images.camera1'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('demos', type=Path)
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--repo-id', default='local/blanket_two_pull')
    a = p.parse_args()
    files = sorted(a.demos.glob('demo_*.npz'))
    if not files:
        raise SystemExit('no demos found')
    first = np.load(files[0])
    features = {
        CAMERA_KEY: dict(dtype='image', shape=(IMAGE_SIZE, IMAGE_SIZE, 3), names=['height', 'width', 'channels']),
        'observation.state': dict(dtype='float32', shape=(first['state'].shape[1],), names=None),
        'action': dict(dtype='float32', shape=(first['action'].shape[1],), names=None),
    }
    ds = LeRobotDataset.create(repo_id=a.repo_id, fps=FPS, features=features, root=a.root, use_videos=False,
                               robot_type='jaco_sim')
    kept = []
    for f in files:
        z = np.load(f)
        for img, s, act in zip(z['frames'], z['state'], z['action']):
            ds.add_frame({CAMERA_KEY: img, 'observation.state': s, 'action': act, 'task': TASK})
        ds.save_episode()
        kept.append(json.loads(str(z['meta']))['seed'])
    ds.finalize()
    print(json.dumps(dict(episodes=len(kept), seeds=kept, frames=int(ds.meta.total_frames))))


if __name__ == '__main__':
    main()
