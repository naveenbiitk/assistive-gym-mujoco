"""Sleeve off, counted by where the sleeve leaves the arm, with contacts that give way like a measured arm (hub card #516).

    ASSISTIVE_FRICTION=true ASSISTIVE_CLOTH_SKIN=arm python -m tools.over_hand.run --task "sleeve off" --step 0.0025 --methods "script, softly|slow=0.03" --people 446000-446029 --workers 4 --out rows.csv

The one command (tools/compare/run.py), every method unchanged, with card #513's contact and meter. ``good`` and ``good15`` are the new count: the task's own rule, and at most one of the sleeve's nine rings
lost the arm more than 5 cm from the finger tips (hub card #512, the laptop's rule). ``raw`` keeps the old count (``old10``, ``old15``), the places (``left_at_cm``, shoulder end first, 'on': still on, '-': was
never on) and how many were ``through``. OVER_HAND_TRACE=FOLDER writes what happened in every 0.1 s, for looking (tools/over_hand/look.py).
"""
import json
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

from tools.compare import run as command                                   # noqa: E402
from tools.over_hand.count import MOST, RINGS, install                     # noqa: E402
from tools.skin_contact import run as skinned                              # noqa: E402

install()


def one(job):
    from tools.sleeve_off import run as off
    ready, RINGS.u = off.ready, None

    def then_watch(u, *a, **k):
        t = ready(u, *a, **k)
        RINGS.begin(u, t)
        return t
    off.ready = then_watch
    try:
        r = skinned.one(job)
    finally:
        off.ready = ready
    if RINGS.u is None:                                                    # the run did not come to its start
        return r
    places, through = RINGS.end()
    if RINGS.trace:
        os.makedirs(RINGS.trace, exist_ok=True)
        with open('%s/%s_%s.json' % (RINGS.trace, job[-1], ''.join(x if x.isalnum() else '_' for x in job[3])[:80]), 'w') as f:
            json.dump(RINGS.rows, f)
    raw = dict(json.loads(r['raw']) if r.get('raw') else {}, old10=int(r['good'] or 0), old15=int(r['good15'] or 0), through=through, left_at_cm=' '.join(map(str, places)))
    ok = through <= MOST
    return dict(r, good=int(ok and int(r['good'] or 0)), good15=int(ok and int(r['good15'] or 0)), raw=json.dumps(raw, default=float))


def several(jobs):
    return [one(j) for j in jobs]


command.several = several

if __name__ == '__main__':
    assert os.environ.get('ASSISTIVE_FRICTION') == 'true'
    from tools.over_hand import run                                        # the workers find ``several`` by this module's name
    command.several = run.several
    command.main()
