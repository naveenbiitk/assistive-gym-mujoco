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
BEST = {                                                                # (task, method): what practice chose (search.py)
    ('bib', 'follows'): dict(speed=0.0972, beside=0.145, high=0.108, behind=0.139, down=0.00364),
    ('towel', 'follows'): dict(speed=0.0844, taut=0.0311, lay=0.314, spread=0.051, above=0.137, before=-0.00266, chin=0.0762),
    ('sleeve on', 'follows'): dict(speed=0.09231, front=0.04924, past=0.1481, higher=-0.00491, end=0.7891),      # card 414, tools/fair/tune.py: 960 runs of search
    ('blanket', 'follows, looks'): dict(speed=0.1517, taut=0.003814, lay=0.2333, spread=0.01672, above=0.0508, before=0.006287),      # card 414: 480 runs
    ('sleeve off', 'follows'): dict(cuff=1.0, speed=0.106, over=0.0777, high=0.075),
    ('blanket', 'follows'): dict(speed=0.173, taut=0.0206, lay=0.335, spread=0.0322, above=0.0774, before=-0.00629),
    ('bib', 'fixed'): dict(speed=0.114, beside=0.125, high=0.115, behind=0.111, down=0.0332),
    ('towel', 'fixed'): dict(speed=0.182, taut=0.0769, lay=0.321, spread=0.0183, above=0.141, before=-0.0178, chin=0.0447),
    ('sleeve on', 'fixed'): dict(speed=0.0922, front=0.0212, past=0.162, higher=-0.0146, end=1.05),
    ('sleeve off', 'fixed'): dict(cuff=1.0, speed=0.0754, over=0.0495, high=0.0582),
    ('blanket', 'fixed'): dict(speed=0.184, taut=0.00503, lay=0.294, spread=0.0561, above=0.148, before=-0.0225),
    ('bib', 'gives way'): dict(stiff=590.0, slow=0.221, dead=2.22),
    ('towel', 'gives way'): dict(stiff=517.0, slow=0.818, dead=1.66),
    ('sleeve on', 'gives way'): dict(stiff=176.0, slow=0.159, dead=0.583),
    ('sleeve off', 'gives way'): dict(stiff=167.0, slow=0.104, dead=1.04),
    ('blanket', 'gives way'): dict(stiff=251.0, slow=0.755, dead=2.21),
}


def numbers(task, method, change=None):
    """``change``: 'speed=0.08|past=0.1' for practice."""
    v = dict(FIRST[task], **BEST.get((task, 'follows' if method in ('gives way', 'follows, looks') else method), {}))      # the hand that gives way goes the same path as 'follows'
    v.update(BEST.get((task, method), {}))
    v.setdefault('damper', 0.0)                                         # m, card 428: 'damper=0.03' for a part of the robot that comes close only slowly; 'slow' is the hand that gives way
    for m in filter(None, (change or '').split('|')):
        k, x = m.split('=')
        assert k in v, k
        v[k] = float(x)
    return v
