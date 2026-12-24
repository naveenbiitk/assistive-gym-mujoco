"""The final analysis on made-up rows (cards 389, 414)."""
import random

import pytest

from tools.compare.analysis import holm, pair, persons, report, signs, started, word
from tools.compare.run import FIELDS, sign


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
    assert word(0.6, at(1, 3), at(1, 3)) == 'as good as' and word(0.6, at(1, 6), at(1, 6)) == 'not shown'


def test_pairs_need_the_same_persons():
    R = [row(method=m, person=p) for m in 'ab' for p in range(5)]
    assert pair(persons(R, 'good'), 'a', 'b')['points'] == 0
    with pytest.raises(AssertionError, match='not the same persons'):
        pair(persons(R[:-1], 'good'), 'a', 'b')


def test_sleeves_that_were_not_on():
    R = [row(method=m, person=p, start='not on' if p == 2 else '') for m in 'ab' for p in range(5)]
    kept, left = started(R)
    assert left == 1 and len(kept) == 8
    R[2]['start'] = ''
    with pytest.raises(AssertionError, match='some methods'):
        started(R)


def test_report_counts_placeholders_as_misses_but_not_as_pressed():
    R = [row(method='a', person=0, good=0, good15=0, peak_n=99, error='no start'), row(method='a', person=1, peak_n=12, good=0), row(method='b', person=0), row(method='b', person=1)]
    text = report(dict(parts={'on': dict(task='sleeve on', methods=['a', 'b', 'c'], questions=[['a', 'b']])}), {'on': R})
    assert '| a | 0 % (0 of 2) | 50 % (1 of 2) | 1 | 0 | 1 |' in text and '| c | not made |' in text


def test_the_bib_s_magnet():
    R = [row(method='a', person=p, raw=x) for p, x in enumerate(('{"magnet": 2}', '{"magnet": 1}', '{}'))]
    text = report(dict(parts={'bib': dict(task='bib', methods=['a'])}), {'bib': R})
    assert 'shut at the end for 50 % (1 of 2), 1 not measured' in text
