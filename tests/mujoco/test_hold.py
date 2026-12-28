"""The hand holds the finer sleeve as it holds today's: the numbers of the first paper's locked plan, row "Grip" (hub card #531)."""
import pytest

pytest.importorskip('mujoco')

from tools.skin_contact import hold                                        # noqa: E402


@pytest.mark.parametrize('contact', ['arm, shared', ''])
@pytest.mark.parametrize('kind, holds', [('on', ['start']), ('off', ['start', 'top', 'cuff', 'pinch'])])
def test_the_hold_is_the_same_on_the_finer_sleeve(kind, holds, contact):
    fine = [r for r in hold.compare(kind, contact) if r['mesh'] == 2]
    assert [r['hold'] for r in fine] == holds
    for r in fine:
        assert r['points'] == (5 if r['hold'] in ('top', 'cuff') or kind == 'on' else 1 if r['hold'] == 'pinch' else 3)
        assert r['mass_ratio'] == pytest.approx(1, abs=0.01), r
        assert r['stiffness_ratio'] == pytest.approx(1, abs=0.10), r
        assert r['pulled_ratio'] == pytest.approx(1, abs=0.10), r
        assert r['spread'] <= 0.10, r
        assert r['after'] == ('free' if kind == 'off' else ''), r
