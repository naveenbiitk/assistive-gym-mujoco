"""Card 423: the switch for real body sizes, and the numbers of its tables. Without a whole run."""
import numpy as np
import pytest

from tools.compare import sizes
from tools.real_sizes import table


@pytest.fixture(autouse=True)
def usual_again(monkeypatch):
    monkeypatch.setenv('ASSISTIVE_SIZES', 'usual')                       # and put back afterwards
    monkeypatch.setenv('ASSISTIVE_BODY', 'tubes')
    monkeypatch.setenv('ASSISTIVE_CHEST', '')
    monkeypatch.delenv('ASSISTIVE_CHEST')


def test_without_the_switch_nothing_changes():
    assert sizes.scene('Panda', 'nominal', 446000) == 'nominal' and sizes.start() == '' and sizes.about(446000, 'female') == {}
    assert [sizes.text(t, 446000) for t in ('bib', 'blanket', 'towel')] == ['', '', '']


def test_with_the_switch_every_part_has_its_own_table():
    assert sizes.body() == 'tubes'
    sizes.choose('sleeve on', 'real')
    assert sizes.body() == 'real, measured chest'                       # card 453
    assert sizes.start() == '|settle=1' and sizes.text('blanket', 446000).startswith('|body=(')
    P = [sizes.about(p, 'female') for p in range(446000, 446060)]
    slim, heavy = min(P, key=lambda x: x['percentile']), max(P, key=lambda x: x['percentile'])
    assert 24 < slim['arm_cm'] < heavy['arm_cm'] < 44 and 70 < slim['waist_cm'] < heavy['waist_cm'] < 135


def rows(method, sizes_, good):
    return {('bib', sizes_, method, p, ''): dict(good=str(g), good15=str(g), start='', error='') for p, g in enumerate(good)}


def test_the_change_of_a_lead_is_counted_on_the_same_people():
    R = {**rows('script', 'usual', [1] * 20), **rows('follows', 'usual', [0] * 20), **rows('script', 'real', [0] * 20), **rows('follows', 'real', [1] * 20)}
    x = table.lead(R, 'bib', 'script', 'follows')
    assert (x['usual']['points'], x['real']['points'], x['change']['points']) == (100, -100, -200)
    assert max(x[k]['p'] for k in ('usual', 'real', 'change')) < 0.001
    assert table.flips([1, -1]) == 1 and table.flips([0, 0]) == 1 and table.flips([1] * 5) == pytest.approx(2 / 2 ** 5)


def test_a_run_that_stopped_is_a_miss():
    assert table.ok(dict(start='', error='no posture', good='1', good15='1')) == 0 and np.isclose(table.wilson(0, 0), 0).all()
