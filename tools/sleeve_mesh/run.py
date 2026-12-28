"""The one command (tools/compare/run.py), every method unchanged, with the sleeve on a finer mesh and any contact of #512 or #513 (hub card #518).

    ASSISTIVE_FRICTION=true ASSISTIVE_CLOTH_SKIN=arm ASSISTIVE_WRIST=measured ASSISTIVE_CLOTH_MESH=2 python -m tools.sleeve_mesh.run --task "sleeve on" --step 0.0025 --methods "way, by the elbow" --people 446000-446029 --workers 4 --out rows.csv
"""
import json
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                         # noqa: E402

from tools.compare import run as command                                   # noqa: E402
from tools.skin_contact import run as skins                                # noqa: E402  (installs #513's contact and its meter)
from tools.sleeve_mesh import air, mesh                                    # noqa: E402

mesh.install()
air.install()


def stop_early():
    """ASSISTIVE_STOP=2: a run ends when the method has asked for no move at all for so many seconds, not after 30 s. Saves more than half of the time; on today's mesh checked against the whole runs.
    ASSISTIVE_UNTIL=70: every run ends after 70 control steps (7 s). For the hardest press alone, where a whole run says when it came; such a run's verdict means nothing."""
    from assistive_mujoco.envs.dressing import DressingEnv
    seconds = float(os.environ.get('ASSISTIVE_STOP') or 0)
    until = int(os.environ.get('ASSISTIVE_UNTIL') or 0)
    if not (seconds or until) or getattr(DressingEnv, 'stops', None):
        return
    step, reset = DressingEnv.step, DressingEnv.reset

    def step_or_stop(self, action):
        obs, reward, term, trunc, info = step(self, action)
        self.idle = 0 if np.any(action) else getattr(self, 'idle', 0) + 1
        self.gone += 1
        return obs, reward, term, trunc or bool(seconds and self.idle >= 10 * seconds) or self.gone == until, info

    def begin(self, **k):
        self.idle = self.gone = 0
        return reset(self, **k)
    DressingEnv.step, DressingEnv.reset, DressingEnv.stops = step_or_stop, begin, True


stop_early()
inner = skins.one


def one(job):
    r = inner(job)
    raw = json.loads(r['raw']) if r.get('raw') else {}
    r['raw'] = json.dumps(dict(raw, mesh=mesh.chosen(), air=air.chosen(), hang=os.environ.get('ASSISTIVE_HANG', ''), wrist=os.environ.get('ASSISTIVE_WRIST', '')), default=float)
    return r


def several(jobs):
    return [one(j) for j in jobs]


if __name__ == '__main__':
    assert os.environ.get('ASSISTIVE_FRICTION') == 'true'
    from tools.sleeve_mesh import run                                      # the workers find ``several`` by this module's name
    command.several = run.several
    command.main()
