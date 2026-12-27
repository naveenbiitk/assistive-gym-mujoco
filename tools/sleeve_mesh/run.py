"""The one command (tools/compare/run.py), every method unchanged, with the sleeve on a finer mesh and any contact of #512 or #513 (hub card #518).

    ASSISTIVE_FRICTION=true ASSISTIVE_CLOTH_SKIN=arm ASSISTIVE_WRIST=measured ASSISTIVE_CLOTH_MESH=2 python -m tools.sleeve_mesh.run --task "sleeve on" --step 0.0025 --methods "way, by the elbow" --people 446000-446029 --workers 4 --out rows.csv
"""
import json
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

from tools.compare import run as command                                   # noqa: E402
from tools.skin_contact import run as skins                                # noqa: E402  (installs #513's contact and its meter)
from tools.sleeve_mesh import mesh                                         # noqa: E402

mesh.install()
inner = skins.one


def one(job):
    r = inner(job)
    raw = json.loads(r['raw']) if r.get('raw') else {}
    r['raw'] = json.dumps(dict(raw, mesh=mesh.chosen(), wrist=os.environ.get('ASSISTIVE_WRIST', '')), default=float)
    return r


def several(jobs):
    return [one(j) for j in jobs]


if __name__ == '__main__':
    assert os.environ.get('ASSISTIVE_FRICTION') == 'true'
    from tools.sleeve_mesh import run                                      # the workers find ``several`` by this module's name
    command.several = run.several
    command.main()
