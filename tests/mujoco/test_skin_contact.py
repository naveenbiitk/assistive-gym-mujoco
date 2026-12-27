"""Cloth contacts that give way like a person (hub card #513): the depth is the wanted one, also for the points in the hand and on a finer mesh."""
import pytest

from tools.skin_contact.plain import one
from tools.skin_contact.skin import BODIES


@pytest.mark.parametrize('kind', ['arm', 'bone'])
@pytest.mark.parametrize('mesh', [1, 2])
@pytest.mark.parametrize('test, load', [('flat', 0.5), ('held', 100.0)])
def test_depth(monkeypatch, kind, mesh, test, load):
    monkeypatch.setenv('ASSISTIVE_FRICTION', 'true')
    bed, line = BODIES[kind]
    r = one(('sleeve', test, mesh, kind, 1.0, load))
    assert r['depth_mm'] == pytest.approx(1e6 / bed if test == 'flat' else 1000 * load / line, rel=0.1)
    assert r['trembles'] < 0.01
