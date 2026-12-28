"""BlanketUncover, one class per robot."""
from .agents.baxter import Baxter
from .agents.jaco import Jaco
from .agents.panda import Panda
from .agents.pr2 import PR2
from .agents.sawyer import Sawyer
from .agents.stretch import Stretch
from .blanket_uncover import BlanketUncoverEnv


class BlanketUncoverJacoEnv(BlanketUncoverEnv):
    robot_class = Jaco


class BlanketUncoverPR2Env(BlanketUncoverEnv):
    robot_class = PR2


class BlanketUncoverBaxterEnv(BlanketUncoverEnv):
    robot_class = Baxter


class BlanketUncoverSawyerEnv(BlanketUncoverEnv):
    robot_class = Sawyer


class BlanketUncoverStretchEnv(BlanketUncoverEnv):
    robot_class = Stretch


class BlanketUncoverPandaEnv(BlanketUncoverEnv):
    robot_class = Panda
