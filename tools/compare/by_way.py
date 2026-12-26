"""Sleeve on by a few points of the hand's way, beside the arm (card 434). The points are where PPO's hand goes in its good runs (the middle
of 28 people), the numbers were then tried by hand on used people, 446000 to 446249, the same for the usual body and for real sizes. Nothing here is learned, but the way comes from PPO and is not
independent of it. When the cloth holds the hand for a second it goes a little back and pulls again. Places are measured from the elbow, in cm: along the forearm towards the wrist; square to it in the arm's plane, towards the shoulder; and out of that plane, to the side
where the hand starts.

    way                        as fixed for the test of card 434
    way|speed=10|past=14|...   other numbers
    way, both skins            the numbers of card 432, for dry and for moist skin
    way, by the elbow          the numbers of card 432, and where the elbow is bent by less than 77 degrees, those of card 434 with the path that turns with the upper arm (card 467)
"""
import numpy as np

from assistive_mujoco.envs.human_params import human_params
from tools.dressing_path.teacher import PathTeacher

# cm/s until the turn, up the upper arm; cm above the forearm; cm past the elbow; cm at least out of the arm's plane there, and the share of it at the furthest point and at the top (None: the same); cm towards the shoulder at the furthest point; cm back towards the elbow at the top; cm back along the way after a second of standing still, then it pulls again; cm up the upper arm, at most; N: stands still over this. Card 432: steps it stands still before it goes back; cm in front of the upper arm at the top, in place of ``back``
NUMBERS = dict(speed=20.0, up_speed=14.0, high=20.5, past=27.0, out=15.0, end_out=0.8, top_out=None, lean=0.0, back=6.0, retry=8.0, top=37.0, on=48.0, hold=8.0, up=0.65, near=6.0, room=0.08, gain=4.0, slow=0.03, thread=0.08, wrong=None, patience=10.0, gap=0.0,
               turns=0.0, straighter=0.0)                                              # card 445: 1: the points beside the upper arm turn with it (they were found where the elbow is bent by about 90 degrees); 2: the furthest point too; straighter=1: only where the elbow is bent by less than 90 degrees
BOTH = 'past=26.94|gap=18.59|top=44.84|patience=2|retry=28.24|end_out=0.6276|hold=7.781|up_speed=17.66|high=17.62|out=15.5'      # card 432, for dry and for moist skin (tools/moist_skin/search.py): at the top beside the upper arm however far the elbow is bent, and when the cloth holds it, it goes back sooner and as far as past the elbow
ELBOW, BENT = 'turns=2', 77.0                                           # card 445, see above; degrees: half way between the straighter arms (64) and most of the usual ones (90 to within a hair, so 90 itself decides nothing)


def frame(shoulder, elbow, wrist, out):
    """The three directions as columns; ``out``: a direction on the side where the hand is, so that the third one points there."""
    f = (wrist - elbow) / np.linalg.norm(wrist - elbow)
    q = shoulder - elbow - ((shoulder - elbow) @ f) * f
    q = q / np.linalg.norm(q)
    n = np.cross(f, q)
    return np.stack([f, q, n if out @ n >= 0 else -n], axis=1)


def numbers(text):
    return {k: float(v) for k, v in (m.split('=') for m in text.split('|') if m)}


class ByWay(PathTeacher):
    by_elbow = False

    def __init__(self, u, person, text='', wrong=0.02, by_elbow=False):
        super().__init__(u, up=0.65)
        self.n, self.by_elbow = {**NUMBERS, **numbers(text)}, by_elbow
        n, e = self.n, np.random.default_rng([341, person]).normal(size=3)
        self.wrong = (wrong if n['wrong'] is None else n['wrong']) * e / np.linalg.norm(e)
        self.room, self.gain, self.slow = n['room'] or None, n['gain'], n['slow'] or None
        self.still, self.until, self.out = 0, None, None
        self.at, self.points, self.thread = 0.0, None, n['thread'] or None      # m: first the opening goes in front of the finger tips and this far over the hand, as in the script (card 343)

    def action(self):
        from tools.dressing_path.ring import ring_up
        u, d, n = self.env, self.env.sim.data, self.n
        if ring_up(u)[0] >= n['up']:
            return np.zeros(u.action_robot_len, np.float32)
        s, e, w = (d.xpos[i] + self.wrong for i in (u.shoulder_id, u.elbow_id, u.wrist_id))
        ee = d.site_xpos[u.ee_site].copy()
        if self.out is None:                                            # the upper side of the arm's plane; the hand's side if that plane stands upright. Kept from step to step: the hand may come close to it
            self.out = np.array([0, 0, 1.0]) + 0.2 * (ee - e) / np.linalg.norm(ee - e)
        M = frame(s, e, w, self.out)
        self.out = M[:, 2]
        if self.thread:
            along = (w - e) / np.linalg.norm(w - e)
            goal = self._onto_the_hand(ee, w + 2 * human_params(u.gender).hand_radius * along, along)
            if goal is not None:
                return self._move(goal - ee, d)
        if self.points is None:
            if self.by_elbow:                                           # once, when the hand is on and the way up the arm begins, by the arm as it is told
                n.update(numbers(ELBOW if (s - e) @ (w - e) < -np.cos(np.radians(BENT)) * np.linalg.norm(s - e) * np.linalg.norm(w - e) else BOTH))
            first, above = 100 * M.T @ (ee - e), M.T @ np.array([0, 0, 1.0]) * [0, 1, 1]      # over the forearm straight above it, because the sleeve hangs down from the hand
            above = above / np.linalg.norm(above)
            before = [p for p in ([24.0, 0, 0] + (n['high'] - 2.5) * above, [13.0, 0, 0] + n['high'] * above) if p[0] < first[0]]
            turn = [-n['past'] / 2, 0, 0] + n['high'] * above
            turn[2] = max(turn[2], n['out'])                            # past the elbow far enough out of the arm's plane, or the edge of the sleeve catches on it
            end, top = n['end_out'] * turn[2], (n['end_out'] if n['top_out'] is None else n['top_out']) * turn[2]
            a = M.T @ (s - e)                                           # with ``gap`` the top is so many cm in front of the upper arm, however far the elbow is bent (card 432); else at one place beside the elbow
            at = [n['gap'] and min(q * a[0] / a[1], 25.0) - n['gap'] or n['back'] - n['past'] for q in (n['top'], n['on'])]
            self.points = np.array([first, *before, [0.0, *turn[1:]], turn, [-n['past'], turn[1] + 7 + n['lean'], end], [at[0], n['top'], top], [at[1], n['on'], top]])
            assert not (n['turns'] and n['gap']), 'gap and turns answer the same question: where is the top when the elbow is bent more or less than 90 degrees'
            if n['turns']:
                a = (M.T @ (s - e))[:2]                                 # the upper arm in the arm's plane: at 90 degrees straight along the second direction
                a = a / np.linalg.norm(a)
                for k in () if n['straighter'] and a[0] >= 0 else (-3, -2, -1) if n['turns'] >= 2 else (-2, -1):
                    x, y = self.points[k, :2]
                    self.points[k, :2] = [y * a[0] + x * a[1], y * a[1] - x * a[0]]
            self.far = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(self.points, axis=0), axis=1))])
        place = lambda: e + M @ np.array([np.interp(self.at, self.far, self.points[:, k]) for k in range(3)]) / 100        # noqa: E731
        near = 100 * np.linalg.norm(place() - ee) < n['near']
        speed = n['speed'] if self.at < self.far[-3] else n['up_speed'] if self.at < self.far[-2] else 4.0
        if self.until is not None:                                      # on its way back
            self.at = max(self.at - 0.1 * speed, self.until)            # also when the cloth holds the hand far behind its place
            if self.at <= self.until and near:
                self.still, self.until = 0, None
        elif u.cloth_force_newtons > n['hold']:
            self.still += 1
            if n['retry'] and self.still >= n['patience']:
                self.until = max(self.at - n['retry'], 0.0)
        else:
            self.still = 0
            self.at = min(self.at + 0.1 * speed * near, self.far[-1])
        return self._move(place() - ee, d)
