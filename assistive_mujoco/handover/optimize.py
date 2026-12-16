"""Search for a handover pose, for one person and object or for many in parallel."""
import json
import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from multiprocessing import get_context
from typing import Callable, Dict, Iterable, Iterator, List, Optional

import mujoco
import numpy as np

from ..core.transforms import mat_to_quat, to_frame
from .cmaes import CMAES
from .costs import ArmEvaluator, Evaluation, Weights, weights_for
from .scene import HandoverScene
from .smpl import load_model, load_pose

SIGMA = 0.1            # first step, as a share of each joint's range
STUCK_AFTER = 30       # generations without a feasible pose before a restart
TOLERANCE = 2e-3


@dataclass
class HandoverResult:
    object: str
    hand: str
    robot_side: str
    seed: int
    evaluation: Evaluation            # the best feasible pose's, or the best pose's when none is feasible
    joints: Dict[str, float]          # rad, the receiving arm
    start: Evaluation                 # the same measures with the arm where it lies
    evaluations: int
    restarts: int
    history: List[float]              # cost of the best pose after each generation; rises if the first feasible one costs more
    relative_to_root: Dict[str, dict]  # poses in the pelvis' (SMPL) or chest's (capsule) frame
    pose_error: Dict[str, float]      # rad, how far the joint limits moved the given pose (SMPL)

    @property
    def feasible(self) -> bool:
        return self.evaluation.feasible

    def to_dict(self) -> dict:
        robot = self.evaluation.robot
        return {
            'object': self.object, 'hand': self.hand, 'robot_side': self.robot_side, 'seed': self.seed,
            'feasible': self.feasible, 'result': self.evaluation.numbers(), 'start': self.start.numbers(),
            'joints': self.joints, 'relative_to_root': self.relative_to_root,
            'robot': None if robot is None else {
                'base_pos': robot.base_pos.tolist(), 'base_quat_wxyz': robot.base_quat.tolist(), 'joints': robot.joints,
                'distance': robot.distance, 'penetration': robot.penetration},
            'evaluations': self.evaluations, 'restarts': self.restarts, 'history': self.history,
            'pose_error': self.pose_error}


def _relative(ev: ArmEvaluator, best: Evaluation) -> Dict[str, dict]:
    scene, d = ev.scene, ev.scene.data
    poses = {'hand': (scene.palm(ev.hand)[0], mat_to_quat(d.xmat[ev.hand_body]))}
    if best.robot is not None:
        poses['gripper'] = (d.site_xpos[ev.placer.ee], mat_to_quat(d.site_xmat[ev.placer.ee]))
        poses['robot_base'] = (best.robot.base_pos, best.robot.base_quat)
    out = {}
    for name, (pos, quat) in poses.items():
        p, q = to_frame(d.xpos[scene.root], d.xquat[scene.root], pos, quat)
        out[name] = {'pos': p.tolist(), 'quat_wxyz': q.tolist()}
    return out


def optimize(scene: HandoverScene, obj: str, weights: Optional[Weights] = None, hand: Optional[str] = None,
             robot_side: Optional[str] = None, use_robot: bool = True, generations: int = 200, max_restarts: int = 3,
             seed: int = 0) -> HandoverResult:
    """CMA-ES from the arm's own pose. Leaves ``scene.data`` in the pose it returns.

    A run that finds no feasible pose in its first ``STUCK_AFTER`` generations starts again from a random pose
    with a wider step, at most ``max_restarts`` times; a run that converges ends the search if a feasible pose
    is known, and otherwise counts as stuck. ``generations`` is the total over all runs."""
    hand, chosen_side = scene.choose_sides(hand)
    robot_side = robot_side or chosen_side
    ev = ArmEvaluator(scene, hand, robot_side, obj, weights, use_robot)
    rng = np.random.default_rng(seed)
    start = ev.evaluate(ev.x_start)
    best_x, best = ev.x_start.copy(), start
    es, since, count, restarts, history = CMAES(ev.x_start, SIGMA, rng), 0, 1, 0, []
    run_feasible = False
    for _ in range(generations):
        samples, inside = es.ask()
        results = [ev.evaluate(p) for p in inside]
        count += len(results)
        run_feasible = run_feasible or any(r.feasible for r in results)
        # a feasible pose always beats an infeasible one, whatever the weights
        k = min(range(len(results)), key=lambda i: (not results[i].feasible, results[i].cost))
        if (not results[k].feasible, results[k].cost) < (not best.feasible, best.cost):
            best_x, best = inside[k].copy(), results[k]
        history.append(best.cost)
        es.tell(samples, [r.cost for r in results], [r.feasible for r in results])
        since += 1
        converged = es.converged(TOLERANCE)
        if converged and best.feasible:
            break
        if converged or (since >= STUCK_AFTER and not run_feasible):
            if restarts == max_restarts:
                break
            restarts += 1
            es, since, run_feasible = CMAES(rng.random(len(best_x)), 2 * SIGMA, rng), 0, False
    final = ev.evaluate(best_x)          # the scene, robot included, back in the best pose
    if final.robot is not None:
        ev.placer.apply(final.robot)
    else:
        mujoco.mj_forward(scene.model, scene.data)
    q = ev.angles(best_x)
    return HandoverResult(obj, hand, robot_side, seed, final, dict(zip(ev.names, q.tolist())), start, count, restarts,
                          history, _relative(ev, final), dict(scene.pose_error))


# ------------------------------------------------------------------ many at once
@dataclass(frozen=True)
class Case:
    """One search, described by values a worker process can be sent."""
    name: str
    object: str
    pose_file: Optional[str] = None       # with ``smpl_model``: the SMPL human; without: the capsule human
    smpl_model: Optional[str] = None
    camera_frame: bool = True
    mass: Optional[float] = None          # kg, SMPL human
    gender: str = 'male'                  # capsule human
    hand: Optional[str] = None
    robot_side: Optional[str] = None
    use_robot: bool = True
    visibility: Optional[float] = None    # weight; None keeps the object's
    reba: Optional[float] = None
    generations: int = 200
    seed: int = 0                         # of the search
    settle_seed: int = 0                  # of how the capsule human comes to lie; another one is another start


def build_scene(case: Case) -> HandoverScene:
    if case.pose_file is None:
        return HandoverScene.capsule(case.gender, seed=case.settle_seed, robot=case.use_robot)
    pose = load_pose(case.pose_file, case.camera_frame)
    return HandoverScene.smpl(load_model(case.smpl_model).shape(pose.betas), pose, case.mass, robot=case.use_robot)


def run_case(case: Case, scene: Optional[HandoverScene] = None) -> HandoverResult:
    scene = build_scene(case) if scene is None else scene
    weights = weights_for(case.object, visibility=case.visibility, reba=case.reba)
    return optimize(scene, case.object, weights, case.hand, case.robot_side, case.use_robot, case.generations,
                    seed=case.seed)


def run_safely(case: Case, run: Callable[[Case], HandoverResult] = run_case) -> dict:
    try:
        person = {} if case.pose_file else {'settle_seed': case.settle_seed}
        return {'case': case.name, **person, **run(case).to_dict()}
    except (ValueError, OSError, mujoco.FatalError) as e:     # one bad file must not end the batch
        return {'case': case.name, 'object': case.object, 'feasible': False, 'error': '%s: %s' % (type(e).__name__, e)}


def run_batch(cases: Iterable[Case], workers: int = 1) -> Iterator[dict]:
    """The results one by one, in the order of ``cases``; the same numbers whatever ``workers`` is."""
    cases = list(cases)
    if workers <= 1 or len(cases) <= 1:
        yield from map(run_safely, cases)
        return
    with ProcessPoolExecutor(min(workers, len(cases)), mp_context=get_context('spawn')) as pool:
        yield from pool.map(run_safely, cases)


def save(result: dict, path: str):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w') as f:
        json.dump(result, f, indent=1, allow_nan=False)
    os.replace(tmp, path)
