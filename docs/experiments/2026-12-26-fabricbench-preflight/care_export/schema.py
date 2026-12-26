"""Strict intermediate contract for a dual native Stretch cloth-policy demonstration.

This is deliberately NOT a fabricated LeRobot v3 layout or Piper action adapter.
Images are local PNG bytes in an Arrow Binary column; the optional official writer
can convert validated frames to its own format when LeRobot is installed.
"""
import hashlib
import json
from pathlib import Path

import numpy as np
import pyarrow as pa

SOURCE_SHA = 'bf9833666927a14460e495183449c11000d7a835'
SEEDS = (441000, 441003)
WAY = 'ours|chin=0.06|wrong=0.02|sees=0.01'
TASK = "Lay the towel over the person's lower legs."
HEIGHT=WIDTH=256
FPS=10
DT=0.01
SUBSTEPS=10
MAX_TICKS=420
SCHEMA_VERSION='care-demo-arrow-v1'
CAMERAS = {
    'observation.images.overhead': {'lookat_m':[-0.15,-0.2,.8],'distance_m':2.5,'azimuth_deg':90,'elevation_deg':-89},
    'observation.images.oblique': {'lookat_m':[-0.15,-0.1,.85],'distance_m':2.2,'azimuth_deg':35,'elevation_deg':-28},
}
SERVO_JOINTS=(('joint_right_wheel','rad'),('joint_left_wheel','rad'),('joint_lift','m'),
              ('joint_arm_l3','m'),('joint_arm_l2','m'),('joint_arm_l1','m'),('joint_arm_l0','m'),('joint_wrist_yaw','rad'))
STATE_FIELDS=[]
for prefix in ('robot/','robot2/'):
    STATE_FIELDS.extend((prefix+name,unit) for name,unit in SERVO_JOINTS)
    STATE_FIELDS.extend((prefix+'base_com_'+coord,'m') for coord in 'xyz')
    STATE_FIELDS.extend((prefix+'base_com_quat_'+coord,'unit_quaternion_wxyz') for coord in 'wxyz')
    STATE_FIELDS.extend((prefix+'grasp_center_world_'+coord,'m') for coord in 'xyz')
    STATE_FIELDS.append((prefix+'equality_grip_active','boolean_0_1'))
STATE_SIZE=len(STATE_FIELDS)
ACTION_FIELDS=[(prefix+name,'normalized_-1_1',scale,unit)
               for prefix in ('robot/','robot2/')
               for name,scale,unit in [('bed_forward',.3,'m/s (+y world)'),('side_offset',.1,'m (+x world)'),('up_offset',.1,'m (+z world)')]]
ACTION_FIELDS.append(('release_both','-1=hold,+1=release',1,'boolean_signed'))
ACTION_SIZE=len(ACTION_FIELDS)
FORCE_KEYS=('hand0_grip_n','hand1_grip_n','cloth_person_n','robot_person_n','robot_bed_n','inter_robot_n')
FORCE_OBS_FIELDS=(('robot/grip_pull_n','N'),('robot2/grip_pull_n','N'),('grip_force_valid','boolean_0_1'))

FRAME_SCHEMA=pa.schema([
    ('index',pa.int64()),('episode_index',pa.int64()),('frame_index',pa.int64()),('task_index',pa.int64()),('timestamp',pa.float64()),
    ('observation.state',pa.list_(pa.float32(),STATE_SIZE)),('action',pa.list_(pa.float32(),ACTION_SIZE)),
    *[(name,pa.binary()) for name in CAMERAS],
])
PRE_SCHEMA=pa.schema([('episode_index',pa.int64()),('frame_index',pa.int64()),('timestamp',pa.float64()),('valid',pa.bool_()),
                     *[(name,pa.float64()) for name in FORCE_KEYS]])
STEP_SCHEMA=pa.schema([('episode_index',pa.int64()),('substep_index',pa.int64()),('timestamp',pa.float64()),
                      *[(name,pa.float64()) for name in FORCE_KEYS]])


def file_sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1<<20),b''): h.update(block)
    return h.hexdigest()


def json_write(path,data):
    with Path(path).open('x') as f:
        json.dump(data,f,indent=2,allow_nan=False);f.write('\n')


def valid_action(order):
    a=np.asarray(order)
    if a.shape!=(ACTION_SIZE,) or a.dtype.kind not in 'fiu' or not np.isfinite(a).all() or np.any(abs(a)>1) or a[6] not in (-1,1):
        raise ValueError('invalid native seven-channel order')
    return a.astype(np.float32)


def canonical_features(with_grip_force=False):
    """Feature declaration for LeRobotDataset.create, not a v3 serialization."""
    fields=STATE_FIELDS+list(FORCE_OBS_FIELDS if with_grip_force else ())
    return {'observation.state':{'dtype':'float32','shape':(len(fields),),'names':[k for k,_ in fields]},
            'action':{'dtype':'float32','shape':(ACTION_SIZE,),'names':[k for k,*_ in ACTION_FIELDS]},
            **{name:{'dtype':'image','shape':(HEIGHT,WIDTH,3),'names':['height','width','channels']} for name in CAMERAS}}
