"""SMPL body shapes and poses from the user's own files, without chumpy, torch or smplx.

The SMPL model is licensed by its authors (https://smpl.is.tue.mpg.de) and is not part of this
repository; neither may anything computed from it be committed. Give the path of a
``SMPL_{MALE,FEMALE,NEUTRAL}.pkl`` (or an ``.npz`` with the same keys) or set ``SMPL_MODEL``.

SMPL's axes: x to the person's left, y up (pelvis to head), z to the front; metres; the rest pose is
a T with the palms down.
"""
import codecs
import functools
import os
import pickle
import zipfile
import zlib
from dataclasses import dataclass
from typing import Optional, Tuple

import numpy as np
import scipy.sparse

MODEL_ENV_VAR = 'SMPL_MODEL'

JOINTS: Tuple[str, ...] = (
    'pelvis', 'left_hip', 'right_hip', 'spine1', 'left_knee', 'right_knee', 'spine2', 'left_ankle', 'right_ankle',
    'spine3', 'left_foot', 'right_foot', 'neck', 'left_collar', 'right_collar', 'head', 'left_shoulder',
    'right_shoulder', 'left_elbow', 'right_elbow', 'left_wrist', 'right_wrist', 'left_hand', 'right_hand')
PARENTS: Tuple[int, ...] = (-1, 0, 0, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 9, 9, 12, 13, 14, 16, 17, 18, 19, 20, 21)


# ------------------------------------------------------------------ reading old pickles safely
class _State:
    """Stands in for a class of an old pickle: keeps the state, runs none of the class's code."""

    def __init__(self, *args, **kwargs):
        pass

    def __setstate__(self, state):
        self.__dict__.update(state)


class _Ch(_State):
    def value(self):
        return np.asarray(self.__dict__['x'])


class _Select(_State):
    """chumpy.reordering.Select: ``a.ravel()[idxs]``, reshaped."""

    def value(self):
        out = _plain(self.__dict__['a']).ravel()[np.asarray(self.__dict__['idxs'])]
        shape = self.__dict__.get('preferred_shape')
        return out if shape is None else out.reshape(shape)


class _Csc(_State):
    def value(self):
        s = self.__dict__
        out = scipy.sparse.csc_matrix((s['data'], s['indices'], s['indptr']), shape=s.get('_shape', s.get('shape')))
        out.check_format(full_check=True)      # bad indices would read outside the arrays
        return out


def _plain(x):
    return x.value() if isinstance(x, _State) else np.asarray(x)


class _Unpickler(pickle.Unpickler):
    """Builds NumPy arrays and the stand-ins above and refuses every other name. That keeps a pickle from
    calling anything else, but NumPy does not promise to survive a hostile array: use files you trust."""
    STANDINS = {('chumpy.ch', 'Ch'): _Ch, ('chumpy.reordering', 'Select'): _Select,
                ('scipy.sparse.csc', 'csc_matrix'): _Csc, ('scipy.sparse._csc', 'csc_matrix'): _Csc}
    # NumPy's own rebuilding functions, under their names in NumPy 1 and 2
    ALLOWED = {('numpy', 'ndarray'): np.ndarray, ('numpy', 'dtype'): np.dtype, ('_codecs', 'encode'): codecs.encode,
               ('__builtin__', 'set'): set, ('builtins', 'set'): set}
    for _core in ('numpy.core.', 'numpy._core.'):
        ALLOWED[(_core + 'multiarray', '_reconstruct')] = np.zeros(1).__reduce__()[0]
        ALLOWED[(_core + 'multiarray', 'scalar')] = np.float64(0).__reduce__()[0]
        ALLOWED[(_core + 'numeric', '_frombuffer')] = np.zeros(1).__reduce_ex__(5)[0]

    def find_class(self, module, name):
        if (module, name) in self.STANDINS:
            return self.STANDINS[(module, name)]
        if (module, name) in self.ALLOWED:
            return self.ALLOWED[(module, name)]
        raise pickle.UnpicklingError('%s.%s is not allowed in an SMPL file' % (module, name))


def _read(path: str) -> dict:
    if path.endswith('.npz'):
        with np.load(path, allow_pickle=False) as f:
            return {k: f[k] for k in f.files}
    with open(path, 'rb') as f:
        return _Unpickler(f, encoding='latin1').load()


def _bad_file_is_value_error(load):
    """A damaged or foreign file fails in many ways; callers see one."""
    @functools.wraps(load)
    def wrapped(path=None, *args, **kwargs):
        try:
            return load(path, *args, **kwargs)
        except (pickle.UnpicklingError, EOFError, KeyError, IndexError, AttributeError, TypeError,
                zipfile.BadZipFile, zlib.error) as e:
            raise ValueError('%s cannot be read as SMPL data: %s: %s' % (path, type(e).__name__, e)) from e
    return wrapped


# ------------------------------------------------------------------ shape
@dataclass(frozen=True)
class BodyShape:
    """A person in SMPL's rest pose: what the MuJoCo human is built from."""
    joints: np.ndarray       # (24, 3)
    vertices: np.ndarray     # (n, 3)
    part: np.ndarray         # (n,) the joint that moves each vertex most


@dataclass(frozen=True)
class SmplModel:
    v_template: np.ndarray   # (n, 3)
    shapedirs: np.ndarray    # (n, 3, number of betas)
    j_regressor: object      # (24, n), dense or sparse
    weights: np.ndarray      # (n, 24)

    def shape(self, betas=None) -> BodyShape:
        betas = np.zeros(0) if betas is None else np.asarray(betas, dtype=np.float64).ravel()
        if len(betas) > self.shapedirs.shape[2]:
            raise ValueError('%d betas, the model has %d' % (len(betas), self.shapedirs.shape[2]))
        v = self.v_template + self.shapedirs[:, :, :len(betas)] @ betas
        return BodyShape(joints=np.asarray(self.j_regressor @ v), vertices=v, part=self.weights.argmax(axis=1))


@_bad_file_is_value_error
def load_model(path: Optional[str] = None) -> SmplModel:
    path = path or os.environ.get(MODEL_ENV_VAR)
    if not path:
        raise FileNotFoundError('no SMPL model: pass its path or set %s (https://smpl.is.tue.mpg.de)' % MODEL_ENV_VAR)
    raw = _read(path)
    missing = {'v_template', 'shapedirs', 'J_regressor', 'weights', 'kintree_table'} - set(raw)
    if missing:
        raise ValueError('%s is not an SMPL model: no %s' % (path, ', '.join(sorted(missing))))
    v = _plain(raw['v_template']).astype(np.float64)
    parents = _plain(raw['kintree_table'])[0].astype(np.int64)
    if len(parents) != len(JOINTS) or tuple(parents[1:]) != PARENTS[1:]:
        raise ValueError('%s does not have the 24-joint SMPL skeleton (SMPL-H and SMPL-X are not supported)' % path)
    reg = _plain(raw['J_regressor'])
    model = SmplModel(v, _plain(raw['shapedirs']).astype(np.float64), reg, _plain(raw['weights']).astype(np.float64))
    n = len(v)
    if v.shape != (n, 3) or model.shapedirs.ndim != 3 or model.shapedirs.shape[:2] != (n, 3) or reg.shape != (24, n) or model.weights.shape != (n, 24):
        raise ValueError('%s: array sizes do not match' % path)
    values = reg.data if scipy.sparse.issparse(reg) else reg
    if not all(np.isfinite(a).all() for a in (v, model.shapedirs, model.weights, values)):
        raise ValueError('%s: not every number is finite' % path)
    return model


# ------------------------------------------------------------------ pose
@dataclass(frozen=True)
class SmplPose:
    body_pose: np.ndarray       # (23, 3) axis-angle of every joint but the pelvis, in its parent's frame
    global_orient: np.ndarray   # (3,) axis-angle of the pelvis in the bed frame: 0 is supine, head to +y
    betas: np.ndarray


# The fork's pose files hold the pelvis in a camera looking down at the bed (y down, z away from the
# camera); half a turn about x brings it to the bed frame (human_utils.set_global_orientation).
CAMERA_TO_BED = np.diag([1.0, -1.0, -1.0])


@_bad_file_is_value_error
def load_pose(path: str, camera_frame: bool = True) -> SmplPose:
    """A pose file of the fork: a pickle with ``body_pose`` (69 values, or 72 with three unused ones for
    the pelvis first), ``global_orient`` and ``betas``."""
    from scipy.spatial.transform import Rotation
    raw = _read(path)
    body = _plain(raw['body_pose']).astype(np.float64).ravel()
    if body.size == 72:
        body = body[3:]
    if body.size != 69:
        raise ValueError('%s: body_pose has %d values, expected 69 or 72' % (path, body.size))
    orient = _plain(raw['global_orient']).astype(np.float64).ravel()
    betas = _plain(raw['betas']).astype(np.float64).ravel()
    if orient.size != 3:
        raise ValueError('%s: global_orient has %d values, expected 3' % (path, orient.size))
    if not all(np.isfinite(a).all() for a in (body, orient, betas)):
        raise ValueError('%s: not every number is finite' % path)
    if camera_frame:
        orient = Rotation.from_matrix(CAMERA_TO_BED @ Rotation.from_rotvec(orient).as_matrix()).as_rotvec()
    return SmplPose(body.reshape(23, 3), orient, betas)
