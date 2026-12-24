"""The fixed plan of the final test on made-up rows: nothing is simulated (cards 389, 414)."""
import csv
import json

import pytest

from tools.compare import plan
from tools.compare.run import FIELDS, jobs_of, key_of

NET = 'net.npz'


@pytest.fixture
def there(tmp_path, monkeypatch):
    """A plan with one network, all its rows, and the note beside them."""
    monkeypatch.chdir(tmp_path)
    (tmp_path / NET).write_bytes(b'weights')
    methods = ['script', 'rl=%s|slow=0.03' % NET]
    text = dict(frozen=True, people='100-104', files={NET: plan.sha(NET)}, parts={'on': dict(task='sleeve on', methods=methods)})
    (tmp_path / 'plan.json').write_text(json.dumps(text))
    p = plan.read('plan.json', 'on', final=True)
    made = dict({k: '' for k in plan.SAME}, commit='c', task='sleeve on', methods=';'.join(methods), people='100-104', plan=p['plan'], files=p['files'])
    expected = [key_of('sleeve on', j[2], '', j[3]) for some in jobs_of('sleeve on', methods, range(100, 105)) for j in some]
    write(expected)
    (tmp_path / 'rows.csv.txt').write_text(json.dumps([made]))
    return text, made, expected


def write(keys):
    with open('rows.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, FIELDS, restval='')
        w.writeheader()
        w.writerows(dict(task='sleeve on', method=m, cond=c, person=p) for m, c, p in keys)


def of_row(r):
    return key_of(r['task'], r['method'], r['cond'], r['person'])


def test_goes_on_with_its_own_rows(there):
    _, made, expected = there
    assert plan.may_go_on('rows.csv', made, expected, of_row) == set(expected) and len(expected) == 10
    write(expected[:4])
    assert plan.may_go_on('rows.csv', made, expected, of_row) == set(expected[:4])
    plan.check(expected, expected)


@pytest.mark.parametrize('what', ['methods', 'people', 'plan', 'files', 'commit', 'machine', 'step', 'sizes'])
def test_other_settings_are_refused(there, what):
    _, made, expected = there
    with pytest.raises(plan.NotThePlan, match=what):
        plan.may_go_on('rows.csv', dict(made, **{what: 'other'}), expected, of_row)


def test_rows_without_a_note_are_refused_and_not_touched(there, tmp_path):
    _, made, expected = there
    with open('rows.csv', 'a') as f:
        f.write('sleeve on,cut of')
    before = (tmp_path / 'rows.csv').read_bytes()
    (tmp_path / 'rows.csv.txt').unlink()
    with pytest.raises(plan.NotThePlan, match='no note'):
        plan.may_go_on('rows.csv', made, expected, of_row)
    assert (tmp_path / 'rows.csv').read_bytes() == before


def test_twice_foreign_and_missing_runs(there):
    _, made, expected = there
    write([*expected, expected[0]])
    with pytest.raises(plan.NotThePlan, match='1 runs twice'):
        plan.may_go_on('rows.csv', made, expected, of_row)
    write([*expected[:3], ('script', '', '999')])
    with pytest.raises(plan.NotThePlan, match='not planned'):
        plan.may_go_on('rows.csv', made, expected, of_row)
    with pytest.raises(plan.NotThePlan, match='1 runs missing'):
        plan.check(expected[1:], expected)


def test_another_network_or_a_draft_is_refused(there, tmp_path):
    text, _, _ = there
    (tmp_path / NET).write_bytes(b'other weights')
    with pytest.raises(plan.NotThePlan, match='not the file of the plan'):
        plan.read('plan.json', 'on')
    (tmp_path / NET).unlink()
    with pytest.raises(plan.NotThePlan, match='missing'):
        plan.read('plan.json', 'on')
    (tmp_path / NET).write_bytes(b'weights')
    (tmp_path / 'draft.json').write_text(json.dumps(dict(text, frozen=False)))
    plan.read('draft.json', 'on')
    with pytest.raises(plan.NotThePlan, match='draft'):
        plan.read('draft.json', 'on', final=True)
