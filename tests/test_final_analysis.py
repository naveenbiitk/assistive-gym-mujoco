"""The final analysis on made-up rows (cards 389, 414)."""
import math
import csv
import json
import random

import pytest

from tools.compare import plan as fixed
from tools.compare.analysis import holm, join, load, pair, persons, report, signs, started, word
from tools.compare.run import FIELDS, jobs_of, sign


def row(**k):
    return dict(dict.fromkeys(FIELDS, ''), **{'good': '1', 'good15': '1', 'peak_n': '3', **{a: str(b) for a, b in k.items()}})


def test_one_run_a_person_is_the_sign_test():
    for better, worse in ((0, 0), (5, 0), (9, 2), (30, 36), (70, 17)):
        assert signs([1] * better + [-1] * worse + [0] * 50) == pytest.approx(sign(better, worse))


def test_a_person_with_three_places_counts_once():
    assert signs([3] * 5) == pytest.approx(2 / 2 ** 5)                   # not 2 / 2 ** 15
    assert signs([3, -1]) == pytest.approx(1.0) and signs([3, 1]) == pytest.approx(0.5)


def test_no_difference_is_found_too_often_in_noise():
    rng, hits = random.Random(1), 0
    for _ in range(400):
        d = []
        for _ in range(100):                                             # both methods the same, the places of a person go together
            easy = rng.random()
            d.append(sum((rng.random() < easy) - (rng.random() < easy) for _ in range(3)))
        hits += signs(d) < 0.05
    assert hits <= 0.08 * 400


def test_holm():
    assert holm(dict(a=0.01, b=0.04, c=0.03)) == pytest.approx(dict(a=0.03, b=0.06, c=0.06))


def test_words():
    at = lambda m, h: dict(points=m, low=m - h, high=m + h)                                                # noqa: E731
    assert word(0.001, at(10, 5), at(9, 5)) == 'better'
    assert word(0.001, at(20, 5), at(3, 5)) == word(0.001, at(20, 5), at(-2, 5)) == 'gentler, not better'
    assert word(0.001, at(-10, 5), at(-9, 5)) == 'worse'
    assert word(0.001, at(4, 1), at(6, 1)) == word(0.001, at(-4, 1), at(-6, 1)) == 'under 5 points, not claimed'
    assert word(0.6, at(1, 3), at(1, 3)) == 'as good as' and word(0.6, at(1, 6), at(1, 6)) == 'not shown'


def test_pairs_need_the_same_persons():
    R = [row(method=m, person=p) for m in 'ab' for p in range(5)]
    assert pair(persons(R, 'good'), 'a', 'b')['points'] == 0
    with pytest.raises(AssertionError, match='not the same persons'):
        pair(persons(R[:-1], 'good'), 'a', 'b')


def three(good):
    """Rows of a script that is good for person 0 to 3 of 0 to 4, and of three trainings, each good for the persons it is given."""
    return [row(method='s', person=p, good=int(p < 4)) for p in range(5)] + [row(method='net%d' % k, person=p, good=int(p in g)) for k, g in enumerate(good) for p in range(5)]


def test_three_trainings_are_one_method_and_a_person_counts_once():
    nets = ['net0', 'net1', 'net2']
    G = join(persons(three([{0, 1, 2, 3, 4}, {0, 1, 4}, {0, 4}]), 'good'), {'net': nets, 'other': ['net0', 'never made']})
    assert G['net'] == {0: [3, 3], 1: [2, 3], 2: [1, 3], 3: [1, 3], 4: [3, 3]} and 'other' not in G
    r = pair(G, 'net', 's')                                              # persons: 0, -1/3, -2/3, -2/3, +1
    assert r['points'] == pytest.approx(-100 * 2 / 15) and (r['better'], r['worse']) == (1, 3) and r['p'] == pytest.approx(signs([0, -1, -2, -2, 3]))
    same = join(persons(three([{0, 2}] * 3), 'good'), {'net': nets})
    one, all_ = pair(same, 'net0', 's'), pair(same, 'net', 's')          # three times the same training says no more than once
    assert all(one[k] == pytest.approx(all_[k]) for k in one)
    with pytest.raises(AssertionError, match='not the same persons'):
        join(persons(three([{0}, {1}, {2}])[:-1], 'good'), {'net': nets})


def test_a_lead_of_exactly_five_points_is_five():
    """300 persons, 45 of them ahead by a third: three trainings against one script, and three places of a towel."""
    nets = dict(a={p: [1, 3] if p < 45 else [3, 3] for p in range(300)}, b={p: [0, 1] if p < 45 else [1, 1] for p in range(300)})
    towel = dict(a={p: [3, 3] for p in range(300)}, b={p: [2, 3] if p < 45 else [3, 3] for p in range(300)})
    for G in (nets, towel):
        r = pair(G, 'a', 'b')
        assert r['points'] == 5.0 and r['better'] == 45 and word(0.001, r, r) == 'better'


def test_the_question_is_asked_of_the_three_together():
    nets = ['net0', 'net1', 'net2']
    part = dict(task='sleeve on', methods=['s', *nets], against='s', together={'net': nets}, questions=[['net', 's']])
    text = report(dict(parts={'on': part}), {'on': three([{0, 1, 2, 3, 4}, {0, 1, 4}, {0, 4}])})
    assert '| net | 67 % (10 of 15) |' in text and '| on | net | s | -13.3 [' in text and '- net1: 10 N -20.0 [' in text
    text = report(dict(parts={'on': dict(part, questions=[])}), {'on': [r for r in three([{0}, {1}, {2}]) if r['method'] != 'net2']})
    assert '| net | not made |' in text


def test_sleeves_that_were_not_on():
    R = [row(method=m, person=p, start='not on' if p == 2 else '') for m in 'ab' for p in range(5)]
    kept, left = started(R)
    assert left == 1 and len(kept) == 8
    R[2]['start'] = ''
    with pytest.raises(AssertionError, match='some methods'):
        started(R)


def test_report_counts_placeholders_as_misses_but_not_as_pressed():
    R = [row(method='a', person=0, good=0, good15=0, peak_n=99, error='no start'), row(method='a', person=1, peak_n=12, good=0), row(method='b', person=0), row(method='b', person=1, good=0, good15=0, peak_n=30, error='stopped')]
    text = report(dict(parts={'on': dict(task='sleeve on', methods=['a', 'b', 'c'], questions=[['a', 'b']])}), {'on': R})
    assert '| a | 0 % (0 of 2) | 50 % (1 of 2) | 1 | 0 | 1 |' in text and '| b | 50 % (1 of 2) | 50 % (1 of 2) | 1 | 1 | 1 |' in text and '| c | not made |' in text


def test_the_bib_s_magnet():
    R = [row(method='a', person=p, raw=x) for p, x in enumerate(('{"magnet": 2}', '{"magnet": 1}', '{}'))]
    text = report(dict(parts={'bib': dict(task='bib', methods=['a'])}), {'bib': R})
    assert 'shut at the end for 50 % (1 of 2), 1 not measured' in text


def test_only_the_whole_test_is_read(tmp_path):
    plan = dict(frozen=True, people='100-104', files={}, parts={t: dict(task=t, methods=['script', 'follows'], questions=[]) for t in ('bib', 'blanket')})
    p = tmp_path / 'plan.json'
    p.write_text(json.dumps(plan))

    def write(task, who=range(100, 105), **other):
        x = tmp_path / (task + '.csv')
        note = dict({k: '' for k in fixed.SAME}, commit='c', task=task, sizes='usual', methods='script;follows', people='100-104', plan=fixed.sha(p), files={}, not_as_the_comparison=[])
        with open(x, 'w', newline='') as f:
            w = csv.DictWriter(f, FIELDS, restval='')
            w.writeheader()
            w.writerows(row(task=task, sizes='usual', method=j[3], person=j[-1]) for some in jobs_of(task, ['script', 'follows'], who) for j in some)
        (tmp_path / (task + '.csv.txt')).write_text(json.dumps([dict(note, **other)]))
        return str(x)
    a = write('bib')
    with pytest.raises(fixed.NotThePlan, match='parts missing: blanket'):
        load(p, [a])
    assert set(load(p, [a], practice=True)[1]) == {'bib'}
    b = write('blanket')
    assert set(load(p, [a, b])[1]) == {'bib', 'blanket'}
    for bad, text in ((dict(commit='d'), 'another commit'), (dict(machine='nano'), 'another machine'), (dict(people='200-204'), 'another people'), (dict(not_as_the_comparison=['x']), 'practice'), (dict(plan='x'), 'another plan')):
        with pytest.raises(fixed.NotThePlan, match=text):
            load(p, [a, write('blanket', **bad)])
    with pytest.raises(fixed.NotThePlan, match='runs missing'):
        load(p, [a, write('blanket', range(100, 104))])


def test_one_person_has_no_interval():
    x = pair({'a': {1: [1, 1]}, 'b': {1: [0, 1]}}, 'a', 'b')
    assert x['points'] == 100 and x['low'] == -math.inf and word(x['p'], x, x) == 'not shown'
