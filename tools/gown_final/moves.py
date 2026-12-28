"""Card #492's movements (``tools/cotton_gown/moves.py``) for ends of runs on the finer mesh with the contact measured on arms (hub card #527).

    python -m tools.gown_final.moves --ends FOLDER --out rows.csv --moves still,all [--people 566000-566039]
    python -m tools.gown_final.moves --table rows.csv

That program makes the usual gown; here it makes the gown of ``tools/finer_mesh/mesh.py`` that the run had. Nothing else is changed.
"""
from tools.cotton_gown import moves

MESH, TOL, SKIN = 2, 1e-6, 'arm'


def finer():
    """From here on this process moves people in the finer gown."""
    from tools.cotton_gown import people, scene
    from tools.finer_mesh.mesh import use
    use(MESH, tol=TOL, skin=SKIN)
    scene.CottonGown = people.CottonGown                     # moves.py takes it from there


def one(job, usual=moves.one):
    finer()
    return usual(job)


if __name__ == '__main__':
    moves.one = one
    moves.main()
