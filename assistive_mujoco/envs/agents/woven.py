"""A sleeve made from measured woven fabric (hub card #408).

The usual sleeve (``sleeve.py``) keeps the lengths of its triangles' edges with constraints whose give is a solver setting. Here the cloth is an elastic sheet
(MuJoCo 4.2.0's orthotropic membrane, ``shear`` of a flex): stiff along both threads, soft when pulled askew, with a little stiffness against bending. All
numbers come from Kawabata tests. The mesh follows the threads: with threads across the triangles' edges a coarse mesh would lock.

    ASSISTIVE_SLEEVE=cotton python -m tools.compare.run ...        # every dressing scene gets this sleeve

It needs the ``discrete`` integrator, which solves the stiffness of the threads together with the contacts, and that integrator needs other motors
(``Simulator._set_gain_servos``). ``ASSISTIVE_SLEEVE=usual,discrete`` is the usual sleeve with both, to tell the changes apart.
"""
import numpy as np

GF_CM_DEG = 0.00980665 / 0.01 / np.radians(1)      # one gf/(cm degree), the Kawabata unit of softness askew, in N/m per radian
GF_CM2_CM = 0.00980665 * 1e-4 / 0.01               # one gf cm2/cm, its unit of bending stiffness, in N m
LOAD = 500 * 0.00980665 / 0.01                     # N/m: the most it pulls with, 500 gf/cm


def threads(emt, wt=None, at=LOAD):
    """Stiffness along the threads (N/m): load ``at`` over the stretch at that load. Measured: ``emt``, the stretch in % at 490 N/m, and ``wt``, the energy up to there
    (gf cm/cm2). Cloth is softest at first, while the threads straighten; between the two numbers the curve is taken as load = 490 (stretch / emt)^p."""
    if at == LOAD:
        return LOAD / (emt / 100)
    p = 500 * emt / 100 / wt - 1
    return at / (emt / 100 * (at / LOAD) ** (1 / p))


# kg/m2; along the threads, askew: N/m; bending: N m. What was measured and what not: tools/measured_fabric/FABRICS.md
FABRICS = {
    'cotton': dict(weight=0.175, along=threads(9.14, 15.10, at=50.0), askew=2.81 * GF_CM_DEG, bend=0.103 * GF_CM2_CM),
}
FABRICS.update({
    'cotton full load': dict(FABRICS['cotton'], along=threads(9.14)),
    'polyester threads': dict(FABRICS['cotton'], along=threads(2.29)),
    'softest askew': dict(FABRICS['cotton'], askew=0.62 * GF_CM_DEG),
    'stiffest askew': dict(FABRICS['cotton'], askew=7.84 * GF_CM_DEG),
    'gown weight': dict(FABRICS['cotton'], weight=0.114, askew=(3.06 + 2.09) / 2 * GF_CM_DEG),
})


def sheet(flex, fabric, uv):
    """Makes the flex this fabric with MuJoCo's own elastic sheet. ``uv``: for each vertex its place in the cloth, along the first and along the second thread."""
    f = FABRICS[fabric] if isinstance(fabric, str) else fabric
    t = np.sqrt(12 * f['bend'] / f['along'])        # m: a sheet this thick has both the stretch and the bending stiffness
    flex.thickness, flex.young, flex.shear, flex.poisson = t, f['along'] / t, f['askew'] / t, 0.0
    flex.elastic2d, flex.damping = 3, f.get('damping', 0.01)
    flex.texcoord = np.asarray(uv, np.float32).ravel().tolist()
