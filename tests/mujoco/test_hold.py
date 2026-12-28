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


def test_a_run_that_could_not_have_the_bar_stops(monkeypatch):
    from assistive_mujoco.envs.agents.sleeve import Sleeve
    from tools.sleeve_mesh import mesh
    monkeypatch.setenv('ASSISTIVE_CLOTH_MESH', '2')
    monkeypatch.setenv('ASSISTIVE_GRIP', 'bar')
    monkeypatch.setattr(Sleeve, 'finer', True, raising=False)              # as tools/firm_contacts/finer.py leaves it
    with pytest.raises(AssertionError, match='no effect'):
        mesh.install()
