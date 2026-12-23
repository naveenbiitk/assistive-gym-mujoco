"""The person in bed: cannot move at all, or hardly (card #379). The body with real legs and buttocks of card #375, every joint loose.

Nothing holds the joints but what a living body has without its muscles: a drag, and a resistance that grows towards the ends of the range (trunk: McGill et al. 1994, quartiles
as given in PMC9293810). ``stiff`` multiplies this resistance; it differs from person to person, and people who have been lying for long are stiffer."""
import math

import mujoco
import numpy as np

from assistive_mujoco.envs.human_creation import DEFAULT_MASS, PREFIX, BodySize, add_human, params_for

from foam import Skin

SIDES = ('right', 'left')
GROUPS = ('usual', 'heavy', 'light', 'stiff', 'restless')
TRUNK = {'j_waist_z': (24, (0.17, 0.35, 0.71, 1.33)), 'j_waist_y': (20, (0.45, 1.05, 2.35, 4.79)), 'j_waist_x': (16, (0.36, 0.76, 1.46, 2.78))}      # degrees, Nm/degree in each quarter
# the other joints: Nm per rad near the middle, Nms/rad drag; estimates (light, as the gym's other limp people)
LOOSE = {'pecs': (20.0, 2.0), 'shoulder': (1.0, 0.8), 'elbow': (0.6, 0.6), 'forearm': (0.3, 0.2), 'wrist': (0.3, 0.1), 'neck': (3.0, 0.8), 'head': (3.0, 0.8), 'waist': (0.0, 6.0),
         'hip': (4.0, 2.5), 'knee': (2.0, 1.5), 'ankle': (3.0, 0.5)}


LIGHTEST, HEAVIEST = 40.0, 145.0                                       # kg


def draw(number):
    """Person ``number``: the five groups take turns. Nobody lighter than 40 kg or heavier than 145 kg."""
    for k in range(100):
        who = one(number, k)
        who['weight'] = weight_of(who)
        if LIGHTEST <= who['weight'] <= HEAVIEST and (who['group'] != 'heavy' or who['weight'] > 90):
            return who


def one(number, k):
    r, group = np.random.default_rng([379, number, k]), GROUPS[number % 5]
    who = dict(person=number, group=group, gender=str(r.choice(['male', 'female'])), height=float(r.uniform(0.92, 1.08)), trunk=float(r.uniform(0.92, 1.12)),
               legs=float(r.uniform(0.9, 1.12)), arms=float(r.uniform(0.9, 1.12)), stiff=float(np.exp(r.uniform(math.log(0.6), math.log(1.8)))), restless=0.0)
    if group == 'heavy':
        fat = float(r.uniform(1.18, 1.36))
        who.update(trunk=fat, legs=1 + 0.7 * (fat - 1), arms=1 + 0.8 * (fat - 1))
    if group == 'light':
        thin = float(r.uniform(0.84, 0.92))
        who.update(trunk=thin, legs=thin - 0.02, arms=thin - 0.02, height=float(r.uniform(0.9, 1.02)))
    if group == 'stiff':
        who.update(stiff=float(r.uniform(2.5, 5.0)), bent=float(np.radians(r.uniform(15, 40))))
    if group == 'restless':
        who.update(restless=float(r.uniform(0.25, 0.75)))
    who.update(x=float(r.uniform(-0.05, 0.05)), yaw=float(np.radians(r.uniform(-4, 4))), mattress=float(r.uniform(80e3, 140e3)), pillow=float(r.uniform(0.07, 0.11)), mu=float(r.uniform(0.35, 0.55)),
               right_arm=float(r.uniform(0.10, 0.35)), left_arm=float(r.uniform(0.10, 0.60)), elbows=float(r.uniform(-0.7, -0.1)), seed=int(r.integers(1 << 30)))
    return who


USUAL = dict(person=-1, group='usual', gender='male', height=1.0, trunk=1.0, legs=1.0, arms=1.0, stiff=1.0, restless=0.0, x=0.0, yaw=0.0, mattress=100e3, pillow=0.09, mu=0.45,
             right_arm=0.3, left_arm=0.3, elbows=-0.25, seed=0)


def size_of(who, mass=None):
    return BodySize(mass, 1.0, who['height'], shape='real', arms=who['arms'], trunk=who['trunk'], legs=who['legs'])


def weight_of(who):
    """kg: the usual weight of this gender, times how much more room this body takes."""
    def room(size):
        s = mujoco.MjSpec()
        add_human(s, who['gender'], (), size=size)
        m = s.compile()
        v = 0.0
        for g in range(m.ngeom):
            if m.geom_contype[g] and not m.geom(g).name.startswith(PREFIX + 'head'):
                t, q = m.geom_type[g], m.geom_size[g]
                v += {2: 4 / 3 * math.pi * q[0] ** 3, 3: math.pi * q[0] ** 2 * (2 * q[1] + 4 / 3 * q[0]), 4: 4 / 3 * math.pi * q[0] * q[1] * q[2]}.get(int(t), 0.0)
                if t == mujoco.mjtGeom.mjGEOM_MESH:
                    v += abs(m.mesh_volume[m.geom_dataid[g]]) if hasattr(m, 'mesh_volume') else 0.0
        return v
    return DEFAULT_MASS[who['gender']] * room(size_of(who)) / room(BodySize(None, 1.0, 1.0, shape='real'))


def joints_of(who):
    return params_for(who['gender'], size_of(who)).joint_names()


def add_person(s, who):
    """The whole person, free, all joints loose."""
    who.setdefault('weight', weight_of(who))
    size = size_of(who, who['weight'])
    names = params_for(who['gender'], size).joint_names()
    add_human(s, who['gender'], names, pose={}, size=size, gravcomp=0.0, servos=False, free_base=True)
    for n in names:
        j = s.joint(PREFIX + n)
        k, c = next(v for p, v in LOOSE.items() if p in n)
        j.stiffness, j.damping, j.armature = [k * who['stiff'], 0, 0], [c * max(1.0, 0.5 * who['stiff']), 0, 0], 0.005
        j.solref_limit = [0.02, 1]
        j.springref = 0.0
    for g in s.geoms:
        if g.name.startswith(PREFIX):
            g.rgba = [0.80, 0.62, 0.50, 1]
            g.friction = [0.4, 0.005, 0.0001]
            g.solref = [0.02, 1]                                       # flesh on flesh is soft
            g.solimp = [0.8, 0.95, 0.01, 0.5, 2]
    return names


TOGETHER = [{'chest', 'right_pecs', 'left_pecs', 'waist', 'hips', 'neck', 'head'}] + [{s + '_' + a, s + '_' + b if b != 'hips' else 'hips'} for s in SIDES for a, b in (
    ('pecs', 'upperarm'), ('upperarm', 'forearm'), ('forearm', 'hand'), ('thigh', 'hips'), ('thigh', 'shin'), ('shin', 'foot'))]


def skin_of(m, d):
    """The patches of the person's skin, of the body lying straight."""
    geoms = [g for g in range(m.ngeom) if m.geom(g).name.startswith(PREFIX) and m.geom_contype[g]]
    part = {g: m.body(m.geom_bodyid[g]).name[len(PREFIX):] for g in geoms}
    skin = Skin(m, d, geoms, near=lambda a, b: part[a] == part[b] or any(part[a] in t and part[b] in t for t in TOGETHER))
    skin.part = np.array([part[g] for g in skin.geom])
    return skin


class Trunk:
    """The trunk's own resistance to bending and twisting."""

    def __init__(self, m, stiff):
        self.rows = []
        for n, (end, k) in TRUNK.items():
            q = np.radians(np.linspace(0, end, 5))
            t = np.concatenate([[0], np.cumsum(np.array(k) * end / 4)]) * stiff
            j = m.joint(PREFIX + n)
            self.rows.append((j.qposadr[0], j.dofadr[0], np.r_[q, q[-1] + 1], np.r_[t, t[-1] + math.degrees(1) * k[-1] * stiff]))

    def act(self, d):
        for q, v, x, y in self.rows:
            a = d.qpos[q]
            d.qfrc_applied[v] = -math.copysign(np.interp(abs(a), x, y), a)
