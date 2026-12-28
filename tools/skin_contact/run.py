"""The one command (tools/compare/run.py), every method unchanged, with cloth contacts that give way like a person (hub card #513).

    ASSISTIVE_FRICTION=true ASSISTIVE_CLOTH_SKIN=arm python -m tools.skin_contact.run --task "sleeve on" --step 0.0025 --methods "way, by the elbow" --people 446000-446029 --workers 4 --out rows.csv

ASSISTIVE_CLOTH_SKIN: empty (today's contacts) or a kind of ``skin.BODIES``. ASSISTIVE_CLOTH_MESH=2: every triangle of the cloth cut into four (card #512's finer.py; then half the step again). The column ``raw`` also says how deep the cloth was in the person (mm), as card #512's tool does: the deepest point, the mean
weighted by force, and for the moment of the hardest press its force (N), its depth and whether it was a point of the cloth's edge.
"""
import json
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

from tools.compare import run as command                                   # noqa: E402
from tools.firm_contacts import finer                                     # noqa: E402
from tools.skin_contact import skin                                        # noqa: E402
from tools.skin_contact.meter import METER, install                        # noqa: E402

install()
finer.install()
inner = command.one


def one(job):
    from tools.sleeve_off import run as off
    ready = off.ready

    def then_clear(*a, **k):
        r = ready(*a, **k)
        METER.clear()
        return r
    off.ready = then_clear
    METER.clear()
    try:
        r = inner(job)
    finally:
        off.ready = ready
    raw = json.loads(r['raw']) if r.get('raw') else {}
    r['raw'] = json.dumps(dict(raw, skin=skin.chosen(), bed=os.environ.get('ASSISTIVE_BED', ''), mesh=finer.chosen(), **METER.row()), default=float)
    return r


def several(jobs):
    return [one(j) for j in jobs]


command.several = several

if __name__ == '__main__':
    assert os.environ.get('ASSISTIVE_FRICTION') == 'true'
    from tools.skin_contact import run                                     # the workers find ``several`` by this module's name
    command.several = run.several
    command.main()
