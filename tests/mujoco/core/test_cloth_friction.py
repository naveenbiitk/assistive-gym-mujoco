"""ASSISTIVE_FRICTION=true: cloth has the friction it is given, and only scenes with cloth change (hub card #381)."""
import sys
from pathlib import Path

import mujoco
import pytest

from assistive_mujoco.core import contact

BOX = '<mujoco><worldbody><geom type="box" size="1 1 .1"/>%s</worldbody></mujoco>'
CLOTH = '<flexcomp name="c" type="grid" dim="2" count="3 3 1" spacing=".05 .05 1" pos="0 0 .2" radius=".005" mass=".01"/>'


def settings(xml):
    m = mujoco.MjModel.from_xml_string(xml)
    contact.apply(m)
    return int(m.opt.cone), float(m.opt.impratio)


def test_only_with_the_switch_and_only_with_cloth(monkeypatch):
    monkeypatch.delenv('ASSISTIVE_FRICTION', raising=False)
    assert settings(BOX % CLOTH) == (int(mujoco.mjtCone.mjCONE_PYRAMIDAL), 1.0)
    monkeypatch.setenv('ASSISTIVE_FRICTION', 'true')
    assert settings(BOX % CLOTH) == (int(mujoco.mjtCone.mjCONE_ELLIPTIC), 100.0)
    assert settings(BOX % '') == (int(mujoco.mjtCone.mjCONE_PYRAMIDAL), 1.0)
    monkeypatch.setenv('ASSISTIVE_FRICTION', 'real')
    with pytest.raises(ValueError):
        settings(BOX % CLOTH)


def test_the_cloth_has_the_friction_it_is_given():
    sys.path.insert(0, str(Path(__file__).parents[3]))
    from tools.friction.pull import pull
    assert pull('', 0.03, 25)[0] < 0.25                          # as before: slides far too easily
    assert pull('cone=1,impratio=100', 0.03, 25)[0] == pytest.approx(0.39, abs=0.02)
