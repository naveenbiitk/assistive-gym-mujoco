"""How the belt goes on."""
import numpy as np
from scipy.interpolate import PchipInterpolator

DOT = [(.30, .085, .82), (.60, .125, .83), (.75, .145, .80), (.90, .145, .76), (1.05, .145, .75), (1.20, .145, .75), (1.35, .105, .77), (1.50, .095, .79),
       (1.80, .095, .79), (2.10, .100, .76), (2.40, .095, .76), (2.70, .095, .72), (3.00, .085, .71)]      # Dot's way: how far it is bent, its back's place, height
DOT_BACK, DOT_Z, DOT_LENGTH = 0.0487, 0.705, 0.88


def take(s, watch=None):
    if not s.move('settle', 0.9, watch=watch):
        return False
    s.taking = True
    ok = s.move('take', 1.5, (s.d.geom_xpos[s.pad] - [0, 0, 0.0001], np.tile([0, 0, 1.0], (len(s.pad), 1))), watch=watch)
    s.taking = False
    if ok and not s.d.eq_active[s.hold].all():
        s.why, ok = 'the belt was not taken', False
    return ok


def finish(s, z, watch=None, tight=30.0, pull=150.0):
    """Tighten, let go, hands away, wait, then pull on the handles and stop pulling."""
    if tight and not s.tighten(tight, z, watch=watch):
        return None
    away = s.off() if s.d.eq_active[s.hold].any() else None
    s.let_go()
    if not s.move('hands away', 1.0, away, watch=watch) or not s.move('stays on', 4.0 if s.who['rules'] else 2.0, watch=watch):
        return None
    r = dict(before=s.looks(), during=None, after=None, snug=dict(s.now, tension=s.tension), short=s.short)
    if pull and len(s.handle):
        s.pulling = True
        if not s.move('pull', 2.0, pull=(0, pull), watch=watch) or not s.move('pull', 1.5, pull=(pull, pull), watch=watch):
            return dict(r, broke=True)
        r['during'], r['tension'], r['pressed'] = s.looks(), s.tension, dict(s.now)
        if not s.move('stop pulling', 0.7, pull=(pull, 0), watch=watch) or not s.move('stays on', 1.0, watch=watch):
            return dict(r, broke=True)
        r['after'] = s.looks()
    return r


def ours(s, more=None, watch=None):
    more = more or {}
    from plan import curve, way
    from scene import TABLE
    P, s.room = way(s)
    if not take(s, watch) or not s.move('lift', 1.2, s.flat(TABLE[0], TABLE[1], 0.78, 0), watch=watch):
        return None
    line, look, h = curve(s, *P[0])
    if not s.move('turn it upright', 1.3, s.sheet(line + [TABLE[0], 0], look, h), watch=watch) or not s.move('in behind the back', 4.0, s.sheet(*curve(s, *P[0])), watch=watch):
        return None
    knots = PchipInterpolator(np.linspace(0, 1, len(P)), P)

    def along(u):
        return s.sheet(*curve(s, *knots(u)))
    if not s.move('round the waist', more.get('round', 10.0), along, watch=watch):
        return None
    s.closing = True
    ok = s.move('close the buckle', 2.0, s.closed(s.waist_z + more.get('high', 0.0)), watch=watch) and (s.d.eq_active[s.buckle] or s.move('close the buckle', 0.5, watch=watch))
    if ok and more.get('press', 1) and not s.d.eq_active[s.buckle]:    # the two halves can stop a hair apart: press them together
        ok = s.move('close the buckle', 1.5, s.closed(s.waist_z + more.get('high', 0.0), 0.0235 - 0.012), watch=watch)
    s.closing = False
    if not ok or not s.d.eq_active[s.buckle]:
        s.why = s.why or 'the buckle did not close %s' % getattr(s, 'last_try', '')
        return None
    return finish(s, s.waist_z + more.get('high', 0.0), watch, more.get('tight', 30.0), more.get('pull', 150.0))


def dots(s, look, more=None, watch=None):
    """Dot's way (dot-tasks PR 92, wheelchair.py, side route). ``look``: moved to where this person's back and waist are."""
    from scene import TABLE
    more = more or {}
    dy, dz = (s.back_y - DOT_BACK, s.waist_z - DOT_Z) if look else (0.0, 0.0)
    if not take(s, watch) or not s.move('lift', 1.4, s.flat(TABLE[0], TABLE[1], 0.78, 0), watch=watch) or not s.move('turn it upright', 1.5, s.flat(TABLE[0], 0.075, 0.82 + dz, 1), watch=watch):
        return None
    if not s.move('in behind the back', 4.0, s.flat(0, 0.075 + dy, 0.82 + dz, 1), watch=watch):
        return None
    for th, back, z in DOT:
        if not s.move('round the waist', 1.5, s.arc(th, back + dy, z + dz), watch=watch):
            return None
    s.closing = True                                                   # Dot closes a circle: its middle 11 cm in front of the back, its ends pressed together
    ok = s.move('close the buckle', 2.0, s.arc(3.074, DOT_BACK + dy - 0.1097 + s.belt['length'] / 6.148, DOT_Z + dz), watch=watch)
    s.closing = False
    if not ok or not s.d.eq_active[s.buckle]:
        s.why = s.why or 'the buckle did not close'
        return None
    return finish(s, None, watch, 0.0, more.get('pull', 150.0))
