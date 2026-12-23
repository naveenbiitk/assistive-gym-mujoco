"""Cloth feels the mattress with a friction of 1.0, the person still lies on the bed's 2.5 (card 384)."""
import pytest

from assistive_mujoco.envs.agents.furniture import BED_FRICTION
from tools.blanket_cover.run import way_of
from tools.blanket_cover.scene import CLOTH_BIT, Cover, Way


@pytest.mark.parametrize('name, expected', [('ours', 1.0), ('ours|mattress=None', BED_FRICTION)])
def test_friction_of_cloth_and_person_on_the_mattress(name, expected):
    cover = Cover(4000, Way(**way_of(name)))
    m = cover.sim.model
    bed = [g for g in range(m.ngeom) if m.geom(g).name.startswith(('furniture/bed_collision', 'furniture/cloth_bed'))]
    for_cloth = [g for g in bed if m.geom_contype[g] & CLOTH_BIT]
    for_the_person = [g for g in bed if m.geom_contype[g] & ~CLOTH_BIT]
    assert for_cloth and all(m.geom_friction[g, 0] == expected and m.geom_priority[g] == 1 for g in for_cloth)
    assert for_the_person and all(m.geom_friction[g, 0] == BED_FRICTION for g in for_the_person)
