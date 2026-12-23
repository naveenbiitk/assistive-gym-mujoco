"""The rest of the towel's work in a bed bath: two Stretch robots fold the towel back until the part under it is bare, let go (now it could
be washed), take it again, lay it over again, let go, take it once more and carry it off the person to the tray at the foot end.

It starts where tools/towel/scene.py ends: our towel lies over the chest, the middle or the lower legs and the robots have let go.

New: taking a towel that lies there. A robot takes it only at a point of its edge where the edge hangs free, like a tent between the body and
the mattress, so that a finger gets under it; and its gripper, as big as it is, has to get there without touching the person or the bed.

Not real: the robots know where the towel's edge is and how much room is under it; what a gripper holds does not slip; the fingers are not
moved; the person lies still; the towel passes through the robots and through itself.
"""
from dataclasses import dataclass

import mujoco
import numpy as np

from tools.blanket_cover.scene import CENTRE, DT, MATTRESS, SUBSTEPS, raster
from tools.towel.scene import Lay, Way

STEP = DT * SUBSTEPS
TOP = 1.115                                # the highest the lift brings the gripper, m
BESIDE = np.array([[0, 0, 0], [0, 0.01, 0.015]])                                                         # the tip on the point of the edge itself, or a little above and beside it: the edge is still between the finger tips
SMALL = np.array([-0.01, 0, 0.01])
BED_END = -1.20                            # the mattress ends here at the feet, y in m
SIDES = (-0.60, 0.40)                      # and here at the person's right and left, x in m
OUT = 0.60                                 # the hands go at most this far from the bed's middle line, m


@dataclass(frozen=True)
class Moves:
    """How the towel is folded back, laid again and taken off."""
    hands: str = 'robots'                  # or 'ideal': two points without a body that hold the towel anywhere and move as told
    grip: str = 'free'                     # 'free': only where a finger gets under the edge; 'same': the points that were let go; 'backwards': these too, but only if a finger gets under them
    wide: float = 0.5                      # the hands hold the edge at least this far apart, m; if that does not come after three looks, closer
    apart: float = 0.02                    # 10 cm more between the hands along the edge is worth as much as this much more room, m
    room: float = 0.03                     # so much free room (m) around the point of the edge that is taken
    past: float = 0.03                     # the towel is folded back until this much beside the target is bare too, m
    above: float = 0.04                    # the grippers keep this distance to the body while they carry, m; half of it where the body is too high
    high: float = 1.09                     # and carry at least this high, m
    lift: float = 1.05                     # the first hand lifts the edge to this height for the second, m
    spare: float = 0.010                   # and this one on the way to the edge, by plan, m
    chin: float = 0.03                     # and it stays this much farther from the chin than the first time, m
    chin_end: float = -0.03                # the same when they correct it before they let go, m
    over: float = 0.05                     # laid again, the edge is this far past the target's end, m
    foot: float = 0.30                     # the folded towel ends this far before the mattress does, m
    gap: float = -0.03                     # between y = -1.2 (the mattress ends at -1.17) and the table there: they touch; was 0.14 in card 338, m
    settle: float = 0.04                   # the towel comes this much farther when its edge is let down, m
    flat: float = 0.85                     # folded back, its two edges are at least this share of its length apart
    speed: float = 0.20                    # m/s along the bed
    pull: float = 8.0                      # the first hand does not bring the edge towards the other against more than this, N
    side: float = 0.08                     # the gripper comes down this far beside the edge, m, and then goes to it
    tight: float = 1.1                     # distance of the hands while they carry, as a share of the towel between them
    loose: float = 0.95                    # and when they let the towel down over the target
    shifts: int = 6                        # so often they move the edge a little before they let go, by what the camera sees
    lay: float = 0.20                      # let go this far above the mattress, m
    closer: tuple = (0.10, 0.10)           # the robots (at the person's right, left) stand this much closer to the bed than in card 338, m: so both reach its middle line
    wrong: float = 0.0                     # the robots believe the edge this far (m) from where it is, in another direction for every hand and every try
    noslip: int = 10                       # MuJoCo's extra friction steps. With 0, as in card 338, a towel that nobody touches creeps 2 to 21 cm in 20 s
    again: int = 2                         # so often the robots look and draw the towel on if the target is not bare
    alone: bool = True                     # one hand does it if the other finds no place
    wash: float = 3.0                      # seconds between two moves


class Cannot(Exception):
    """The robots cannot do the next step, for example because there is nowhere to take the towel."""


class Cycle(Lay):
    def __init__(self, seed: int, target: str, way: Way = Way(), moves: Moves = Moves()):
        self.moves, self.closer = moves, moves.closer
        super().__init__(seed, target, way)
        m = self.sim.model
        m.opt.noslip_iterations = moves.noslip
        self.solid = self.bed_geoms + list(self.human.geoms)
        self.probe, self.probe_at = m.geom('probe').id, m.body('probe').mocapid[0]
        self.hand = [m.body('hand%d' % i).id for i in range(2)]
        self.mended = 0
        self.dice = np.random.default_rng(seed)
        self.inside, self.touch = 0.0, 0                                               # deepest a robot was inside the person or the bed, m; physics steps with a robot on the person
        self.late, self.on_mattress, self.on_table = float('nan'), float('nan'), float('nan')         # only measured, asked for by the review: see step() and run()
        self.seen, self.phase, self.grips_at, self.by_phase, self.near, self.low, self.on_bed = [], '', [], {}, 0.1, 9.0, 1.0
        self.ghost = mujoco.MjData(m)                                   # to ask where a gripper would fit
        self.ghost.geom_xpos[:], self.ghost.geom_xmat[:] = self.sim.data.geom_xpos, self.sim.data.geom_xmat
        self.front_part = [[g for g in b.robot.geoms if (m.geom_contype[g] or m.geom_conaffinity[g]) and m.body(m.geom_bodyid[g]).name.split('/')[-1].startswith(('link_gripper', 'link_wrist', 'link_arm_l0'))]
                           for b in self.bases]

    def _more(self, spec):
        b = spec.worldbody.add_body(name='probe', pos=[0, 0, 3], mocap=True)
        b.add_geom(name='probe', type=mujoco.mjtGeom.mjGEOM_SPHERE, size=[0.001, 0, 0], contype=0, conaffinity=0, rgba=[0, 0, 0, 0])
        for i in range(2):
            spec.worldbody.add_body(name='hand%d' % i, pos=[i, 0, 3], mocap=True)
        tray, body = spec.geom('tray'), spec.body('tray')               # the table goes on towards the bed, so that no towel falls between the two
        foot, near = body.pos[1] - tray.size[1], BED_END - self.moves.gap
        if near > body.pos[1] + tray.size[1]:
            tray.size[1], body.pos[1] = (near - foot) / 2, (near + foot) / 2

    # what is measured
    def _feel(self):
        super()._feel()
        f, c = self.forces, self.sim.data.contact
        g, n = f.geom, len(f.geom)
        robot, person, bed = f.is_in['both'], f.is_in['person'], f.is_in['bed']
        on = lambda who: (robot[g[:, 0]] & who[g[:, 1]]) | (robot[g[:, 1]] & who[g[:, 0]])               # noqa: E731
        a, b = on(person), on(bed)
        self.touch += bool(a.any())
        self.by_phase[self.phase] = max(self.by_phase.get(self.phase, 0.0), self.now)
        if (a | b).any():
            self.inside = max(self.inside, -float(c.dist[:n][a | b].min()))

    def room(self, p):
        """Distance (m) from a point to the nearest part of the person or the bed, at most 0.3."""
        m, d = self.sim.model, self.sim.data
        d.mocap_pos[self.probe_at] = p
        d.geom_xpos[self.probe] = p
        r = min((mujoco.mj_geomDistance(m, d, self.probe, g, 0.3, None) for g in self.solid if np.linalg.norm(d.geom_xpos[g] - p) < m.geom_rbound[g] + 0.3), default=0.299) + 0.001
        d.mocap_pos[self.probe_at] = d.geom_xpos[self.probe] = [0, 0, 3]
        return r

    def clear(self, i, p, enough=0.1):
        """Distance (m) between robot ``i``'s gripper and wrist, if its tip were at ``p``, and the person or the bed; at most ``enough``."""
        m, d, g2 = self.sim.model, self.sim.data, self.ghost
        by, least = p - self.bases[i].tip(), enough
        for g in self.front_part[i]:
            g2.geom_xpos[g], g2.geom_xmat[g] = d.geom_xpos[g] + by, d.geom_xmat[g]
            for s in self.solid:
                if np.linalg.norm(g2.geom_xpos[g] - g2.geom_xpos[s]) < m.geom_rbound[g] + m.geom_rbound[s] + least:
                    least = min(least, mujoco.mj_geomDistance(m, g2, g, s, least, None))
        return least

    def lowest(self, i, x, y, gap):
        """The lowest height (m) at which hand ``i`` keeps ``gap`` to the person and the bed at this place; above TOP: there is none."""
        z = TOP
        while z > MATTRESS and self.clear(i, np.array([x, y, z]), gap + 0.001) >= gap:
            z -= 0.02
        return z + 0.02

    def towel(self):
        """The towel's points: across the bed (from the person's right), along it (from the feet), x y z."""
        return self.sim.data.flexvert_xpos.reshape(self.nx, self.ny, 3)

    # moving
    def tips(self):
        return self.sim.data.xpos[self.hand].copy() if self.moves.hands == 'ideal' else np.array([b.tip() for b in self.bases])

    def reach(self, i):
        """How far in and out hand ``i`` can be now, x in m: (nearest to the bed's middle line, farthest from it)."""
        if self.moves.hands == 'ideal':
            return CENTRE, CENTRE + (-1, 1)[i] * OUT
        b, side = self.bases[i], (-1, 1)[i]
        arm = float(self.sim.data.qpos[b.q[3:7]].sum())
        x = b.tip()[0]
        return x - side * (0.51 - arm), x + side * arm

    def step(self, goal, along=(0.0, 0.0), drive=True):
        if self.moves.hands == 'ideal':
            d, at = self.sim.data, self.sim.model.body_mocapid[self.hand]
            way = goal - d.mocap_pos[at]
            d.mocap_pos[at] += way * np.minimum(1, 0.25 * STEP / np.maximum(np.linalg.norm(way, axis=1), 1e-9))[:, None]
        else:
            for b, g, v in zip(self.bases, goal, along):
                b.command(g, v, drive)
        self.sim.step()
        if self.moves.hands != 'ideal':
            for i, tip in enumerate(self.tips()):
                self.near = min(self.near, self.clear(i, tip, self.near))
            if max(np.abs(b.robot.base_pose()[1][1:3]).max() for b in self.bases) > 0.1:
                raise Cannot('a robot tips over')
        V = self.towel()
        self.low = min(self.low, float(V[:, :, 2].min()))
        if self.phase == 'bare':
            self.on_bed = min(self.on_bed, float((V[:, :, 1] > BED_END).mean()))
            self.on_mattress = np.fmin(self.on_mattress, float(((V[:, :, 1] > BED_END) & (V[:, :, 0] > SIDES[0]) & (V[:, :, 0] < SIDES[1])).mean()))
        if self.phase == 'covered' or self.phase == 'take 3' and not self.sim.data.eq_active[self.grips].any():      # laid again, until a hand really holds it once more
            self.late = np.fmin(self.late, float((self.area.sheet() > self.area.top - 0.01)[self.area.goal].mean()))
        self.seen.append((self.phase, *self.area.look(head_only=self.phase not in ('bare', 'covered', 'off') and not self.watch)))
        if self.watch:
            self.watch(self, self.phase)
        if self.peak['cloth'] > 60 or self.peak['robot_bed'] > 60 or self.peak['robot_person'] > 60:
            raise Cannot('stuck: towel %.0f N, robot on the bed %.0f N, on the person %.0f N' % tuple(self.peak[k] for k in ('cloth', 'robot_bed', 'robot_person')))

    def go(self, goal, phase, near=0.012, most=12.0, stop=None, level=False):
        """Both hands to ``goal`` (2 x 3): the way along the bed at ``speed``, the rest as fast as the motors do it. ``stop()``: far enough.
        ``level``: the hand that is ahead waits for the other, so that the edge they hold stays straight across the bed."""
        self.phase, goal = phase, np.asarray(goal, dtype=float)
        now, v = self.tips(), self.moves.speed * STEP
        for _ in range(int(most / STEP)):
            left = goal[:, 1] - now[:, 1]
            move = np.clip(left, -v, v)
            if level and abs(left[0] - left[1]) > 0.005 and left[0] * left[1] > 0:
                k = int(np.argmin(np.abs(left)))
                move[k] = np.sign(left[k]) * max(0.0, abs(left[k]) - abs(left[1 - k]) + v)               # only what the other hand does not need
            now[:, 1] += move
            now[:, [0, 2]] = goal[:, [0, 2]]
            self.step(now, move / STEP)
            if np.abs(self.tips() - goal).max() < near or stop and stop():
                return True
        return False

    def wait(self, seconds, phase):
        self.phase, goal = phase, self.tips()
        for _ in range(int(seconds / STEP)):
            self.step(goal, drive=False)

    # taking the towel and letting go
    def under(self, p, k, row):
        """How far (m) below the point ``p`` of the towel, next to its mesh point (k, row), another layer of it lies, at most 0.3."""
        V = self.sim.data.flexvert_xpos
        far = np.maximum(abs(self.triangles // self.ny - k), abs(self.triangles % self.ny - row)).min(axis=1) > 1      # its own neighbourhood does not count
        z = raster(V[self.triangles[far]], p[0] + SMALL, p[1] + SMALL)
        z = np.where(z < p[2] + 0.005, z, -9.0).max()
        return min(0.3, float(p[2] - z))

    def edge(self, row, u):
        """The point ``u`` (in mesh points, from the person's right) of the edge ``row``, between two mesh points of the towel."""
        V, k = self.towel()[:, row], min(int(u), self.nx - 2)
        return V[k] + (u - k) * (V[k + 1] - V[k])

    def pick(self, i, row, towards, held=None, enough=9.0):
        """The best point of the edge ``row`` for hand ``i``: dict(u: where, room, way: how to get there, by: where the tip ends beside it), room 0 if there is none.
        ``towards``: the open side of the edge along the bed, 1 the head end, -1 the feet. ``held``: the other hand holds the edge up at this point.
        Best is much room (5 cm are enough) and far out, so that the hands hold the edge wide apart. ``enough``: do not look for one with more room than this."""
        sign, (near, far), can, best = (-1, 1)[i], self.reach(i), [], dict(u=-1, room=0.0, score=0.0)
        for u in np.arange(0, self.nx - 0.99, 0.25):
            p = self.edge(row, u)
            if held is None and sign * (u - (self.nx - 1) / 2) < -1:     # the first hand takes the edge on its own side
                continue
            if self.moves.grip == 'backwards' and abs(u - self.corners[i] // self.ny) > 0.3:
                continue
            if sign * near < sign * p[0] < sign * far and p[2] < TOP - 0.015 and (held is None or abs(u - held) >= 2.5 and np.linalg.norm(p - self.tips()[1 - i]) > 0.2):
                r = min(self.room(p), self.under(p, round(u), row))
                if r >= self.moves.room:
                    can.append((min(r, 0.05) + self.moves.apart * abs(u - (self.nx - 1) / 2 if held is None else u - held), r, u, p))
        for most, r, u, p in sorted(can, key=lambda c: -c[0]):
            if best['score'] >= most or best['room'] >= enough:
                break
            for by in BESIDE * [1, towards, 1]:
                for way in self.ways(p + by, far, towards):
                    q = self.free_way(i, way, self.moves.spare)
                    score = most - max(0.0, 0.03 - q)                   # less than 3 cm to the person or the bed on the way counts against it
                    if q > self.moves.spare and score > best['score']:
                        best = dict(u=u, room=min(r, q), way=way, by=by, score=score)
        return best

    def ways(self, p, out, towards):
        """Two ways to come to a point of the edge from outside (x = ``out``): beside the edge down from above, or in from the side."""
        beside = p + [0, towards * self.moves.side, 0]
        return [[np.array([out, beside[1], TOP]), np.array([p[0], beside[1], TOP]), beside, p], [np.array([out, beside[1], TOP]), np.array([out, beside[1], p[2]]), beside, p]]

    def free_way(self, i, way, enough):
        """The least distance (m) to the person and the bed on this way; it stops looking when that is less than ``enough``."""
        least = 0.1
        for a, b in list(zip(way, way[1:]))[::-1]:
            for s in np.linspace(1, 0, max(2, int(np.linalg.norm(b - a) / 0.03))):
                least = min(least, self.clear(i, a + s * (b - a), least))
                if least <= enough:
                    return least
        return least

    def fetch(self, i, row, best, towards, name):
        """Hand ``i`` goes to the point it picked and closes. False: the towel moved meanwhile or the hand did not get there."""
        goal, was, by = self.tips(), self.edge(row, best['u']), best['by']
        if self.moves.wrong:
            off = self.dice.normal(size=3)
            by = by + self.moves.wrong * off / np.linalg.norm(off)
        for n, stop in enumerate(best['way']):
            if n > 1 and np.abs(self.edge(row, best['u']) - was).max() > 0.02:
                return False
            goal[i] = self.edge(row, best['u']) + by if n == 3 else stop + by - best['by']
            self.go(goal, name, near=0.006 if n == 3 else 0.012, most=4.0 if n else 12.0)
        at = self.edge(row, best['u'])
        if np.abs(self.tips()[i] - at - by).max() > 0.012 or np.linalg.norm(self.tips()[i] - at) > 0.03:        # not there, or the edge is not between the finger tips
            return False
        self.grips_at.append((name, i, float(best['u']), row, round(100 * best['room'], 1), round(100 * float(np.linalg.norm(self.tips()[i] - at)), 1)))
        self.hold(i, row, best['u'])
        up = max(self.moves.lift, at[2] + 0.03)
        for stop in best['way'][2:0:-1]:                                # back the way it came, with the edge
            goal[i] = np.minimum(stop, [9, 9, up])
            self.go(goal, name, near=0.02, most=3.0)
        goal[i, 2] = min(up, TOP)
        self.go(goal, name, near=0.02, most=3.0)
        return True

    def hold(self, i, row, u):
        """The towel is held at the mesh point nearest to ``u``, at most 5 cm along the edge, where it is now relative to the hand."""
        m, d, e = self.sim.model, self.sim.data, self.grips[i]
        b, v = self.hand[i] if self.moves.hands == 'ideal' else m.body(self.robots[i].n(self.robots[i].end_effector_body)).id, int(m.flex_vertbodyid[round(u) * self.ny + row])
        m.eq_obj1id[e], m.eq_obj2id[e] = b, v
        m.eq_data[e, :3], m.eq_data[e, 3:6] = d.xmat[b].reshape(3, 3).T @ (d.xpos[v] - d.xpos[b]), 0.0
        d.eq_active[e] = True

    def take(self, name, going, options, alone=False):
        """The hands take the towel at one of the edges ``options`` (row, open side), the first of them where there is a place; returns the row. The hand that gets
        under it best goes first and lifts the edge; then the other gets under it too, if need be after the first brought the edge towards it and a little ahead
        (``going``: 1 to the head, -1 to the feet). ``alone``: one hand is enough if the other finds no place."""
        w = self.moves
        if w.grip == 'same':                                            # ideal hands: the points that were let go
            row, us = options[0][0], [v // self.ny for v in self.corners]
            self.sim.data.mocap_pos[self.sim.model.body_mocapid[self.hand]] = [self.edge(row, u) for u in us]
            self.sim.forward()
            for i in range(2):
                self.hold(i, row, us[i])
            self.between = 0.1 * (us[1] - us[0])
            return row
        if w.grip == 'backwards':
            options = [(self.ny - 1, 1)]
        why = 'no place where a gripper gets under the edge'
        for row, towards in [o for o in options for _ in range(3)]:
            self.sim.data.eq_active[self.grips] = False
            self.go(np.array([[self.reach(i)[1], self.tips()[i, 1], TOP] for i in range(2)]), name, near=0.03, most=3.0)        # up and out of the way
            found = [self.pick(i, row, towards) for i in range(2)]
            i = int(np.argmax([f['room'] for f in found]))
            if found[i]['room'] < w.spare:
                continue
            why = 'the two hands do not both get hold of the edge'
            if not self.fetch(i, row, found[i], towards, name):
                continue
            for k in range(6):
                other = self.pick(1 - i, row, towards, held=found[i]['u'])
                if other['room'] >= w.spare and (abs(other['u'] - found[i]['u']) >= 10 * w.wide or k > 2):
                    if self.fetch(1 - i, row, other, towards, name):
                        self.between = 0.1 * abs(round(other['u']) - round(found[i]['u']))                # towel between the hands, m
                        return row
                    back = self.tips()                                  # the towel moved: up, out and look again; the first hand keeps its hold
                    for x in (back[1 - i, 0], self.reach(1 - i)[1]):
                        back[1 - i, [0, 2]] = x, TOP
                        self.go(back, name, near=0.03, most=3.0)
                    continue
                if self.pull > w.pull:                                  # the towel is caught somewhere: do not pull harder
                    continue
                up, side = self.tips(), (-1, 1)[i]
                for by in ([-0.06 * side, 0.03 * going, 0], [0, 0.06 * going, 0], [0.06 * side, 0.06 * going, 0]):
                    if side * (up[i, 0] + by[0]) > side * self.reach(i)[0] and self.clear(i, up[i] + by) > 0.02:
                        up[i] += by
                        break
                self.go(up, name, near=0.02, most=3.0)
            else:
                if alone:
                    self.between = 0.0
                    return row
        raise Cannot('%s (%s)' % (why, name))

    def release(self, phase):
        self.sim.data.eq_active[self.grips] = False
        if self.moves.hands != 'ideal':
            goal, self.phase = self.tips(), phase
            goal[:, 2] = TOP
            for _ in range(15):
                self.step(goal, drive=False)
        self.wait(self.moves.wash, phase)

    def carry(self, row_y, phase, stop=None, rest=-9.0, loose=None):
        """The held edge goes up and along the bed to ``row_y``, or until ``stop()``, and down."""
        w, now, end = self.moves, self.tips(), MATTRESS + self.moves.lay
        mid, half = float(np.clip(now[:, 0].mean(), CENTRE - 0.12, CENTRE + 0.12)), w.tight * self.between / 2
        ys = np.linspace(now[:, 1].mean(), row_y, 2 + int(abs(row_y - now[:, 1].mean()) / 0.08))
        ys = ys[ys > -1.25]                                              # beyond the bed's end there is nothing in the way
        for above, wider in [(a, x) for a in (w.above, w.above / 2) for x in np.arange(0, 0.13, 0.03)]:
            x = np.array([max(mid - half - wider, self.reach(0)[1]), min(mid + half + wider, self.reach(1)[1])])
            if not self.between:                                        # one hand holds the towel, the other goes along empty
                x = np.array([now[i, 0] + (-1, 1)[i] * wider if self.sim.data.eq_active[self.grips[i]] else self.reach(i)[1] for i in range(2)])
            high = np.array([[TOP if w.hands == 'ideal' else self.lowest(i, x[i], y, above) for y in ys] or [0.0] for i in range(2)]).max(axis=1)
            if high.max() <= TOP:
                break
        else:
            raise Cannot('the body is higher than the hands')
        high = np.maximum(high, w.high)
        at = lambda y, z: np.column_stack([x, np.broadcast_to(y, 2), np.broadcast_to(z, 2)])              # noqa: E731
        self.go(np.column_stack([now[:, :2], high]), phase, near=0.02, most=3.0)
        self.go(at(now[:, 1], high), phase, near=0.02, most=3.0)
        for _ in range(12):
            self.stopped = self.go(at(row_y, high), phase, near=0.02, stop=stop, level=True) and (stop is None or stop())
            if stop is None or not self.stopped:
                break
            for _ in range(5):                                          # stand still, let the towel come to rest and look once more
                self.step(at(self.tips()[:, 1].mean(), high))
            if stop():
                break
        y = float(self.tips()[:, 1].mean()) if stop else row_y
        if y < rest:                                                    # a long towel would hang over the foot end and slide off: its led edge comes back onto the bed
            y = rest
            self.go(at(y, high), phase, near=0.02, level=True)
        if loose and self.between:                                      # the hands come together a little while they go down, so that the edge does not jump back when they let go
            x = np.array([max(mid - half * loose / w.tight, x[0]), min(mid + half * loose / w.tight, x[1])])
        self.go(at(y, [end if w.hands == 'ideal' else max(end, self.lowest(i, x[i], y, 0.03)) for i in range(2)]), phase, near=0.02, most=4.0)

    def shift(self, row, phase):
        """The edge ``row`` is down but still held: the hands move it so that the towel lies over the target as far on both sides, and not too near to the chin."""
        w, A, legs = self.moves, self.area, self.target == 'lower legs'
        for _ in range(w.shifts):
            goal, on = self.tips(), np.zeros(2)
            half, face = np.arange(len(A.chin_x)) < len(A.chin_x) / 2, A.face[0] < np.median(A.face[0])
            for i in range(2):                                          # every hand looks at its own half
                past, left = self.margins(row, half if i == 0 else ~half)
                on[i] = (left - past) / 2 if legs else min((left - past) / 2, self.chin_gap(row, face if i == 0 else ~face) - self.way.chin - w.chin_end)
            if np.abs(on).max() < 0.01:
                break
            goal[:, 1] += np.clip(on, -0.05, 0.05) * (-1 if legs else 1)
            if min(self.clear(i, goal[i]) for i in range(2)) < 0.01:
                break
            self.go(goal, phase, near=0.01, most=1.5)
            for _ in range(5):
                self.step(goal)

    # when to stop: what a camera above the bed sees
    def bared(self):
        """The target is free of the towel, and also the strip next to it."""
        return self.area.look()[0] <= 0.01 and not (self.area.last & self.strip).any()

    def straight(self):
        """The towel lies straight along the bed, not in folds: only then it follows the edge that leads next time."""
        V = self.towel()
        return abs(float(np.median(V[:, -1, 1]) - np.median(V[:, 0, 1]))) >= self.moves.flat * self.way.length

    def margins(self, row, at=slice(None)):
        """How far (m) the edge ``row`` is past the target's end where it belongs, and the other edge past the other end: the least over the target's width, or the part ``at`` of it. Below 0: a strip is bare."""
        A, V = self.area, self.towel()

        def y(k):
            e = V[np.argsort(V[:, k, 0]), k]
            return (np.interp(A.chin_x + self.off[0], e[:, 0], e[:, 1]) - self.off[1])[at]
        head, foot = (row, self.ny - 1 - row)[::-1 if self.target == 'lower legs' else 1]
        head, foot = float((y(head) - A.top_end).min()), float((A.low - y(foot)).min())
        return (foot, head) if self.target == 'lower legs' else (head, foot)

    def chin_gap(self, row, at=slice(None)):
        """The least distance (m) from the edge ``row`` to the chin; below 0: over it."""
        A, e = self.area, self.towel()[:, row]
        e = e[np.argsort(e[:, 0])]
        return float((A.face[1] - np.interp(A.face[0] + self.off[0], e[:, 0], e[:, 1]) + self.off[1])[at].min())

    def laid(self, row):
        """The edge ``row`` that leads is where it belongs: past the target's end; or it may not go farther, because the chin is there or because the other edge would come off the target."""
        now, legs = self.area.look()[0], self.target == 'lower legs'
        self.best = max(self.best, now)
        if not self.between:                                            # one hand: the edge comes slanting, only the covered share counts
            return now >= 0.98 or self.best > 0.5 and now < self.best - 0.02
        if self.best > 0.6 and now < self.best - 0.04 or not legs and self.chin_gap(row) <= self.way.chin + self.moves.chin:                  # from here on it only gets worse
            return True
        if not legs and self.tips()[:, 1].max() - self.off[1] >= self.area.face[1].min() - self.way.chin:          # the edge is caught behind the hands: when it comes free it must not jump over the chin
            return True
        past, left = self.margins(row)
        self.lay_free = max(self.lay_free, left)                        # so far the other edge lay outside the target; less now: it comes along
        return past >= (min(0.25, self.area.low - BED_END) if legs else 9.0) or past >= self.moves.over and now >= 0.97 or left <= past + self.moves.settle and (past >= 0 or left < self.lay_free - 0.03)

    def mend(self, row, to, y, stop):
        """Folded back, look: if the target is not bare, take the edge ``row`` once more and draw it on ``to`` there (at most to ``y``, until ``stop()``), at most ``again`` times."""
        for _ in range(self.moves.again):
            if self.area.look()[0] <= 0.05:
                return
            try:
                self.take('mend', to, [(row, to)], alone=True)
                self.carry(y, 'mend', stop=stop)
            except Cannot:
                pass
            self.seen = [('before mending', *s[1:]) if s[0] == 'bare' else s for s in self.seen]             # what counts is how it lies when the robots are done
            self.mended, self.on_bed, self.on_mattress = self.mended + 1, 1.0, float('nan')
            self.release('bare')

    # the whole
    def run(self, watch=None):
        first = super().run(watch)
        self.watch, w, A, legs = watch, self.moves, self.area, self.target == 'lower legs'
        lay_peak, self.peak = self.peak, dict.fromkeys(self.peak, 0.0)
        feet, front = 0, self.ny - 1                                    # the towel's two edges
        j, n = np.flatnonzero(A.goal.any(axis=0)), round(100 * w.past)
        self.strip = np.zeros_like(A.goal)
        j = slice(j[-1], j[-1] + n) if legs else slice(max(j[0] - n, 0), j[0])
        self.strip[:, j] = A.body[:, j]
        out = dict(first, lay_cloth_n=lay_peak['cloth'], lay_robot_n=lay_peak['robot_person'], done='', fail='')
        out['lay_good'] = int(first['cover_min'] >= 0.9 and first['head_max'] <= 0.10 and first['head_after'] <= 0.02 and lay_peak['cloth'] <= 10
                              and max(lay_peak['robot_person'], lay_peak['robots']) <= 1 and lay_peak['robot_bed'] <= 5)           # the first laying, by card 338's marks
        away = 1 if legs else -1                                        # the lower legs' towel is drawn up to the hips, the others go towards the feet
        ahead, other = (front, feet) if legs else (feet, front)         # the edge that goes ahead when the towel is drawn away, and the other one
        try:
            if w.grip == 'backwards':                                   # what card 338 left open: the way the towel was laid, driven backwards and forwards again
                was = float(np.median(self.towel()[:, front, 1]))
                self.take('take 1', -1, None)
                self.carry(-1.9, 'fold back', stop=self.bared)
                self.release('bare')
                out['done'] = 'folded'
                self.take('take 2', 1, None)
                self.carry(was, 'lay again')
                self.release('covered')
                out['done'] = 'laid again'
                self.take('take 3', -1, None)
                self.carry(-1.29 - self.way.length, 'take off')
                self.release('off')
                out['done'] = 'taken off'
                raise Cannot('')
            lead = self.take('take 1', away, [(ahead, away), (other, -away)], alone=w.alone)
            tail = other if lead == ahead else ahead
            far = lambda: (lead == ahead or self.straight()) and self.bared() and max(self.pick(i, tail, -away, enough=w.spare + 0.01)['room'] for i in range(2)) >= w.spare + 0.01  # noqa: E731
            fold_to = float(A.face[1].min()) - 0.12 if legs else -1.9
            self.carry(fold_to, 'fold back', stop=far, rest=BED_END + w.foot)
            out['drawn'], out['rest_y'] = int(lead == ahead), float(np.median(self.towel()[:, tail, 1]))
            self.log = 'fold stopped %s: led edge y %.2f, resting edge y %.2f' % (self.stopped, np.median(self.towel()[:, lead, 1]), np.median(self.towel()[:, tail, 1]))
            self.release('bare')
            self.mend(lead, away, fold_to, far)
            out['done'] = 'folded'
            self.take('take 2', -away, [(tail, -away)], alone=w.alone)
            self.best, self.lay_free = 0.0, -9.0
            self.carry(-1.6 if legs else 0.6, 'lay again', stop=lambda: self.laid(tail), loose=w.loose)
            self.shift(tail, 'lay again')
            self.release('covered')
            out['done'] = 'laid again'
            self.take('take 3', -1, [(tail, -1), (lead, 1)] if legs else [(lead, -1), (tail, 1)], alone=True)
            if self.between:
                self.carry(-1.29 - self.way.length, 'take off')           # onto the tray
            else:                                                       # with one hand the towel trails: until all of it is past the bed, then down on the tray's middle
                self.carry(-1.29 - np.hypot(self.way.length, 0.1 * self.nx), 'take off', stop=lambda: self.towel()[:, :, 1].max() < -1.32, rest=-1.70)
            self.release('off')
            out['done'] = 'taken off'
        except Cannot as x:
            out['fail'] = str(x)
        if not np.isfinite(self.sim.data.qpos).all():
            raise FloatingPointError('nonfinite')
        cov = {k: [s[1] for s in self.seen if s[0] == k] for k in ('bare', 'covered', 'off')}
        nan = float('nan')
        over = A.sheet() > -1
        if out['done'] == 'taken off':
            V, tray = self.towel(), self.sim.model.geom('tray')
            by, size = abs(V[:, :, :2] - self.sim.data.geom_xpos[tray.id][:2]), tray.size
            self.on_table = float(((by[:, :, 0] < size[0]) & (by[:, :, 1] < size[1]) & (V[:, :, 2] > self.sim.data.geom_xpos[tray.id][2])).mean())
        out.update(late_min=self.late, on_mattress=self.on_mattress, on_table=self.on_table)
        out.update(bare_min=1 - max(cov['bare']) if cov['bare'] else nan, again_min=min(cov['covered']) if cov['covered'] else nan,
                   left_on=float(over[A.body | A.head | A.neck].mean()) if out['done'] == 'taken off' else nan,
                   face_max=max([s[2] for s in self.seen], default=nan), low_z=self.low, on_bed=self.on_bed if cov['bare'] else nan, near_mm=1000 * self.near,
                   cloth_n=self.peak['cloth'], robot_person_n=self.peak['robot_person'], robot_bed_n=self.peak['robot_bed'], robots_n=self.peak['robots'], grip_n=self.peak['grip'],
                   inside_mm=1000 * self.inside, mended=self.mended, touch_steps=self.touch, seconds_task=first['seconds_task'] + len(self.seen) * STEP)
        return out
