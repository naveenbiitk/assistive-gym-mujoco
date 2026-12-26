"""Sleeve on with moist skin, today's way and the new one side by side, as a GIF (card 432). Everything behind --person as in tools/posture/film.py:

    ASSISTIVE_FRICTION=true MUJOCO_GL=glfw xvfb-run -a python -m tools.moist_skin.film --person 562285 --out film.gif
"""
import os
import sys

if __name__ == '__main__':
    from assistive_mujoco.envs.dressing import DressingEnv
    from tools.compare import sizes
    from tools.compare.run import skin
    from tools.posture import film
    os.environ.setdefault('ASSISTIVE_MORE', '|friction=0.65')
    os.environ.setdefault('ASSISTIVE_STEP', '0.005')
    sizes.finer(os.environ['ASSISTIVE_STEP'])
    DressingEnv.EVERY_PHYSICS_STEP = True
    skin('sleeve on')
    if '--methods' not in sys.argv:
        sys.argv += ['--methods', "way=Before, moist skin;way, both skins=After, moist skin"]
    film.main()
