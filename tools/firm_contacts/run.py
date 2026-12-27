"""The one command (tools/compare/run.py), every method unchanged, with other contacts of the cloth (hub card #512).

    ASSISTIVE_FRICTION=true ASSISTIVE_CLOTH_CONTACT=0.999 python -m tools.firm_contacts.run --task bib --methods "follows;script, repaired" --scene final --people 446000-446029 --workers 4 --out rows.csv

Same arguments, same rows. The column ``raw`` also holds how deep the cloth was in the person. In sleeve off the depth counts from where the sleeve begins to come off.
"""
import json
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

from tools.compare import run as command                                   # noqa: E402
from tools.firm_contacts import finer                                     # noqa: E402
from tools.firm_contacts.contact import METER, NAME, install               # noqa: E402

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
    r['raw'] = json.dumps(dict(raw, contact=os.environ.get(NAME, ''), mesh=finer.chosen(), **METER.row()), default=float)
    return r


def several(jobs):
    return [one(j) for j in jobs]


command.several = several

if __name__ == '__main__':
    assert os.environ.get('ASSISTIVE_FRICTION') == 'true'
    from tools.firm_contacts import run                                    # the workers find ``several`` by this module's name
    command.several = run.several
    command.main()
