"""tools/over_hand/many.py for the elbows that are bent further (hub card #524): the same start for every method, and three things more.

    ASSISTIVE_FRICTION=true ASSISTIVE_CLOTH_SKIN=arm ASSISTIVE_WRIST=measured python -m tools.bent_elbows.many --people 650010 --clear 30 --more friction=0.65 --methods "script, both ends|slow=0.03;script, both ends|slow=0.03|later=0.4" --out rows.csv

``|later=0.4`` behind a method: the robot begins 0.4 s later, from the same start. The sleeve that hangs on the arm and an arm that trembles are then at another moment of their movement (card #518 found that this decides in sleeve on).
ASSISTIVE_CLOTH_THICK=5: a sleeve 5 mm thick instead of 10 (real ones have about 1), for asking how much of a press in the elbow's inside is the cloth's own thickness.
ASSISTIVE_CLOTH_MESH=2 (with ``--step 0.00125``) and ASSISTIVE_HANG, ASSISTIVE_AIR: card #518's finer sleeve and its start.
"""
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

from tools.over_hand import many, run                                      # noqa: E402
from tools.sleeve_mesh import air, mesh                                    # noqa: E402

mesh.install()
air.install()
if os.environ.get('ASSISTIVE_CLOTH_THICK'):
    from assistive_mujoco.envs.agents.sleeve import Sleeve
    Sleeve.RADIUS = float(os.environ['ASSISTIVE_CLOTH_THICK']) / 2000
inner = run.one


def one(job):
    from tools.sleeve_off import run as off
    *first, name, person = job
    parts = name.split('|')
    later = sum(float(x[6:]) for x in parts if x.startswith('later='))
    plain = '|'.join(x for x in parts if not x.startswith('later='))
    ready = off.ready

    def then_wait(u, *a, **k):
        t = ready(u, *a, **k)
        for _ in range(round(10 * later)):
            u.step([0.0] * u.action_robot_len)
        return t
    off.ready = then_wait
    try:
        return dict(inner((*first, plain, person)), method=name)
    finally:
        off.ready = ready


run.one = one


def alone(jobs, step, friction, path):                                     # by this module's name, so that the new processes have ``one`` too
    many.person(jobs, step, friction, many.writes(path))


if __name__ == '__main__':
    from tools.bent_elbows import many as this
    many.alone = this.alone
    many.main()
