"""tools/bent_elbows/many.py, every method unchanged, with one contact more (hub card #528).

    ASSISTIVE_FRICTION=true ASSISTIVE_CLOTH_SKIN=arm ASSISTIVE_WRIST=measured ASSISTIVE_CLOTH_MESH=2 python -m tools.sleeve_off_mesh.many --people 650000 --clear 30 --step 0.00125 --methods "script, both ends|slow=0.03" --out rows.csv

ASSISTIVE_CLOTH_SKIN="arm, rim twice": on a mesh twice as fine every single point of the cloth's edge is as hard as on today's mesh. Card #513's contact shares the edge's stiffness among its points, so one point
that is pushed into the arm alone gives way twice as far on the finer mesh (the laptop's review on card #518, its commit bd680275; the same numbers).
"""
import os

os.environ.setdefault('OMP_NUM_THREADS', '1')

from tools.bent_elbows import many as bent                                 # noqa: E402  (mesh, air, the grip's bar and '|later=')
from tools.over_hand import many                                           # noqa: E402
from tools.skin_contact import skin                                        # noqa: E402

skin.BODIES.setdefault('arm, rim twice', (skin.BODIES['arm'][0], 2 * skin.BODIES['arm'][1]))


def alone(jobs, step, friction, path):                                     # by this module's name, so that the new processes have all of it
    bent.alone(jobs, step, friction, path)


if __name__ == '__main__':
    from tools.sleeve_off_mesh import many as this
    many.alone = this.alone
    many.main()
