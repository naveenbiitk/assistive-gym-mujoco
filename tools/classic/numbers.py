"""The numbers of the simple controllers. Chosen on used people only; every try is in results/practice_*.csv (card 390)."""
import json
import os

with open(os.path.join(os.path.dirname(__file__), 'mean_person.json')) as f:
    MEAN = json.load(f)                                                 # the mean of used people, for the fixed path (means.py)

#: m, m/s, N/m, s and N. The compliance's three are used only by the hand that gives way.
SOFT = dict(stiff=150.0, slow=0.3, dead=0.5)
FIRST = {
    'sleeve on': dict(speed=0.06, front=0.03, past=0.0, higher=0.0, end=0.9, **SOFT),
    'sleeve off': dict(cuff=1.0, speed=0.10, over=0.06, high=0.03, steps=240.0, **SOFT),      # steps: of 0.1 s, the most for the pull (run.STEPS); a slower hand needs more (card 463)
    'blanket': dict(speed=0.10, taut=0.04, lay=0.20, spread=0.03, above=0.15, before=0.0, **SOFT),
    'towel': dict(speed=0.10, taut=0.08, lay=0.20, spread=0.03, above=0.15, before=0.0, chin=0.05, **SOFT),
    'bib': dict(speed=0.10, beside=0.13, high=0.09, behind=0.10, down=0.0, **SOFT),
}
BEST = {                                                                # (task, method): what practice chose (search.py)
    ('bib', 'follows'): dict(speed=0.09047, beside=0.1395, high=0.1337, behind=0.1286, down=0.006655),      # card 433, tools/fair/search_on.py: searched until more search brought nothing; so are the other lines with this number
    ('towel', 'follows'): dict(speed=0.0844, taut=0.0311, lay=0.314, spread=0.051, above=0.137, before=-0.00266, chin=0.0762),
    ('sleeve on', 'follows'): dict(speed=0.1825, front=0.06367, past=0.2054, higher=-0.0004233, end=0.9872),      # card 433, at a physics step of 0.005 s
    ('blanket', 'follows, looks'): dict(speed=0.1749, taut=0.006974, lay=0.1711, spread=-0.07339, above=0.3092, before=0.07397),      # card 433
    ('towel', 'follows, looks'): dict(speed=0.05867, taut=0.005531, lay=0.2337, spread=-0.03927, above=0.1663, before=-0.009385, chin=0.05305),      # card 433
    ('towel', 'follows, looks', 'chest'): dict(speed=0.1078, taut=0.06108, lay=0.2852, spread=-0.04945, above=0.1011, before=-0.02426, chin=0.091),      # card 433: the chest by itself, as the script has it since card 424
    ('sleeve off', 'follows'): dict(cuff=1.0, speed=0.07371, over=0.1229, high=0.1388),                  # card 433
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

#: Card 432: the simple controllers searched on dry and on moist skin at once (tools/moist_skin/search.py): 'follows, both skins' and 'follows, looks, both skins'.
BOTH_SKINS = {
    'sleeve on': 'speed=0.1659|front=0.05735|past=0.2272|higher=-0.01637|end=1.073',
    'sleeve off': 'speed=0.05367|over=0.138|high=0.2767',
    'towel': 'speed=0.05156|taut=0.02263|lay=0.2919|spread=-0.06655|above=0.1593|before=-0.04076|chin=0.0515',
}


#: Card 463: the hand that gives way in sleeve off, searched on both skins at a physics step of 0.005 s: 'gives way, both skins'.
YIELDS_BOTH = 'speed=0.018|over=0.138|high=0.56|stiff=60|steps=700'

def numbers(task, method, change=None, place=None):
    """``change``: 'speed=0.08|past=0.1' for practice. ``place``: the towel's part of the body, which can have its own numbers, as it has in the script (card 433)."""
    v = dict(FIRST[task], **BEST.get((task, 'follows' if method in ('gives way', 'follows, looks') else method), {}))      # the hand that gives way goes the same path as 'follows'
    v.update(BEST.get((task, method), {}))
    v.update(BEST.get((task, method, place), {}))
    v.setdefault('damper', 0.0)                                         # m, card 428: 'damper=0.03' for a part of the robot that comes close only slowly; 'slow' is the hand that gives way
    for m in filter(None, (change or '').split('|')):
        k, x = m.split('=')
        assert k in v, k
        v[k] = float(x)
    return v
