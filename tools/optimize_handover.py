"""Search for handover poses of a person in bed (assistive_mujoco.handover, docs/handover.md).

    python tools/optimize_handover.py --object cup --out runs/handover                      # the port's human
    python tools/optimize_handover.py --smpl-model SMPL_MALE.pkl --pose poses/*.pkl \
        --object all --workers 6 --out runs/handover                                       # SMPL humans

Writes one JSON per person and object, with --image a picture before and after, and with --gif an animation
(MUJOCO_GL=egl without a display). The search gives two still poses: the GIF's motion between them is drawn
in, not planned and not checked for collisions. Files made from SMPL data must stay out of Git; runs/ is ignored.
"""
import argparse
import dataclasses
import os
import sys

import mujoco
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from assistive_mujoco.handover.costs import OBJECTS  # noqa: E402
from assistive_mujoco.handover.optimize import Case, build_scene, run_batch, run_case, run_safely, save  # noqa: E402
from assistive_mujoco.handover.robot import OVERLAP_TOLERANCE, StretchPlacer  # noqa: E402
from assistive_mujoco.handover.scene import SIDE_SIGN  # noqa: E402


def parse(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--object', choices=sorted(OBJECTS) + ['all'], default='cup')
    p.add_argument('--pose', nargs='*', default=[], help='SMPL pose files; none: the capsule human')
    p.add_argument('--smpl-model', help='SMPL_{MALE,FEMALE,NEUTRAL}.pkl or .npz (default: $SMPL_MODEL)')
    p.add_argument('--bed-frame', action='store_true',
                   help="global_orient is already in the bed frame (default: the fork's camera frame)")
    p.add_argument('--mass', type=float, help='kg of the SMPL human (default: hull volume x 1000 kg/m^3)')
    p.add_argument('--gender', choices=['male', 'female'], default='male', help='of the capsule human')
    p.add_argument('--hand', choices=['left', 'right'], help='default: chosen from the pose')
    p.add_argument('--robot-side', choices=['left', 'right'], help="the person's left or right; default: chosen")
    p.add_argument('--no-robot', action='store_true', help='search the arm pose alone')
    p.add_argument('--visibility', type=float, help='weight of the angle between gaze and hand (the fork: 10)')
    p.add_argument('--reba', type=float, help='weight of the REBA arm score')
    p.add_argument('--generations', type=int, default=200)
    p.add_argument('--seed', type=int, default=0, help='of the search; other than 0, it is added to the file names')
    p.add_argument('--settle-seed', type=int, default=0, help='of how the capsule human comes to lie on the bed; also added')
    p.add_argument('--workers', type=int, default=1)
    p.add_argument('--image', action='store_true', help='also save a picture (runs the cases one by one)')
    p.add_argument('--gif', action='store_true', help='also save an animation from start to handover (one by one), and with '
                                                                     '--object all one of the three side by side')
    p.add_argument('--audit-path', action='store_true',
                   help='report robot/person and robot/bed overlap at sampled GIF poses; no rendering needed')
    p.add_argument('--out', default='runs/handover')
    return p.parse_args(argv)


def picture(scene) -> np.ndarray:
    camera = mujoco.MjvCamera()
    camera.lookat[:] = [0.0, 0.0, 0.8]
    camera.distance, camera.azimuth, camera.elevation = 2.6, 90.0, -60.0
    mujoco.mj_forward(scene.model, scene.data)
    with mujoco.Renderer(scene.model, 480, 640) as r:
        r.update_scene(scene.data, camera)
        return r.render().copy()


FPS = 20
# what the gripper holds: geom type, size, offset of its centre from the fingertips, colour
HELD = {'pill': (mujoco.mjtGeom.mjGEOM_ELLIPSOID, [0.016, 0.009, 0.009], 0.0, [0.9, 0.15, 0.15, 1.0]),
        'cup': (mujoco.mjtGeom.mjGEOM_CYLINDER, [0.03, 0.045, 0.0], 0.0, [0.1, 0.45, 0.9, 1.0]),
        'cane': (mujoco.mjtGeom.mjGEOM_CAPSULE, [0.011, 0.38, 0.0], -0.36, [0.45, 0.25, 0.1, 1.0])}


def motion_samples():
    """One initial pose and the 90 moving frames used by the visualisation."""
    move = int(1.5 * FPS)
    yield 'start pose', 0.0, 0.0, 0.0
    for stage in range(3):
        for i in range(1, move + 1):
            f = 0.5 - 0.5 * np.cos(np.pi * i / move)
            yield (
                ('arm to the pose found', 'robot comes to its place', 'gripper reaches out')[stage],
                f if stage == 0 else 1.0,
                0.0 if stage == 0 else f if stage == 1 else 1.0,
                f if stage == 2 else 0.0,
            )


def motion_poses(scene, qpos_start, result, placer, samples):
    """Apply each sampled pose using the same interpolation for rendering and auditing."""
    d, robot = scene.data, result.evaluation.robot
    qadr = [scene.qadr(j) for j in result.joints]
    q0, q1 = qpos_start[qadr], np.array(list(result.joints.values()))
    away = np.array([0.7 * SIDE_SIGN[result.robot_side], 0.0, 0.0])
    for stage, arm, drive, reach in samples:
        d.qpos[qadr] = q0 + arm * (q1 - q0)
        joints = {k: v * reach if k.startswith('joint_arm') else v for k, v in robot.joints.items()}
        placer.apply(dataclasses.replace(robot, base_pos=robot.base_pos + (1.0 - drive) * away, joints=joints))
        yield stage


def audit_path(scene, qpos_start, result):
    """Sample the drawn motion; this is not a motion plan or a safety check."""
    saved = scene.data.qpos.copy()
    worst = {'person': 0.0, 'bed': 0.0}
    first = None
    violations = 0
    samples = list(motion_samples())
    try:
        placer = StretchPlacer(scene, result.robot_side)
        for i, stage in enumerate(motion_poses(scene, qpos_start, result, placer, samples)):
            depth = {
                name: float(max((p for _, _, p in scene.penetrations(placer.geoms, geoms)), default=0.0))
                for name, geoms in (('person', scene.human_geoms), ('bed', scene.bed_geoms))
            }
            for name, value in depth.items():
                worst[name] = max(worst[name], value)
            if max(depth.values()) > OVERLAP_TOLERANCE:
                violations += 1
                if first is None:
                    first = {'sample': i, 'stage': stage, 'depth_m': depth}
    finally:
        scene.data.qpos[:] = saved
        mujoco.mj_forward(scene.model, scene.data)
    return {
        'samples': len(samples), 'overlap_tolerance_m': OVERLAP_TOLERANCE,
        'endpoint_feasible': bool(result.feasible), 'samples_over_tolerance': violations,
        'first_violation': first, 'max_penetration_m': worst,
        'no_sampled_overlap_over_tolerance': violations == 0,
        'passes_geometry_screen': bool(result.feasible) and violations == 0,
    }


def animation(scene, qpos_start, result) -> list:
    """Frames: the arm goes to the pose found, the robot drives in from the side, then reaches out."""
    from PIL import Image, ImageDraw
    m, d = scene.model, scene.data
    placer = StretchPlacer(scene, result.robot_side)
    camera = mujoco.MjvCamera()
    camera.lookat[:] = [0.45 * SIDE_SIGN[result.robot_side], -0.05, 0.7]
    camera.distance, camera.elevation = 2.9, -38.0
    camera.azimuth = 90.0 + 35.0 * SIDE_SIGN[result.robot_side]
    kind, size, below, rgba = HELD[result.object]
    hold = FPS // 2
    samples = list(motion_samples())
    steps = [samples[0]] * hold + samples[1:] + [('handover pose', 1.0, 1.0, 1.0)] * (3 * hold)
    frames = []
    with mujoco.Renderer(m, 480, 480) as r:
        for text in motion_poses(scene, qpos_start, result, placer, steps):
            r.update_scene(d, camera)
            geom = r.scene.geoms[r.scene.ngeom]
            mujoco.mjv_initGeom(geom, kind, np.array(size), d.site_xpos[placer.ee] + [0.0, 0.0, below], np.eye(3).ravel(),
                                np.array(rgba, dtype=np.float32))
            r.scene.ngeom += 1
            frame = Image.fromarray(r.render())
            ImageDraw.Draw(frame).text((10, 8), '%s: %s' % (result.object, text), fill=(255, 255, 255), font_size=20)
            frames.append(frame)
    return frames


def side_by_side(clips) -> list:
    from PIL import Image
    return [Image.fromarray(np.hstack([np.asarray(f.resize((360, 360))) for f in frames])) for frames in zip(*clips)]


def save_gif(frames, path):
    from PIL import Image
    # this method keeps small patches of colour; the default one turns the blue cup grey
    frames = [f.quantize(128, method=Image.Quantize.MAXCOVERAGE, dither=Image.Dither.NONE) for f in frames]
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=1000 // FPS, loop=0, optimize=True)


def main(argv=None) -> int:
    a = parse(argv)
    objects = sorted(OBJECTS) if a.object == 'all' else [a.object]
    names = [os.path.splitext(os.path.basename(f))[0] for f in a.pose]
    if len(set(names)) != len(names):
        sys.exit('two pose files have the same name, so their results would overwrite each other')
    people = list(zip(names, a.pose)) or [('capsule_' + a.gender, None)]
    suffix = '_s%d' % a.seed if a.seed else ''
    if a.settle_seed and not a.pose:
        suffix += '_settle%d' % a.settle_seed
    cases = [Case('%s_%s%s' % (name, obj, suffix), obj, pose, a.smpl_model, not a.bed_frame, a.mass, a.gender, a.hand, a.robot_side,
                  not a.no_robot, a.visibility, a.reba, a.generations, a.seed, a.settle_seed) for name, pose in people for obj in objects]
    if a.gif and a.no_robot:
        sys.exit('--gif shows the robot: leave out --no-robot')
    if a.audit_path and a.no_robot:
        sys.exit('--audit-path checks the robot: leave out --no-robot')
    if a.audit_path and a.workers != 1:
        sys.exit('--audit-path runs one case at a time: use --workers 1')
    if a.image or a.gif or a.audit_path:
        if a.image:
            from PIL import Image
        os.makedirs(a.out, exist_ok=True)
        clips = []
        audits = {}

        def run(case):
            scene = build_scene(case)
            qpos, before = scene.data.qpos.copy(), picture(scene) if a.image else None
            result = run_case(case, scene)
            if a.audit_path:
                audits[case.name] = audit_path(scene, qpos, result)
            if a.image:
                Image.fromarray(np.hstack([before, picture(scene)])).save(os.path.join(a.out, case.name + '.png'))
            if a.gif:
                clips.append(animation(scene, qpos, result))
                save_gif(clips[-1], os.path.join(a.out, case.name + '.gif'))
                if len(objects) > 1 and case.object == objects[-1]:
                    if len(clips) == len(objects):
                        save_gif(side_by_side(clips), os.path.join(a.out, case.name.replace('_' + case.object, '_all') + '.gif'))
                    clips.clear()
            return result
        results = (run_safely(case, run) for case in cases)
    else:
        results = run_batch(cases, a.workers)
    ok = True
    for r in results:                   # each is saved as soon as it is there
        ok = ok and r['feasible']
        if a.audit_path and 'error' not in r:
            r['path_audit'] = audits.pop(r['case'])
        save(r, os.path.join(a.out, r['case'] + '.json'))
        if 'error' in r:
            print('%-32s error: %s' % (r['case'], r['error']))
        else:
            print('%-32s %-10s %s hand, robot on the %s, cost %.2f (start %.2f)' % (
                r['case'], 'feasible' if r['feasible'] else 'INFEASIBLE', r['hand'], r['robot_side'], r['result']['cost'],
                r['start']['cost']))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
