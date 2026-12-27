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


def test_no_method_is_told_the_skin_and_only_a_sleeve_that_comes_off_starts_dry(monkeypatch):
    """Card 432: ``--more friction=0.65``."""
    from assistive_mujoco.envs.agents.sleeve import Sleeve
    from tools.compare import run
    from tools.compare.others import split
    from tools.sleeve_off.grip import TwoGripSleeve
    monkeypatch.setattr(Sleeve, 'FRICTION', Sleeve.FRICTION)
    monkeypatch.setattr(TwoGripSleeve, 'SKIN', None)
    assert Sleeve.FRICTION == run.DRY
    monkeypatch.setenv('ASSISTIVE_MORE', '|friction=0.65')
    run.skin('sleeve on')
    assert (Sleeve.FRICTION, TwoGripSleeve.SKIN) == (0.65, None)
    run.skin('sleeve off')
    assert (Sleeve.FRICTION, TwoGripSleeve.SKIN) == (run.DRY, 0.65)
    monkeypatch.setenv('ASSISTIVE_MORE', '')
    run.skin('sleeve on')
    assert (Sleeve.FRICTION, TwoGripSleeve.SKIN) == (run.DRY, None)
    monkeypatch.setenv('ASSISTIVE_MORE', '|arm=limits=0.5')             # another arm (card 445): the skin stays dry
    run.skin('sleeve on')
    assert Sleeve.FRICTION == run.DRY
    monkeypatch.delenv('ASSISTIVE_START', raising=False)
    old, new = (split('towel', m, 'chest') for m in ('script, repaired', 'script, both skins'))
    assert old == new                                                    # the towel's chest and lower legs stay as they were
    assert split('towel', 'script, both skins', 'middle')[2] == split('towel', 'script, repaired|spread=-0.08|speed=0.05|taut=0.12', 'middle')[2]
    assert split('sleeve off', 'script, both skins|slow=0.03')[2].count('stuck=') == 1 and 'friction' not in split('sleeve off', 'script, both skins')[2]


def test_a_sleeve_that_sticks_at_the_elbow_is_brought_round_it(monkeypatch):
    """Card 432, the Panda and an arm that hangs low (used person 585028): on moist skin the old script presses harder than 10 N or leaves the sleeve on, the new one does not."""
    from assistive_mujoco.envs.dressing import DressingEnv
    from tools.compare.run import one
    from tools.sleeve_off.grip import TwoGripSleeve
    for k, v in dict(ASSISTIVE_FRICTION='true', ASSISTIVE_MORE='|friction=0.65', ASSISTIVE_START='', ASSISTIVE_STEP='').items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(TwoGripSleeve, 'SKIN', None)
    monkeypatch.setattr(DressingEnv, 'EVERY_PHYSICS_STEP', True)
    old, new = (one(('sleeve off', 'Panda', 'low', m + '|slow=0.03', 585028)) for m in ('script', 'script, both skins'))
    assert not old['good'] and new['good']


def test_the_shoulder_end_goes_round_the_elbow_too(monkeypatch):
    """Card 454, the Sawyer and a bent, low arm (used person 660199), moist skin, a physics step of 0.005 s: the cuff alone pulls the sleeve tight over the elbow and leaves all of it on; with the shoulder end brought round first it comes off, with less than 10 N. (Both hold in eight runs each with the friction changed by 1 to 100 parts in 650,000. The ones before, 660126 and 660182, turn round with such a change, and so on another machine.)"""
    from assistive_mujoco.envs.dressing import DressingEnv
    from tools.compare.others import split
    from tools.compare.run import one
    from tools.sleeve_off import run
    from tools.sleeve_off.grip import TwoGripSleeve
    for k, v in dict(ASSISTIVE_FRICTION='true', ASSISTIVE_MORE='|friction=0.65', ASSISTIVE_START='', ASSISTIVE_STEP='').items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(TwoGripSleeve, 'SKIN', None)
    monkeypatch.setattr(DressingEnv, 'EVERY_PHYSICS_STEP', True)
    monkeypatch.setattr(DressingEnv, 'TIME_STEP', 0.005)
    monkeypatch.setattr(DressingEnv, 'N_SUBSTEPS', 20)
    monkeypatch.setattr(run, '_SCENES', {})                              # scenes of this physics step, not kept for the next test
    assert 'friction' not in split('sleeve off', 'script, both ends')[2]
    old, new = (one(('sleeve off', 'Sawyer', 'bent and low', m + '|slow=0.03', 660199)) for m in ('script, both skins', 'script, both ends'))
    assert not old['good'] and new['good']


def test_a_slow_pull_lifts_the_cuff_when_the_sleeve_sticks(monkeypatch):
    """Card 463, the PR2 and a low arm (used person 660107), moist skin, a physics step of 0.005 s: the slow pull, asked for from the start, takes the sleeve off with less than 15 N (6 N where this was written). When the script itself asks for it depends on the machine's last digits, so that is not checked on one person."""
    from assistive_mujoco.envs.dressing import DressingEnv
    from tools.compare.others import split
    from tools.compare.run import one
    from tools.sleeve_off import run
    from tools.sleeve_off.grip import TwoGripSleeve
    for k, v in dict(ASSISTIVE_FRICTION='true', ASSISTIVE_MORE='|friction=0.65', ASSISTIVE_START='', ASSISTIVE_STEP='').items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(TwoGripSleeve, 'SKIN', None)
    monkeypatch.setattr(DressingEnv, 'EVERY_PHYSICS_STEP', True)
    monkeypatch.setattr(DressingEnv, 'TIME_STEP', 0.005)
    monkeypatch.setattr(DressingEnv, 'N_SUBSTEPS', 20)
    monkeypatch.setattr(run, '_SCENES', {})                              # scenes of this physics step, not kept for the next test
    assert split('sleeve off', 'script, lifts')[2].startswith(split('sleeve off', 'script, both ends')[2]) and 'friction' not in split('sleeve off', 'script, lifts')[2]
    new = one(('sleeve off', 'PR2', 'low', "script, lifts|slow=0.03|late=(0,{'high':0.42,'more':1.5},3)", 660107))
    assert new['good15'] and '"slow", true' in new['raw'], new['raw']
