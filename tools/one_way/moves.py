"""Card #492's movements (``tools/cotton_gown/moves.py``) for ends of runs on the finer mesh with the contact measured on arms (hub card #511; card #527 has the same few lines on its own branch).

    python -m tools.one_way.moves --ends FOLDER --out rows.csv --moves all [--people 567000-567079]
    python -m tools.one_way.moves --table rows.csv

MOIST=0.65 in the environment: the gown's friction on moist skin, for ends of runs that had it.
"""
import os

from tools.cotton_gown import moves


def one(job, usual=moves.one):
    from tools.cotton_gown import people, scene
    from tools.finer_mesh.mesh import use
    use(2, tol=1e-6, skin='arm', moist=float(os.environ.get('MOIST') or 0))
    scene.CottonGown = people.CottonGown                     # moves.py takes its gown from there
    return usual(job)


if __name__ == '__main__':
    moves.one = one
    moves.main()
