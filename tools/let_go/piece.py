"""A shoulder piece for the sleeve, as on a gown (card 404; used by shoulder.py).

A strip of the same cloth, 9 cm wide, sewn to the top of the sleeve's wide end. It lies over the shoulder up to the neck and hangs down 33 cm in front and behind. The rest of the gown on this side is only
its weight: so many gram at the lower end in front, and as much behind. The gown of the original gym has 160 g; a quarter of it without the sleeves is 31 g.
"""
import mujoco
import numpy as np

ACROSS, ALONG, WIDE, STEP = 3, 13, 0.045, 0.055                          # points towards the neck and from front to back; m between them
COLLAR = (-2, 0, 2)                                                      # points of the inner edge that a closed collar holds, from the top of the shoulder


def flex(model, name):
    k = mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_FLEX, name)
    assert k >= 0, name
    return k


def add(density, friction):
    def more(s):
        xml = ('<mujoco><worldbody><flexcomp name="piece" type="grid" count="%d %d 1" spacing="%g %g 0.1" pos="0 0 4" radius="0.005" dim="2" mass="%g" rgba="0.3 0.5 0.8 1">'
               '<edge equality="true" damping="0.004"/><contact condim="3" solref="0.02 1" selfcollide="none" contype="0" conaffinity="4" priority="1" friction="%g 0.005 0.0001"/></flexcomp></worldbody></mujoco>'
               % (ACROSS, ALONG, WIDE, STEP, density * WIDE * (ACROSS - 1) * STEP * (ALONG - 1), friction))
        s.attach(mujoco.MjSpec.from_string(xml), frame=s.worldbody.add_frame(), prefix='new/')
        name = lambda i, j: 'new/piece_%d' % (i * ALONG + j)                                              # noqa: E731
        mid = ALONG // 2
        pairs = [('sewn%d' % k, name(0, mid + k), 'cloth/v%d' % v) for k, v in ((-1, 11), (0, 0), (1, 1))] + [('clamp%d' % i, name(i, mid), 'cloth/anchor') for i in range(1, ACROSS)]
        for n, a, b in pairs:
            e = s.add_equality(name='new/' + n, type=mujoco.mjtEq.mjEQ_CONNECT, objtype=mujoco.mjtObj.mjOBJ_BODY, name1=a, name2=b)
            e.solref, e.solimp = [0.02, 1], [0.98, 0.99, 0.001, 0.5, 2]
        middle = s.body('human/neck').add_site(name='new/neck', group=4)
        for j in COLLAR:
            t = s.add_tendon(name='new/collar%d' % j, limited=mujoco.mjtLimited.mjLIMITED_TRUE, range=[0, 100], group=4)
            t.wrap_site(middle.name)
            t.wrap_site(s.body(name(ACROSS - 1, mid + j)).add_site(name='new/edge%d' % j, group=4).name)
    return more


def stage(scene, held, anchor, to_neck, height, grams):
    """The piece lies level over the shoulder, ``height(place)`` is the body's there; ``held``: places of the sleeve's points 11, 0, 1; ``anchor``: (place, turning matrix) of the hand."""
    M, D = scene.model, scene.data
    f = flex(M, 'new/piece')
    ids = M.flex_vertbodyid[M.flex_vertadr[f]:M.flex_vertadr[f] + M.flex_vertnum[f]]
    side = np.cross(to_neck, [0, 0, 1])
    side *= np.sign(side @ (held[2] - held[0]))
    mid, old, top = ALONG // 2, D.xpos[ids].copy(), []
    for i in range(ACROSS):
        ridge = held[1] + i * WIDE * to_neck
        ridge[2] = max(ridge[2], height(ridge) + 0.007)
        top.append(ridge)
        for j in range(ALONG):
            k, new = i * ALONG + j, ridge + (j - mid) * STEP * side
            if i == 0 and abs(j - mid) == 1:
                new = held[1 + j - mid]
            a = M.jnt_qposadr[M.body_jntadr[ids[k]]]
            D.qpos[a:a + 3] += new - old[k]
            if j in (0, 1, ALONG - 2, ALONG - 1):
                M.body_mass[ids[k]] += grams / 1000 / (2 * ACROSS)
    M.body_subtreemass[ids], M.body_invweight0[ids] = M.body_mass[ids], 1 / M.body_mass[ids][:, None]
    for b in ids:
        M.dof_invweight0[M.jnt_dofadr[M.body_jntadr[b]]:][:3] = 1 / M.body_mass[b]
    for e in range(M.neq):
        n = M.equality(e).name
        if n.startswith('new/sewn'):
            M.eq_data[e, :6] = 0
        elif n.startswith('new/clamp'):
            M.eq_data[e, :3], M.eq_data[e, 3:6] = 0, anchor[1].T @ (top[int(n[-1])] - anchor[0])
    mujoco.mj_forward(M, D)
    return [M.equality('new/clamp%d' % i).id for i in range(1, ACROSS)]


def close_collar(scene, loose):
    """From now on the inner edge can move ``loose`` m further from the neck than it is, no more."""
    M, D = scene.model, scene.data
    mujoco.mj_forward(M, D)
    for j in COLLAR:
        k = M.tendon('new/collar%d' % j).id
        M.tendon_range[k] = 0, D.ten_length[k] + loose
