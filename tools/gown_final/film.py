"""Card #425's film (``tools/cotton_gown/film.py``) of a run, or of the movements after it, on the finer mesh with the contact measured on arms (hub card #527).

    MUJOCO_GL=glfw xvfb-run -a python -m tools.gown_final.film 'robot=1|rule=1|mesh=2|skin=arm|tol=1e-6' real 566004 out.gif
    MUJOCO_GL=glfw xvfb-run -a python -m tools.gown_final.film moves END.npz all out.gif
"""
import sys

from tools.cotton_gown import film, run
from tools.finer_mesh.run import episode
from tools.gown_final.moves import finer

if __name__ == '__main__':
    if sys.argv[1] == 'moves':
        finer()
    else:
        run.episode = episode
    film.main()
