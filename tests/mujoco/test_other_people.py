"""Card 396: the groups change what they say, and nothing else of the person. Without a whole run."""
import csv
import os

import numpy as np
import pytest

from tools.other_people import run, table

RESULTS = os.path.join(os.path.dirname(run.__file__), 'results')


def test_every_group_has_its_change():
    assert set(run.ARM) == set(run.GROUPS['sleeve on']) == set(run.GROUPS['sleeve off'])
    for task, groups in run.GROUPS.items():
        assert groups[0] == 'usual' and task in run.BODY


def test_locked_people_are_refused(monkeypatch):
    monkeypatch.setenv('ASSISTIVE_FRICTION', 'true')
    monkeypatch.setenv('ASSISTIVE_BODY', 'real')
    monkeypatch.setattr('sys.argv', ['run', '--task', 'bib', '--people', '499999-500001', '--out', 'never.csv'])
    with pytest.raises(AssertionError, match='locked'):
        run.main()


def test_the_same_person_on_the_front():
    from tools.blanket_cover import scene
    run._BUSY['person'] = scene.person
    for p in range(3000, 3014):
        a, b = scene.person(p), run.on_the_front(p)
        assert (a.gender, a.height, a.radius, a.place) == (b.gender, b.height, b.radius, b.place)
        assert abs(b.roll - 180) <= 8 and abs(abs(dict(b.angles)['head_z']) - 60) <= 8


def test_wrong_by_two_centimetres():
    assert np.allclose([np.linalg.norm(run.error_of(p)) for p in range(20)], 0.02)


def test_pairs_leave_out_a_sleeve_that_was_not_on():
    base = dict(task='sleeve off', scene='same', peak_n='1', good_own_limit='', why='')
    R = [dict(base, group='usual', person='1', good='1', start=''), dict(base, group='usual', person='2', good='1', start=''),
         dict(base, group='tremor', person='1', good='0', start=''), dict(base, group='tremor', person='2', good='0', start='was not on')]
    x = table.line(R, 'sleeve off', 'tremor')
    assert (x['n'], x['good'], x['usual'], x['worse'], x['all']) == (1, 0, 1, 1, 2)


def test_the_test_ran_once_on_its_own_people():
    files = [f for f in os.listdir(RESULTS) if f.startswith('test_')]
    seen = set()
    for f in files:
        with open(os.path.join(RESULTS, f)) as h:
            for r in csv.DictReader(h):
                k = (r['task'], r['group'], r['person'], r['scene'] if r['task'] == 'towel' else '')
                assert k not in seen and 516000 <= int(r['person']) <= 516059
                seen.add(k)
