"""Card #492's movements (``tools/cotton_gown/moves.py``) for ends of runs on the finer mesh with the repaired contact of a measured arm (hub card #511; card #527 has the same few lines on its own branch).

    python -m tools.one_way.moves --ends FOLDER --out rows.csv --moves all [--people 567000-567079]
    python -m tools.one_way.moves --table rows.csv

In the environment: SKIN=arm, for ends of runs with card #513's contact unrepaired; MOIST=0.65, for ends of runs on moist skin.
"""
import os

from tools.cotton_gown import moves


def one(job, usual=moves.one):
    import mujoco

    from tools.cotton_gown import people, scene
    from tools.finer_mesh.mesh import use
    from tools.gown_final import shared
    use(2, tol=1e-6, skin=os.environ.get('SKIN') or 'shared', moist=float(os.environ.get('MOIST') or 0))
    scene.CottonGown = people.CottonGown                     # moves.py takes its gown from there
    start, run, found = shared.start, moves.Mover.run, []

    def moving(self, *a, **k):                               # moves.py steps by itself, not through the gym's simulator, so the repaired contact is set here
        mujoco.set_mjcb_control(found[-1] if found else None)
        try:
            return run(self, *a, **k)
        finally:
            mujoco.set_mjcb_control(None)
    shared.start, moves.Mover.run = lambda sim: found.append(start(sim)), moving
    try:
        return usual(job)
    finally:
        shared.start, moves.Mover.run = start, run


if __name__ == '__main__':
    moves.one = one
    moves.main()
