"""The bib and the blanket on moist skin (card 415): the new ways are off by default, and the repaired bib keeps its magnets shut where the old one lost them."""
import pytest

from tools.bib_place.run import good, way_of
from tools.bib_place.scene import Bib, Way
from tools.thick_bodies.run import words


def test_names_of_the_ways():
    assert Way().over == 0.0
    assert words('|moist|higher', 'bib') == '|friction=0.65|over=0.1'
    assert words('|dry', 'blanket') == '|friction=0.45'
    assert words('|moist|softer', 'blanket').startswith('|friction=0.65|in_bed=True|clear=0.06|spread=-0.08')


@pytest.mark.parametrize('more, holds', [('', False), ('|over=0.1', True)])
def test_the_bib_on_moist_skin(monkeypatch, more, holds):
    monkeypatch.setenv('ASSISTIVE_FRICTION', 'true')
    monkeypatch.setenv('ASSISTIVE_BODY', 'real')
    r = dict(Bib(2014, Way(**way_of('shut|straps=0.2|wrong=0.02|friction=0.65' + more))).run(), error='')
    assert good(r, force=10.0) == holds
    assert (r['magnet'] == 2) == holds
