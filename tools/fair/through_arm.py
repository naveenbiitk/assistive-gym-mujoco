"""Duet's count of sleeves that pass through the arm (tools/firm_contacts/through.py, card 512), with the same sum done for all pieces of a ring at once: about ten times faster.

    ASSISTIVE_FRICTION=true python -m tools.fair.through_arm --task "sleeve on" --people 604000-604099 --methods "way, by the elbow" --workers 8 --out rows.csv

ASSISTIVE_CLOTH_SKIN=arm: with the contact that gives way like a person (tools/skin_contact/skin.py, card 513); then --step 0.0025.
ASSISTIVE_CLOTH_SKIN="arm, shared": the same stiffness, but a point presses once, however many triangles meet there and however fast it slides (tools/skin_contact/spots.py, card 518).
ASSISTIVE_WRIST=measured: a person with a wrist (card 517).
ASSISTIVE_GRAB=bar, with ASSISTIVE_CLOTH_MESH=2, sleeve off: the hand holds the edge between its three points as well (Duet, card 524).
ASSISTIVE_ROOM=arm,sleeve,start: the lowered arm leaves room for the sleeve, the sleeve fits the arm, and where the start fails it is made once more with more force (card 522, tools/sleeve_off/room.py).
Real US sizes: ASSISTIVE_SIZES=real ASSISTIVE_BODY=real ASSISTIVE_CHEST=measured, and ASSISTIVE_START=way for sleeve off. Used people only: it refuses the locked ones.
"""
import os

import numpy as np

from tools.firm_contacts import through as count
from tools.skin_contact import skin
from tools.skin_contact.meter import install

install()                                                                 # does nothing to a scene unless ASSISTIVE_CLOTH_SKIN is set


def through(loop, line):
    """As tools/dressing_path/ring.py: (net crossings, [(piece, place on it 0-1)]) of a line of points through the surface that spans the loop from its middle."""
    c = loop.mean(axis=0)
    P, Q = loop - c, np.roll(loop, -1, axis=0) - c
    n, net, at = np.cross(P, Q), 0, []
    for k, (a, b) in enumerate(zip(line[:-1], line[1:])):
        d, r = a - b, a - c
        det = n @ d
        ok = np.abs(det) >= 1e-15
        by = np.where(ok, det, 1.0)
        t, u, v = n @ r / by, np.cross(r, Q) @ d / by, np.cross(P, r) @ d / by
        for i in np.flatnonzero(ok & (t >= 0) & (t < 1) & (u >= 0) & (v > 0) & (u + v <= 1)):
            net += int(np.sign(det[i]))
            at.append((k, float(t[i])))
    return net, at


inner = count.one


def one(job):
    r = inner(job)
    return dict(r, contact=('skin, ' + skin.chosen() if skin.chosen() else r['contact']) + (', wrist' if os.environ.get('ASSISTIVE_WRIST') else '') + (', room: ' + os.environ['ASSISTIVE_ROOM'] if os.environ.get('ASSISTIVE_ROOM') else '') + (', mesh ' + os.environ['ASSISTIVE_CLOTH_MESH'] if os.environ.get('ASSISTIVE_CLOTH_MESH', '1') not in ('', '1') else '') + (', ' + os.environ['ASSISTIVE_GRIP'] if os.environ.get('ASSISTIVE_GRIP') else '') + (', held as a ' + os.environ['ASSISTIVE_GRAB'] if os.environ.get('ASSISTIVE_GRAB') else ''))


count.through, count.one = through, one
if os.environ.get('ASSISTIVE_CLOTH_MESH', '1') not in ('', '1'):                # the sleeve on a finer mesh (card #518); the count sees the old points only
    from tools.sleeve_mesh import mesh
    mesh.install()
    from tools.bent_elbows import bar                                      # ASSISTIVE_GRAB=bar: in sleeve off the hand holds the edge between its points too, as on today's mesh (Duet, card 524)
    bar.install()
if os.environ.get('ASSISTIVE_STOP'):                                             # a run ends when the method has asked for no move for so many seconds (card #518)
    from tools.sleeve_mesh.run import stop_early
    stop_early()

if __name__ == '__main__':
    assert 'arm=' not in os.environ.get('ASSISTIVE_MORE', ''), 'another kind of arm goes into ASSISTIVE_ARM here, e.g. limits=0.5; in ASSISTIVE_MORE it would be left out without a word (card 517)'
    count.main()
