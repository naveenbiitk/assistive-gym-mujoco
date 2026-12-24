"""People for the gown: each number is one person with their own body, impairment and arms (card 359)."""
import numpy as np

from assistive_mujoco.envs.human_params import DRESSING_POSE

# how the person holds their arms, degrees: away from the side, forward and up, elbow bent
POSES = {'usual': (45.0, 0.0, 90.0),                # the dressing task's, on both arms: elbows out, hands 0.75 m apart
         'forward': (10.0, 60.0, 45.0),             # both arms forward, hands about as far apart as the shoulders, forearms up
         'straight': (10.0, 60.0, 15.0),            # both arms stretched out in front, a little down
         'level': (10.0, 80.0, 15.0)}               # the same, higher
SPREAD = 8.0                                        # degrees each angle differs from person to person, either way, each arm by itself


def pose_of(kind, rng=None):
    """(left, right) arm joints in rad, each in the left arm's terms."""
    out = []
    for _ in range(2):
        side, forward, bent = np.array(POSES[kind]) + (0 if rng is None else rng.uniform(-SPREAD, SPREAD, 3))
        out.append(dict(DRESSING_POSE, j_left_shoulder_x=np.radians(-side), j_left_shoulder_y=np.radians(-forward), j_left_elbow=np.radians(-bent)))
    return out


def person_of(number, kind='forward'):
    """(pose of the left arm, pose of the right, body height, limb and trunk thickness), the last two times the usual. Sex and impairment (none, limited
    movement, weakness, tremor) are the scene's own draw from the same number."""
    rng = np.random.default_rng([359, number])
    left, right = pose_of(kind, rng)
    return left, right, float(rng.uniform(0.92, 1.08)), float(rng.uniform(0.9, 1.15))
