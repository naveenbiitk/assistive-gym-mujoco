"""The numbers of the simple controllers. Chosen on used people only; every try is in results/practice_*.csv (card 390)."""
import json
import os

with open(os.path.join(os.path.dirname(__file__), 'mean_person.json')) as f:
    MEAN = json.load(f)                                                 # the mean of used people, for the fixed path (means.py)

#: m, m/s, N/m, s and N. The compliance's three are used only by the hand that gives way.
SOFT = dict(stiff=150.0, slow=0.3, dead=0.5)
FIRST = {
    'sleeve on': dict(speed=0.06, front=0.03, past=0.0, higher=0.0, end=0.9, **SOFT),
    'sleeve off': dict(cuff=1.0, speed=0.10, over=0.06, high=0.03, **SOFT),
    'blanket': dict(speed=0.10, taut=0.04, lay=0.20, spread=0.03, above=0.15, before=0.0, **SOFT),
    'towel': dict(speed=0.10, taut=0.08, lay=0.20, spread=0.03, above=0.15, before=0.0, chin=0.05, **SOFT),
    'bib': dict(speed=0.10, beside=0.13, high=0.09, behind=0.10, down=0.0, **SOFT),
}
BEST = {}                                                               # (task, method): what practice changed


def numbers(task, method, change=None):
    """``change``: 'speed=0.08|past=0.1' for practice."""
    v = dict(FIRST[task], **BEST.get((task, 'follows' if method == 'gives way' else method), {}))      # the hand that gives way goes the same path as 'follows'
    v.update(BEST.get((task, method), {}))
    for m in filter(None, (change or '').split('|')):
        k, x = m.split('=')
        assert k in v, k
        v[k] = float(x)
    return v
