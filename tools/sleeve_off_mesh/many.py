"""tools/bent_elbows/many.py, every method unchanged, with the hand's hold for any mesh and the repaired contact (hub card #528).

    ASSISTIVE_FRICTION=true ASSISTIVE_CLOTH_SKIN='arm, shared' ASSISTIVE_WRIST=measured ASSISTIVE_CLOTH_MESH=2 ASSISTIVE_GRAB=bar python -m tools.sleeve_off_mesh.many --people 650000 --clear 30 --step 0.00125 --methods "script, both ends|slow=0.03" --out rows.csv

ASSISTIVE_CLOTH_SKIN='arm, shared': card #518's repair (tools/skin_contact/spots.py); ASSISTIVE_GRAB=bar: bar.py. The column ``skin`` names the contact, ``raw`` the mesh and the hold.
"""
import json
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

from tools.over_hand import many, run                                      # noqa: E402
from tools.sleeve_mesh import air, mesh                                    # noqa: E402
from tools.sleeve_off_mesh import bar                                      # noqa: E402

mesh.install()
air.install()
bar.install()                                                              # before card #524's own, which is for the mesh twice as fine alone

from tools.bent_elbows import many as bent                                 # noqa: E402  ('|later=')

inner = run.one


def one(job):
    r = inner(job)
    return dict(r, raw=json.dumps(dict(json.loads(r['raw']) if r.get('raw') else {}, mesh=mesh.chosen(), grab=os.environ.get('ASSISTIVE_GRAB', '')), default=float))


run.one = one


def alone(jobs, step, friction, path):                                     # by this module's name, so that the new processes have all of it
    bent.alone(jobs, step, friction, path)


if __name__ == '__main__':
    from tools.sleeve_off_mesh import many as this
    many.alone = this.alone
    many.main()
