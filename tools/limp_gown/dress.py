"""Three ideal hands put the whole gown on a person with one limp arm (hub card #405).

1. The slim hand, already in the gown's left sleeve, takes the limp hand where it lies, lifts the arm and holds it out (tools/limp_arm/hands.py). The gown rides on its tube meanwhile.
2. The two hoops go up both arms, the limp one ahead, and the tabs close behind the neck (tools/cotton_gown/dress.py). The tools let go and leave.
3. The slim hand lays the arm on the lap cushion, lets go and leaves through the cuff. Then ten seconds in which nobody touches the gown.

What the hands know: the person's joints, all wrong by the same 2 cm (a held hand is felt in the jaws, so there they are right), the arm's weight up to 15 % wrong, how thick the arm is, and how hard cloth
and tools press.
"""
import os

import mujoco
import numpy as np

from assistive_mujoco.envs.agents.sleeve import CLOTH_CONTACT_BIT
from assistive_mujoco.envs.human_creation import PREFIX
from assistive_mujoco.envs.human_params import RIGHT_ARM_JOINTS
from tools.cotton_gown.dress import about_z, unit
from tools.cotton_gown.scene import SIDES, UP, CottonGown, frame_of
from tools.gown.lock import CATCH, GRAMS, TIP
from tools.gown.scene import up_the_arm
from tools.limp_arm import hands, scene as limp, slim
from tools.limp_arm.scene import TOOL_BIT
from tools.limp_arm.hands import Hands, Hold, Reach, ahead, capped, norm
from tools.limp_gown.counts import Counts
from tools.limp_gown.gown import EasyGown
from tools.limp_gown.hoops import TABS, V as GOWN, Dresser
from tools.limp_gown.taking import Taking
from tools.limp_gown.scene import Env, add_gown, good_arm, hold_out, size_for, threaded

GOWN = dict(GOWN, vmax=0.15, lead=0.30, soft=5.0, hard=8.5, relax=0.0, gap=0.04, there=0.02, push_on=0.0, loose=0.12, tie=45.0, mu=0.0, inch=0.02, calm=99.0, far_back=0.06, bite=0.06, stir_to=1.0, stir_lock=0.0, slow=1.5, tries=6, alone=1, limit=90.0, speed=0.12, out=1.3, lift=0.01, draw_back=0.15, sideways=1.3, turn_in=0.7, yield_=0.004, reflex=0.0003, most_off=0.06, room=0.02, follow=0.001, follow_most=0.03, hangs=3.2, tab=0.17, slide=0.28, fit=0.01, rest=0.03, near=0.05, ribbon=1.0, slip=1.5, least=0.15, lag=0.05, unhook=0.5, more_back=0.015, clear=0.05, feels=0, front=0.0, cuff=0.0, slit=0.0, lining=0.2, hook_low=0.08, hook_y=0.04, scoop=0, lace=1.0, aside_out=0.40, unhoop=0.15, exit=1, exit_far=0.34, exit_back=0.03, exit_down=-0.05, again=3, undo=0.10, stir_hand=0.015, lean=0.0, haul=0.09, haul_lean=0.35, haul_hard=8.5, haul_s=4.0, haul_stir=0.0, haul_feel=2.0, haul_off=0.02, wind_in=4, by=1.3, gentle=1.0, follow_good=1.0,
            by_lock=0.0, shun=0.0, upto=0.0, neck_room=0.0, neck_push=0.03, come=0.0, firm=0.0, skin=0, tol=0.0, own=0.0, out_first=0.0, free=0, stir_free=0.02)
# skin: contacts that give way like a measured body (card #513): 0: as before, 1: arm, 2: its soft end, 3: bone; with ``dress_step=0.0025|lay_step=0.0025``
# firm: how firm the cloth's contacts are (both ends of MuJoCo's solimp), 0: as before, 0.9 to 0.95, with which light cloth sinks 1 to 3 cm into the arm; 0.999: 1 to 3 mm (cards #508, #469); own: 1: a hoop does not follow what draws it to the other hoop: that is the gown between them, not the arm. It had come 3 cm off the arm's middle that way, and the gown's back then lay against the arm's outer side (card #469); out_first: 1: the clamps point sideways from the start, so that the gown's back hangs beside the arms and not across the hand, and the gown appears without lying in the arm (see ``hang_up``); free: how often a hoop that is stuck anywhere on the arm, not only at the hand, goes back by ``undo`` m, and comes again in circles of ``stir_free`` m (card #469); tol: the solver's tolerance, 0: MuJoCo's usual 1e-8
# by_lock, shun, upto, neck_room, neck_push, come: cards #457's and #492's gentler way (cotton_gown/dress.py says what each is), off by default; ``gentler=1`` turns them on (card #469)
# by: what the tools slow down and stop for: 0: all presses on the person added up, which no sensor on a robot can feel; 1: what the robot adds, as force sensors in its wrists feel it once the gown's weight is taken off (counts.py), times this: with 1.3 they stop at 6.5 N
# wind_in: how many of the ten pieces of each hoop, from its lower end up, wind back into the motor's box once the armhole is free, as the tape of a tape measure does: a hoop that is moved up to the shoulder would jam the arm between its lower end and the clamp (31 N)
# entry (card #425): m that the good hand enters its hoop beside the middle, 0.045; 0 with robot arms, whose joints give way: the hand then lay 6 cm off the middle and hit the steel (27 N)
# follow_good: how far the good side's hoop may follow the sleeve's pull while it passes the hand, times follow_most; 0 with robot arms: there the gown itself pulls the hoop towards the person's middle, and the hand came 8 cm off the hoop's middle, against the steel
# gentle: how many times slower a hoop passes over the hand, and how many times earlier it stops there: the hand slips off a fold and knocks against the steel (23 N for 0.1 s with a robot); 1.5 with robot arms
# haul_hard, haul_s, haul_stir: N at which that stops, s that it goes on without getting further, m, the circles in which the tools go meanwhile; haul_feel: N with which a tool may press through the gown before it goes back; haul_off: m that the clamps' ends move back and aside meanwhile, away from the back of the head
# lean: rad that the hoop's top leans over the shoulder while the neck closes, its lower end staying in the armpit (card #425); 0.4 here pressed the front onto the chest and the neck stayed open; haul: once the lock has caught, the clamps, which still hold the shoulder seams, draw the gown up onto the shoulders until their ends are this near (m) to the lock, 0: not; haul_lean: rad that the hoops lean further for that
# exit: 2: the opened hoops go back down the arms the way they came, ``exit_far`` m, until the cuffs are behind them, and only then aside: the gown's lower part, which hangs outside round them, stays where it is; 1: they leave straight aside: the clamp swings out over the shoulder, the hoop goes down by ``exit_down`` m, so that the cloth no longer lies on its lower end (below 0: up, for a hoop whose lower half is wound in), and aside; 0: card #405's way, turning out from under the arm, which lifted the gown (11 to 15 N); exit_back: m back along the clamp first
# again, undo, stir_hand: a hand that is caught in the folds of its sleeve: the hoop goes back by ``undo`` m, at most ``again`` times, and comes again in circles of ``stir_hand`` m
# unhoop: share of the way to the lock at which the hoops let go of the armholes, from the armpit up, and only the clamps go on (card #425): with them the hoops had pulled the armholes up against the underside of the arms; 9: not
# aside_out: m that each hoop goes straight aside at the end, a little down: its lower end reaches under the arm, and where it only went up it took the gown's lower part along and held it for all of the ten seconds (card #442); 0: not
# cuff, slit, lining, hook_low, hook_y, scoop: the gown's cut, tools/limp_gown/gown.py; lace: N with which the laces of a sleeve that is open along the top are wound in once the lock has caught
# follow: m per N and 0.1 s that a hoop moves across its arm, the way the sleeve pulls it, so that the arm comes to its middle whatever was told; at most follow_most; lag: m that a tool may be behind before its goal goes on; unhook: share of the closing at which the hook on the stem lets the lower back go (9: with the rest); fit: m that the ribbons are drawn out beyond what the told distance asks for (0: always ``tab``); slide: m that a tab can be pushed out to when the gown presses before its end is there; rest, ribbon: m, N, see ``shorten``; clear: m that a hoop's lower end stays above the lap cushion; feels: 1: a tool also feels the cloth that it squeezes against the arm; more_back: m that both hoops go back when the sleeves press before the clamps have come far; least: share of the upper arm that both armholes must have reached before the lock closes, which takes them further up; hangs: N on each tool while the gown only hangs from it, read once
# reflex: m per N and physics step that a tool gives way at once where it touches the person; yield_: m per N and 0.1 s that the clamp moves away from where it presses on the person while the lock closes, its tip staying on its way; room: m kept free over the shoulder; most_off: m that a tip may be asked for beyond its place, as the gown holds it back
# front: how many times as wide as usual the gown's front is, 0: by its size (scene.SIZES); push_on: m that the hoops go up the arms again while the clamps close; gap: m between hoop and shoulder at the end of the way; there: m from the end of its way at which a hoop has arrived; relax: m, both hoops go back this far before the lock, so that the sleeves no longer drag on
# the arms; bite, inch, slow, tries: the two hoops take turns,
# see ``dress``; loose: share of the way to the lock that the
# tips go back when the gown presses too hard; out: rad that the clamps swing
# outwards when the tools leave, away from the neck, after they have risen by ``lift`` (m) and gone back along themselves by ``draw_back``; lead: m, the limp arm's hoop is this far ahead of the other; sideways: rad that the clamps point outwards on the way, up to the share ``turn_in`` of the upper arm: pointing ahead they
# run into the upper arm of a bent elbow, and the gown's back hangs from them across the arm
MINE = dict(step=0.002, dress_step=0.005, lay_step=0.005, late=1, fuse=1, back=0.45, wait=0.10, straight=0.94, below=-10.0, raise_to=1.34, long=0.60, cover=1, further=0.0, squeeze=1.5, quick=1, spread=0.0, round_to=0.0, wrap=0.0, soft_open=1, careful=1, give_in=1.5, centre=2.0, rim=0)
# rim: 1: the lap cushion's edges are round for the cloth, as a cushion's are; the seam of the gown had caught on the sharp edge of the box (card #469: 10 to 39 N)
# careful: 1: the slim hand goes by touch (taking.py, card #469), 0: card #442's way; give_in: N with which it leans forward while its jaws close round a hand that they have touched; centre: N with which it goes up or down where only the upper or only the lower bars feel the hand
# spread, round_to: degrees, how far each bar of a jaw is above or below the middle and how far it goes round behind the hand, 0: card #369's 34 and 40; wrap: m that the bars go on along the forearm, as a cuff; soft_open: 1: the opened jaws give way (1 Nm) and the hand rises as soon as it feels the lap cushion (card #442)
# quick: 1: conjugate gradients in place of Newton's method while the gown is there, to the same tolerance (card #425); squeeze: Nm with which each jaw holds on (card #369: 1.5); further: m that the gown waits further behind the hand than card #369's sleeve
# s, the physics step while the slim hand takes, lifts or lays down the arm, and while the gown is drawn; late: 1: the gown comes on the slim hand's tube only when the arm is lifted (the taking and
# lifting then goes without a gown in the simulation, forty times as fast); m, how far in front of the hand the slim hand starts; m, how high the good side's tool waits above the hand; see WAY; fuse: 1: while the gown is drawn the
# hand sits in the closed jaws as a ball in its socket, so that the step can be longer; how hard the bars press is read before and after; cover: 1: a thin smooth mitten
# is over the jaws and the hand, so that the sleeve does not catch on the bars (carers put a plastic bag over the hand)


SKINS = ('', 'arm', 'soft end', 'bone')
CARD_405 = dict(soft_open=0, g_hook_low=0.02, g_hook_y=-0.02, g_rest=0.09, g_near=0.015, g_aside_out=0.0, g_exit=0, g_unhoop=9.0, g_lean=0.0, g_haul=0.0, g_again=0, g_wind_in=0, g_by=0, g_lining=0.0, g_gap=0.02)      # way card405=1: the gown and the hands as they were in that card


GENTLER = dict(by_lock=1.8, shun=1.0, upto=0.35, neck_room=0.035, neck_push=0.03, come=0.1)      # way gentler=1
CARD_469 = dict(rim=1, g_own=1, g_out_first=1, further=0.04, g_haul_feel=5, g_free=2, g_least=0.08, g_neck_room=0.035, g_by=1.1, g_by_lock=1.3, g_limit=140)      # way card469=1; with robots and careful hands
CARD_442 = dict(careful=0, raise_to=1.48)      # way card442=1: the hands as they were in that card


def physics(step):
    """The limp arm's modules read their step from here."""
    hands.STEP = limp.STEP = step


ALONE = ('set down', 'open the jaws', 'let go', 'leave', 'rest', 'alone', 'sleeve let go')       # the limp arm lies on the lap


LAP_BIT = 1 << 20                                            # only the slim hand's bars and the lap cushion: they feel each other also while the hand sits in the jaws as a ball in its socket. Before, the bars went into the cushion unnoticed and came out of it with 27 to 844 N when they were made solid again (cards #405, #442)
LETS_GO, OPEN_NM = ('open the jaws', 'let go', 'leave', 'rest', 'alone'), 1.0   # the slim hand's stages once its jaws open round the hand; Nm, what the open jaws and the wrist hold then
CUSHION = 0.17                                               # m, half the lap cushion's width: under the limp arm only, as the gown's right back half catches on the corner of one that goes over both thighs


class Room(Reach):
    WIDE = CUSHION


def between(a, b, x):
    """The direction ``x`` of the way from ``a`` to ``b`` (unit vectors)."""
    c = float(np.arccos(np.clip(a @ b, -1, 1)))
    return a if c < 1e-3 else (np.sin((1 - x) * c) * a + np.sin(x * c) * b) / np.sin(c)


class NotLifted(Exception):
    """The limp arm was not taken or did not come up; ``pressed``: how hard anything pressed on the person meanwhile (N)."""

    def __init__(self, light):
        super().__init__(light.why or 'no way')
        self.pressed = light.worst[0]


class Failed(Exception):
    pass


class Bare(limp.Scene):
    WIDE = CUSHION
    """The person alone, to see where the arm falls."""


class Tools(Dresser):
    """The two hoops with their clamps."""
    shift, aside, following, touched, turn, leaning, at_hand = {s: np.zeros(3) for s in SIDES}, {s: np.zeros(3) for s in SIDES}, True, False, None, 0.0, False

    def __init__(self, h, **v):
        self.h, self.g, self.m, self.d, self.person = h, h.gown, h.m, h.d, h.who['person']
        self.v = v = dict(GOWN, **v)
        self.env = Env(h, self.g)
        self.wrong, self.arm_r, self.wide = h.wrong, h.radius['upper'], self.g.wide
        radius = lambda part: max(float(self.m.geom_size[g][0]) for g in self.env.human_geoms if self.m.body(self.m.geom_bodyid[g]).name.endswith(part))      # noqa: E731
        self.shoulder_r, self.neck_r = radius('_pecs'), radius('/neck')
        v['tab'] = v['tab'] or v['longer'] + next((t for r, t in TABS if self.shoulder_r <= r), TABS[-1][1])
        for s in SIDES:                                      # the tab of the lock hangs at the corner
            k = self.g.corner(s)
            self.g.mass[k] += GRAMS / 1000
            self.m.body_mass[self.g.vbody[k]] += GRAMS / 1000
        self.t, self.now, self.phase = 0, 0.0, 'hang'
        self.caught = self.gave = False
        self.tips_apart, self.magnet_n, self.pull, self.row = 9.0, 0.0, dict.fromkeys(SIDES, 0.0), {}
        self.p, self.R, self.swing, self.goal, self.gone, self.backing = {}, {}, {}, {}, False, False
        self.shift, self.shy, self.aside, self.touched = {s: np.zeros(3) for s in SIDES}, {s: np.zeros(3) for s in SIDES}, {s: np.zeros(3) for s in SIDES}, False
        self.mine = {s: set(int(k) for k in self.g.geoms[s]) for s in SIDES}      # the parts of each tool
        self.ends, self.meet = dict.fromkeys(SIDES, 9.0), np.zeros(3)      # where a hoop's way ended because it touched the person, and how far the place where the tips meet has moved

    def hang(self, p, R):
        """The left hoop is at ``p``, turned by ``R``; the other one beside it."""
        wide = 0.5
        P = threaded(self.g.wide, self.g.front, self.v['cuff'], self.v['slit'], self.v['hook_low'], self.v['scoop'], self.v['hook_y'])
        self.g.place(p + (P - [wide / 2, 0, 0]) @ R.T)
        for s in SIDES:
            self.p[s], self.R[s], self.swing[s] = p - (0 if s == 'left' else wide) * R[:, 0], R if s == 'left' else frame_of(s, R[:, 1]), 0.0
            self.goal[s] = (self.p[s], self.R[s], 0.0)
        self.stood = dict(self.p)
        self.take_hold()

    # ---------------------------------------------------------------- what it knows
    def arm(self, s):
        a = super().arm(s)
        if s == 'left':
            a.shoulder, a.elbow, a.wrist, a.tip = self.h.seen()
            a.along = unit(a.wrist - a.elbow)
        return a

    def path(self, s):
        if s == 'right':
            return super().path(s)
        v, a, (x, X) = self.v, self.arm(s), self.h.tube_at()
        P = np.array([x - self.h.behind() * X[:, 1], a.tip, a.wrist, a.elbow, a.shoulder + (self.shoulder_r + v['gap']) * unit(a.elbow - a.shoulder)]) + np.outer([0, 0, 0, 0.5, 1], [0, 0, v['rise']])
        return P, np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]), a

    def goal_on_arm(self, s, at):
        """For the limp arm: along the slim hand's tube, over both hands, along the forearm, round the elbow and up."""
        v = self.v
        if s == 'right':
            p, R, _, far = super().goal_on_arm(s, at)
            return self.above(p + self.shift[s] + self.aside[s], R), R, self.swing_at(at, far), far
        P, far, a = self.path(s)
        on, x = float(np.interp(at, far[:3], [0, 0.5, 1])), float(np.interp(at, [far[3] - v['before'], far[3] + v['turn']], [0, 1]))
        look = unit((1 - on) * self.h.tube_at()[1][:, 1] + on * unit((1 - x) * unit(a.elbow - a.wrist) + x * unit(a.shoulder - a.elbow)))
        p, R = np.array([np.interp(at, far, P[:, k]) for k in range(3)]), frame_of(s, look)
        p = p - float(np.interp(at, [far[1], far[3], far[-1]], [0, v['inner'], v['end']])) * R[:, 0]
        c = float(np.interp(at, [far[3], far[-1]], [0, -v['back_turn']]))
        swing = self.swing_at(at, far)
        return self.above(p + self.shift[s] + self.aside[s], R), R @ about_z(c), swing, far

    def above(self, p, R):
        """Over the lap cushion the hoop is lifted, so far as the arm in it allows, until its lower end is ``clear`` m above that: with a big hoop the gown was pressed onto the lap."""
        m, d = self.h.m, self.h.d
        g = m.geom(PREFIX + 'cushion').id
        x, half, Q = d.geom_xpos[g] + self.h.wrong, m.geom_size[g], d.geom_xmat[g].reshape(3, 3)          # its thin side is its own y
        if not self.v['clear'] or np.any(np.abs((p - x) @ Q)[[0, 2]] > half[[0, 2]] + 0.05):
            return p
        low = p[2] - self.g.r * np.hypot(R[2, 0], R[2, 2])
        return p + [0, 0, float(np.clip(x[2] + half[1] + self.v['clear'] - low, 0, max(0.0, self.g.r - self.arm_r - 0.015)))]

    def swing_at(self, at, far):
        v = self.v
        return float(np.interp(at, [far[1], far[2] + 0.02, far[3] + v['turn_in'] * (far[-1] - far[3]), far[-1]], [-v['sideways'] * v['out_first'], -v['sideways'], -v['sideways'], v['inwards'] - v['back_turn']]))

    def wait_goal(self):
        """The good side's tool waits in front of the good hand, but no further from the other tool than the gown is wide."""
        p, R, a, _ = self.goal_on_arm('right', 0.0)
        q = self.p['left']
        return q + (p - q) * min(1.0, 0.55 * self.g.front / norm(p - q)), R, a

    # ---------------------------------------------------------------- moving
    def step(self):
        h, most = self.h, 0.0
        h.stage = 'gown: ' + self.phase
        for _ in range(round(0.1 / hands.STEP)):
            if not h.moved():
                raise Failed(h.why)
            most = max(most, self.force())
        self.t += 1
        self.now = most
        if os.environ.get('PROGRESS') and self.t % 20 == 0:      # a run can take an hour: where it is
            with open(os.path.join(os.environ['PROGRESS'], '%d_%s.txt' % (h.who['person'], os.getpid())), 'a') as f:
                f.write('%s | %.0f %s at %s up %.2f %.2f push %.1f part %.1f robot %.1f\n' % (h.asked.get('quick'), self.t / 10, self.phase, {s: round(float(x), 2) for s, x in getattr(self, 'at', {}).items()}, up_the_arm(self.env, 'left', 'armhole'), up_the_arm(self.env, 'right', 'armhole'), h.counts.push, h.counts.part, h.now['robot']))
        if self.phase in ('up the arms', 'relax'):           # where a tool itself touches the person, it moves away from there
            felt = self.pushed()
            self.touched = max(norm(f) for f in felt.values()) > 0.5
            for s in SIDES:
                self.aside[s] = capped(0.98 * self.aside[s] + capped(self.v['yield_'] * felt[s], 0.01), 0.05)
                if self.v['shun'] and self.phase == 'up the arms' and norm(felt[s]) > self.v['shun'] and self.reached(s) > 0.25:
                    self.at[s] -= 0.01                       # its hand is through: here its way ends (card #457)
                    self.ends[s] = min(self.ends[s], self.at[s])
        if self.phase in ('up the arms', 'relax', 'lock') and self.following:
            for s in SIDES:
                if self.at[s] > self.path(s)[1][2]:          # the hand is in the sleeve
                    y, f = self.goal[s][1][:, 1], self.drawn(s) + [0, 0, self.v['hangs']]
                    if self.v['own']:
                        u = unit((self.p['right' if s == 'left' else 'left'] - self.p[s]) * [1, 1, 0])
                        f = f - self.v['own'] * max(0.0, float(f @ u)) * u
                    self.shift[s] = capped(0.96 * self.shift[s] + capped(self.v['follow'] * (f - (f @ y) * y), 0.004), self.v['follow_most'] * (1.0 if s == 'left' else self.v['follow_good'] + (1 - self.v['follow_good']) * float(np.clip((self.at[s] - self.path(s)[1][2] - 0.17) / 0.10, 0, 1))))

    def force(self):
        """What the tools go by (N)."""
        by = self.v['by_lock'] if self.v['by_lock'] and self.phase in ('lock', 'tighten') else self.v['by']
        f = by * self.h.counts.push if by else self.h.now['all']
        return f * self.v['gentle'] if self.at_hand else f

    def wave(self):
        return 2 * np.pi * self.v['stir_hz'] * self.t / 10

    def ask(self, s, at):
        """The tool of this side goes to ``at`` metres along its arm; how far that is from the end of its way."""
        v = self.v
        p, R, a, far = self.goal_on_arm(s, at)
        if v['stir'] and s in (self.turn, None if v['alone'] else s) and far[2] + 0.12 < at < far[3] + v['stir_to']:
            c = self.wave()
            p = p + (v['stir_free'] if getattr(self, 'freed', {}).get(s) else v['stir']) * (np.cos(c) * R[:, 0] + np.sin(c) * R[:, 2])
        elif s == self.turn and getattr(self, 'undone', {}).get(s) and at < far[2] + 0.12:
            c = self.wave()
            p = p + v['stir_hand'] * (np.cos(c) * R[:, 0] + np.sin(c) * R[:, 2])
        self.goal[s] = (p, R, a)
        end = far[-1]
        if v['upto']:                                        # not into the armpit: closing the lock draws the gown further up (card #457)
            arm = self.arm(s)
            end = min(end, far[3] + v['upto'] * norm(arm.shoulder - arm.elbow))
        return min(end, self.ends[s]) - at

    def reached(self, s):
        """How far the hoop is up the upper arm, 0 at the elbow and 1 at the shoulder, by what the robot knows."""
        a = self.arm(s)
        u = a.shoulder - a.elbow
        return float((self.g.pose(s)[0] - a.elbow) @ u / (u @ u))

    def caught_hand(self, s, at):
        """The hoop has come to the hand but not past it: the hand is in the folds."""
        return s == 'right' and at < self.path(s)[1][2] + 0.12

    def dress(self):
        """The two hoops take turns: one goes ``bite`` further, or as far as the force allows, and then back by ``inch``, so that its sleeve no longer drags on the arm while the other one goes."""
        v, at = self.v, dict.fromkeys(SIDES, 0.0)
        self.at, self.phase, start, self.undone = at, 'up the arms', self.t, dict.fromkeys(SIDES, 0)
        self.leaning, freed = 0.0, dict.fromkeys(SIDES, 0)
        self.freed = freed
        most, idle, turns, last = dict.fromkeys(SIDES, 0.0), dict.fromkeys(SIDES, 0), dict.fromkeys(SIDES, 0), None
        while self.t < start + 10 * v['limit']:
            left = {k: self.ask(k, at[k]) for k in SIDES}
            open_ = [k for k in SIDES if idle[k] < v['tries']]
            if not open_:
                break
            s = min(open_, key=lambda k: (k == last and idle[k] > 0, -(left[k] + (v['lead'] if k == 'left' else 0))))      # who is behind goes, but not twice in vain
            self.turn = s
            first, slow, last, turns[s] = at[s], 0, s, turns[s] + 1
            while at[s] < first + v['bite'] and slow < 10 * v['slow'] and left[s] > v['there'] and self.t < start + 10 * v['limit']:
                far = self.goal_on_arm(s, at[s])[3]
                pace, self.at_hand = self.pace(), far[1] - 0.05 < at[s] < far[2] + 0.03 if s == 'left' else far[2] - 0.03 < at[s] < far[2] + 0.17
                self.backing = pace < 0
                if self.behind(s) < v['lag'] or pace < 0:
                    at[s] = float(np.clip(at[s] + v['speed'] / (v['gentle'] if self.at_hand else 1) * 0.1 * pace, 0, at[s] + left[s]))
                slow = slow + 1 if pace < 0.2 or self.h.mine['careful'] and self.behind(s) >= v['lag'] else 0      # a hoop that is held up does not wait for ever
                left = {k: self.ask(k, at[k]) for k in SIDES}
                self.step()
            self.at_hand = False
            idle[s] = v['tries'] if left[s] <= v['there'] else 0 if at[s] > most[s] + 0.01 else idle[s] + 1
            most[s] = max(most[s], at[s])
            stuck = idle[s] >= 2 and freed[s] < v['free'] and left[s] > 0.04
            if stuck:                                        # the sleeve holds on to the arm: far enough back that it slides off again
                freed[s] += 1
            if stuck or idle[s] and self.caught_hand(s, at[s]) and self.undone[s] < v['again']:
                self.undone[s], idle[s], most[s], top, self.backing = self.undone[s] + (not stuck), 0, 0.0, at[s], True
                while at[s] > max(0.0, top - v['undo']):
                    at[s] = max(0.0, at[s] - 0.012)
                    for k in SIDES:
                        self.ask(k, at[k])
                    self.step()
            if at[s] > self.goal_on_arm(s, at[s])[3][2]:         # the hand is in the sleeve
                top, self.backing = at[s], True
                while at[s] > top - v['inch'] + 1e-6 or self.now > v['calm'] and at[s] > top - v['far_back']:      # and further, until its sleeve presses only a little
                    at[s] -= 0.01
                    for k in SIDES:
                        self.ask(k, at[k])
                    self.step()
        self.row.update(turns=sum(turns.values()), freed=sum(freed.values()))
        self.row.update(held_l=up_the_arm(self.env, 'left', 'armhole'), held_r=up_the_arm(self.env, 'right', 'armhole'), mid_l=up_the_arm(self.env, 'left'), mid_r=up_the_arm(self.env, 'right'))

    def move(self):
        """Between two looks the tools stand still as soon as the gown presses too hard, unless they are going back; and a tool that touches the person gives way at once."""
        if self.phase in ('up the arms', 'lock') and not self.backing and not self.touched and self.force() > self.v['hard']:
            for s in SIDES:
                self.d.ctrl[self.g.motor[s]] = self.swing[s]
            return self.drive()
        super().move()

    def give_way(self):
        """A tool that touches the person moves back from there at once, whatever its goal is."""
        if self.phase in ('up the arms', 'relax', 'let go'):
            for s, f in self.pushed().items():
                if norm(f) > 1.0:
                    self.p[s] = self.stood[s] + capped(self.v['reflex'] * f, 0.2 * hands.STEP)
                    far = self.p[s] - self.goal[s][0]
                    if self.h.mine['careful'] and norm(far) > 0.10:      # not away with the hand that leans on it (card #469: 45 cm, and 30 N)
                        self.p[s] = self.goal[s][0] + capped(far, 0.10)
        self.stood = dict(self.p)

    def drive(self):
        self.give_way()
        super().drive()

    def way_out(self, s, p, R, a):
        u = np.cos(a) * R[:, 1] - np.sin(a) * R[:, 0]          # first back along the clamp, away from the neck, and only a little up: the head is above it
        if self.v['exit'] == 2:
            away, back = -self.v['out'], [self.goal_on_arm(s, self.at[s] - d)[:2] for d in np.arange(0.0, self.v['exit_far'] + 0.01, 0.0425)]
            q, Q = back[-1]
            side = unit(Q[:, 0] * [1, 1, 0])
            return [(p, R, 0.5 * away), (p, R, away)] + [(x, X, away) for x, X in back] + [(q + d * side, Q, away) for d in (0.15, 0.30, 0.30 + self.v['aside_out'])]
        if self.v['exit']:
            x = R[:, 0] * [1, 1, 0]
            q = p - self.v['exit_back'] * u * [1, 1, 0]
            low = q - [0, 0, self.v['exit_down']]
            away = -self.v['out']
            if self.v['exit_down'] < 0:                        # the lower half of the hoop is wound in: off the shoulder, up and away from the neck and the chin
                up = lambda k: p - k * (0.08 * unit(u * [1, 1, 0]) + [0, 0, self.v['exit_down']])      # noqa: E731
                q = up(1.0)
                return [(up(0.4), R, a), (q, R, a), (q, R, 0.5 * away), (q + 0.20 * unit(x), R, away), (q + (0.20 + self.v['aside_out']) * unit(x), R, away)]
            return [(p, R, 0.5 * away), (q, R, away), (low, R, away), (low + 0.20 * unit(x), R, away), (low + (0.20 + self.v['aside_out']) * unit(x), R, away)]
        first, *rest = super().way_out(s, p + [0, 0, self.v['lift']], R, a)
        back = p - self.v['draw_back'] * u + [0, 0, self.v['lift']]
        ends = [(rest[-1][0] + [UP[s] * self.v['aside_out'], 0, -0.25 * self.v['aside_out']], rest[-1][1], -self.v['out'])] if self.v['aside_out'] else []
        return [(p + [0, 0, self.v['lift']], R, a), (back, R, a), (back, R, -self.v['out']), (first[0], first[1], -self.v['out'])] + [(q, Q, -self.v['out']) for q, Q, _ in rest] + ends

    def shorten(self):
        """Each tab is a ribbon on a small reel, like a dog lead's or a seat belt's: the clamp holds it drawn out to ``tab``; once the lock has caught, it winds itself in to ``rest``, with no more
        than ``ribbon`` N, and gives some out again only above ``slip`` N."""
        v, k = self.v, self.g.neck
        if self.caught and not self.gave and self.phase != 'lock' and self.g.laces and self.now < v['hard']:
            self.g.tighten(hands.STEP, v['lace'])
        if not v['ribbon'] or not self.caught or self.gave or self.phase == 'lock':
            return
        least, now = 2 * v['rest'] + 2 * TIP + CATCH, float(self.m.tendon_range[k, 1])
        pull = self.g.strap_on_neck() / 2
        if now > least and pull < v['ribbon'] and self.now < v['hard'] - 1:
            self.m.tendon_range[k, 1] = max(least, now - 0.08 * (1 - pull / v['ribbon']) * hands.STEP)
        elif pull > v['slip']:
            self.m.tendon_range[k, 1] = min(now + 0.40 * hands.STEP, 2 * v['tab'] + 2 * TIP + CATCH)

    def drawn(self, s):
        """The force of the gown on this tool (N, world axes): what hangs on its grip, and what cloth between tool and arm pushes back with."""
        d, f = self.d, np.zeros(6)
        k = (d.efc_type == int(mujoco.mjtConstraint.mjCNSTR_EQUALITY)) & np.isin(d.efc_id, self.g.grips[s])
        out = -d.efc_force[k].reshape(-1, 3).sum(axis=0) if k.any() else np.zeros(3)
        if self.v['feels']:
            for i in np.flatnonzero((d.contact.flex[:d.ncon] >= 0).any(axis=1)):
                c = d.contact[int(i)]
                for g, sign in ((int(c.geom[0]), -1.0), (int(c.geom[1]), 1.0)):
                    if g in self.mine[s] and c.efc_address >= 0:
                        mujoco.mj_contactForce(self.m, d, int(i), f)
                        out += sign * c.frame.reshape(3, 3).T @ f[:3]
        return out

    def pushed(self):
        """How the person pushes back on each clamp now (N, world axes): a force sensor in each tool."""
        m, d, f, out = self.m, self.d, np.zeros(6), {s: np.zeros(3) for s in SIDES}
        for i in range(d.ncon):
            c = d.contact[i]
            a, b = int(c.geom[0]), int(c.geom[1])
            for s in SIDES:
                for tool, other, sign in ((a, b, -1.0), (b, a, 1.0)):
                    if tool in self.mine[s] and other >= 0 and self.h.is_person[other]:
                        mujoco.mj_contactForce(m, d, i, f)
                        out[s] += sign * c.frame.reshape(3, 3).T @ f[:3]
        return out

    def squeezed(self):
        """As ``pushed``, and what each clamp presses through the gown."""
        d, f, out = self.d, np.zeros(6), self.pushed()
        for i in np.flatnonzero((d.contact.flex[:d.ncon] >= 0).any(axis=1)):
            c = d.contact[int(i)]
            for g, sign in ((int(c.geom[0]), -1.0), (int(c.geom[1]), 1.0)):
                for s in SIDES:
                    if g in self.mine[s] and c.efc_address >= 0:
                        mujoco.mj_contactForce(self.m, d, int(i), f)
                        out[s] += sign * c.frame.reshape(3, 3).T @ f[:3]
        return out

    def clamp_goal(self, s, tip, base, lean=0.0):
        """As card #425's: with the hoop's top leaning by ``lean`` towards the shoulder."""
        L, a = self.g.long + self.v['tab'], self.arm(s)
        u = unit(tip - base)
        top = tip - L * u
        R0 = frame_of(s, unit(a.shoulder - a.elbow)) @ about_z(-self.v['back_turn'])
        z = UP[s] * (np.cos(lean) * R0[:, 2] * UP[s] + np.sin(lean) * R0[:, 1])
        z = unit(z - (z @ u) * u)
        x = unit(R0[:, 0] - (R0[:, 0] @ z) * z)
        R = np.array([x, np.cross(z, x), z]).T
        return top - UP[s] * self.g.r * z, R, float(np.arctan2(-u @ x, u @ R[:, 1])), top, u

    def lock_goal(self, s, at, share, first, off):
        """As card #425's, but the clamp stays clear of the shoulder it goes over, by what the tool knows and by what it feels."""
        v = self.v
        meet = self.neck_at() + [0, self.neck_r + self.v['back'], self.v['high']] + self.meet
        top = self.goal_on_arm(s, at)[0] + [0, 0, self.g.r]
        a, b = first - top, meet + [UP[s] * TIP, 0, 0] - top     # the tip goes round the hoop's top: on a straight way the clamp, which is longer than that is far, would push the hoop back down the arm
        want = top + ((1 - share) * norm(a) + share * norm(b)) * between(unit(a), unit(b), share) + [0, 0, 0.02 * np.sin(np.pi * share)]
        base = top + self.shy[s] + v['stir_lock'] * np.array([np.cos(self.wave()), 0, np.sin(self.wave())])
        x, lean = self.arm(s).shoulder, v['lean'] * min(1.0, 2 * share) + self.leaning
        base = base + 2 * self.g.r * np.sin(lean) * unit(x - self.arm(s).elbow)
        for _ in range(3):                                   # up until the line from the hoop's top to the end of the clamp passes over the shoulder
            u = unit(want + off - base)
            k = float(np.clip((x - base) @ u, 0, self.g.long))
            low = self.shoulder_r + self.v['room'] - norm(base + k * u - x)
            if low <= 0 or not self.v['room']:
                break
            base = base + [0, 0, low]
        p, R, a, _, _ = self.clamp_goal(s, want + off, base, lean)
        return p, R, a, want

    def leave(self):
        """As card #425's, but a tool that touches the person moves away from where it touches."""
        v, self.phase = self.v, 'let go'
        for s in SIDES:
            self.g.let_go(s)
        for k in range(3):
            for s in SIDES if v['unhoop'] < 99 else ():      # otherwise they are open already
                self.g.open_rods(s, (k + 1) / 3)
            self.step()
        way, fast = {s: self.way_out(s, *self.goal[s]) for s in SIDES}, v['vmax']
        v['vmax'], shy = v['vout'], {s: np.zeros(3) for s in SIDES}
        for k in range(len(way['left'])):
            for _ in range(80):
                v['vmax'] = v['vout'] * float(np.clip((v['hard'] + 1 - self.now) / 2, 0.1, 1))      # slowly while the gown presses: what still lies on a tool has time to slide off
                for s in SIDES:
                    p, R, a = way[s][k]
                    self.goal[s] = (p + shy[s], R, a)
                self.step()
                for s, f in self.pushed().items():
                    shy[s] = capped(0.99 * shy[s] + capped(2 * v['yield_'] * f, 0.02), 0.10)
                if max(self.behind(s) for s in SIDES) < 0.03:
                    break
        v['vmax'] = fast
        self.row.update(out_l=up_the_arm(self.env, 'left'), out_r=up_the_arm(self.env, 'right'))

    def relax(self):
        if self.v['mu']:                                     # only to find causes
            self.m.flex_friction[:, 0] = self.v['mu']
        if self.v['relax']:
            self.phase = 'relax'
            for s in SIDES:
                self.at[s] -= self.v['relax']
                self.goal[s] = self.goal_on_arm(s, self.at[s])[:3]
            for _ in range(10):
                self.step()

    def off_the_neck(self):
        """A clamp that is nearer to the neck than ``neck_room``, by what the robot knows: the hoop's end moves away (card #457)."""
        n, v, beside = self.neck_at()[:2], self.v, False
        for s in SIDES:
            p, u = self.g.clamp_line(s)
            away = p[:2] + float(np.clip((n - p[:2]) @ u[:2] / max(float(u[:2] @ u[:2]), 1e-9), 0, self.g.long)) * u[:2] - n
            low = self.neck_r + v['neck_room'] - norm(away)
            if low > 0:
                beside = True
                self.shy[s] = capped(self.shy[s] + capped(0.5 * low * np.append(unit(away), 0), 0.01), max(v['neck_push'], norm(self.shy[s])))
        return beside

    def over(self):
        """As card #425's: the tips go over the shoulders to one place behind the neck. Where the gown presses too hard they go back a little, so that the cloth can slide, and come again."""
        v, self.phase, self.touched = self.v, 'lock', False
        if v['fit']:                                         # the ribbons are drawn out as far as this person needs
            meet = self.neck_at() + [0, self.neck_r + v['back'], v['high']]
            on = lambda s: 2 * self.g.r * np.sin(v['lean']) * unit(self.arm(s).shoulder - self.arm(s).elbow)      # noqa: E731
            far = max(norm(meet - self.goal_on_arm(s, self.at[s])[0] - [0, 0, self.g.r] - on(s)) for s in SIDES)
            v['tab'] = float(np.clip(far - self.g.long + v['fit'], 0.12, v['slide']))
        first, off, begin = {s: self.tip(s) for s in SIDES}, {s: np.zeros(3) for s in SIDES}, self.t
        self.shy = {s: np.zeros(3) for s in SIDES}
        most = dict(self.at)
        share, slow, back, best, last = 0.0, 0, 0.0, 9.0, self.t
        while self.t < begin + 10 * v['tie'] and not self.caught:
            for s in SIDES:
                *self.goal[s], want = self.lock_goal(s, self.at[s] + v['push_on'] * share, share, first[s], off[s])
                if share >= 1:
                    off[s] = np.clip(0.98 * off[s] + 0.3 * np.clip(want - self.tip(s), -0.01, 0.01), -v['most_off'], v['most_off'])
                    if v['come']:                            # a robot cannot get everywhere: the place where the tips meet comes to where they can (card #457); not forwards, there is the neck
                        self.meet = capped(self.meet + v['come'] * np.clip(self.tip(s) - want, -0.03, 0.03) * [1, 0, 1], 0.06)
            self.step()
            if v['unhoop'] < 9 and (share >= v['unhoop'] or slow >= 5):
                v['unhoop'] = 99.0
                for s in SIDES:
                    self.g.open_rods(s, 1.0)
                while self.g.free_hoop('left') + self.g.free_hoop('right'):
                    self.step()
                for k in range(v['wind_in']):
                    for s in SIDES:
                        self.g.wind_in(s, k)
                    self.step()
                slow, last = 0, self.t
            if share >= v['unhook']:
                for s in SIDES:
                    k = [i for i in self.g.on_hook[s] if ' back ' in self.g.data['what'][i]]
                    self.d.eq_active[[self.g.hold[s][i] for i in k]] = 0
                    self.g.weigh(k)
                v['unhook'] = 99.0
            felt, touched = self.pushed(), False
            for s in SIDES:
                self.shy[s] = capped(0.995 * self.shy[s] + capped(v['yield_'] * felt[s], 0.01), 0.08)
                if v['shun'] and norm(felt[s]) > v['shun']:  # a clamp on neck or shoulder: the meeting place moves away from there too, and the tips go back
                    touched, self.meet = True, self.meet + capped(v['yield_'] * felt[s], 0.01)
            beside = v['neck_room'] and self.off_the_neck()
            pace, near = self.pace(), float(np.linalg.norm(self.tip('left') - self.tip('right')))
            pace = -1.0 if touched else min(pace, 0.3) if beside else pace
            self.backing = back > 0 or pace < 0
            if back > 0:                                     # going back
                share, back = max(0.0, share - v['vlock'] * 0.4), back - v['vlock'] * 0.4
                continue
            if max(self.behind(s) for s in SIDES) < v['lag'] or pace < 0:
                share = float(np.clip(share + v['vlock'] * 0.4 * pace, 0, 1))
            slow = slow + 1 if pace < 0.15 else 0
            self.following = share < 0.4
            if share > 0.5 and pace < 0.6 or share >= 1:     # a slide in the clamp pushes the ribbon's end on, so that the gown need not come as far
                v['tab'] = min(v['tab'] + 0.001, max(v['slide'], v['tab']))
            if slow >= 10:
                back, slow = v['loose'], 0
                if share < 0.4:                              # the sleeves still press, not the closing: both hoops go back a little more
                    for s in SIDES:
                        self.at[s] = max(self.at[s] - v['more_back'], most[s] - 0.06)
                    last = self.t
            if near < best - 0.002:
                best, last = near, self.t
            if self.t > last + 100:
                break
        self.row.update(lock_s=self.t / 10, lock_l=up_the_arm(self.env, 'left'), lock_r=up_the_arm(self.env, 'right'), corners=self.g.neck_gap())
        if self.caught:
            self.phase = 'tighten'
        if self.caught and v['haul']:
            tab, x, y, last, best, most_x, most_y = v['tab'], 0.0, 0.0, self.t, 0.0, 1.0, 1.0
            keep, v['stir_lock'] = (v['stir_lock'], v['soft'], v['hard']), v['haul_stir']
            v['soft'], v['hard'] = v['haul_hard'] - 2.0, v['haul_hard']
            while x < 1 and self.t < last + 10 * v['haul_s']:
                felt, pace = self.squeezed(), self.pace()
                for s in SIDES:
                    self.shy[s] = capped(0.995 * self.shy[s] + capped(v['yield_'] * felt[s], 0.01), 0.08)
                hard = max(norm(f) for f in felt.values()) > v['haul_feel']
                if v['neck_room']:                             # the clamps' ends had knocked against head and neck here: 7 of card #442's 30 misses (card #469)
                    self.off_the_neck()
                    if max(norm(f) for f in self.pushed().values()) > max(v['shun'], 0.5):
                        hard, x = True, max(0.0, x - 0.05)
                if hard:                                       # not as far again
                    most_x, most_y = max(0.0, x - 0.08), most_y if x > 0.08 else max(0.0, y - 0.08)
                y = min(most_y, y + 0.06)                      # its lower end swings away from the trunk first
                x = float(np.clip(x + 0.03 * pace * (y >= most_y), 0, most_x))
                if x >= most_x and most_x < 1 and not hard:
                    break
                best, last = (x, self.t) if x > best + 0.02 else (best, last)
                v['tab'], self.leaning = tab + x * min(0.0, v['haul'] - tab), y * v['haul_lean']
                for s in SIDES:
                    *self.goal[s], _ = self.lock_goal(s, self.at[s], share, first[s], off[s] + y * v['haul_off'] * np.array([UP[s], 1.0, 0.0]))
                self.step()
            v['stir_lock'], v['soft'], v['hard'] = keep
            self.row.update(hauled=x)
        for _ in range(30 if self.caught else 5):            # the tools hold the gown while the ribbons wind themselves in
            self.step()

    def all(self):
        self.dress()
        if min(self.row['held_l'], self.row['held_r']) < self.v['least']:
            raise Failed('sleeves not up')
        self.relax()
        self.over()
        self.leave()
        self.gone = True


class ThreeHands(Taking, Hands):
    WIDE, LIGHT = CUSHION, None                              # LIGHT: the class that takes and lifts the arm without a gown
    TITLE, MORE, INTEGRATOR = 'three ideal hands', tuple(RIGHT_ARM_JOINTS), mujoco.mjtIntegrator.mjINT_DISCRETE

    def __init__(self, who=None, watch=None, **way):
        if way.pop('card442', 0) or way.get('card405'):
            way = dict(CARD_442, **way)
        if way.pop('card405', 0):
            way = dict(CARD_405, **way)
        if way.pop('card469', 0):
            way = dict(CARD_469, **way)
        if way.pop('gentler', 0):
            way = dict({'g_' + k: v for k, v in GENTLER.items()}, **way)
        mine = {k: way.pop(k, v) for k, v in MINE.items()}
        slim.SPREAD, slim.TO = np.radians(mine['spread'] or 34.0), np.radians(mine['round_to'] or 40.0)
        slim.CUFF = mine['wrap']
        self.gownway = {k[2:]: way.pop(k) for k in list(way) if k.startswith('g_')}
        self.lies, self.carried = False, 0.0                 # the hand carries less than 60 % of what it carried when it began to lay the arm down
        self.worst, self.by_itself, self.fused, self.over, self.part = (0.0, '', ''), 0.0, False, 0.0, (0.0, '')
        self.higher, self.damped, self.first, self.thought = 0.0, False, (0, 0, 0), (0, 0, 0)
        self.mine, self.asked, self.ready, self.holds = mine, dict(way, **mine), False, False
        physics(mine['step'])
        super().__init__(who, watch, **dict(dict(wrong=0.02, **{k: mine[k] for k in ('straight', 'below', 'raise_to', 'long')}), **way))
        self.cloth = True

    def build(self):
        self.cloth = False                                   # card #369's own sleeve is not here
        super().build()

    def behind(self):
        return super().behind() + self.mine['further']       # the folds that the clamp carries reach a little before the hoop

    def fuse(self, yes):
        """The hand sits in the closed jaws as a ball in its socket, where it is now, instead of between bars that touch it; or not any more."""
        m, d = self.m, self.d
        q, a, b = m.equality('slim_fuse').id, self.cup_body, self.W
        if yes:
            x = d.geom_xpos[self.gh]
            m.eq_data[q, :6] = [*(d.xmat[a].reshape(3, 3).T @ (x - d.xpos[a])), *(d.xmat[b].reshape(3, 3).T @ (x - d.xpos[b]))]
        d.eq_active[q] = yes
        for g in np.flatnonzero(self.is_grip[:-1]):
            if m.geom(g).name != 'slim_cover':
                m.geom_contype[g] = CLOTH_CONTACT_BIT | LAP_BIT * int(self.mine['soft_open']) if yes else TOOL_BIT | CLOTH_CONTACT_BIT
            m.geom_priority[g], m.geom_solref[g] = 0 if yes else 2, [0.01, 1] if yes else [0.06, 1]      # where the forearm has turned into a bar meanwhile, it comes out gently
        self.damp_inside(yes)
        self.fused = bool(yes)
        self.jaws.rest = bool(yes and self.mine['careful'])

    def damp_inside(self, yes):
        """Long steps need the slim hand's damping inside the solver."""
        i = int(self.m.joint('slim').dofadr[0])
        self.m.dof_damping[i:i + 6] = [self.way['damp']] * 3 + [0.04 * self.way['twist']] * 3 if yes else 0.0
        self.damped = bool(yes)

    def wrench(self, goal, R):
        if not self.damped:
            return super().wrench(goal, R)
        w, x, X = self.way, self.slim_at()[0], self.tube_at()[1]
        fast = capped(goal - self.last, 0.5 * hands.STEP) / hands.STEP
        self.last, self.smooth = goal.copy(), self.smooth + 0.1 * (fast - self.smooth)
        f = w['spring'] * (goal - x) + w['damp'] * self.smooth
        if not self.fused:
            return capped(f, 25.0), capped(w['twist'] * hands.turn_between(X, R), w['wrist'])
        S, E, W, H = self.seen()
        u = (E - W) / norm(E - W)
        f = capped(f - max(0.0, float(f @ u) - w['push']) * u, w['strong'] * self.guess)
        self.feel(f)
        return f, capped(w['twist'] * hands.turn_between(X, R), w['wrist'])

    def pace_to(self, step):
        physics(step)
        self.m.opt.timestep = self.t.env.sim.timestep = step

    # ------------------------------------------------------------- the model
    def tools(self, spec):
        self.cup = slim.cup(float(spec.geom(PREFIX + 'left_hand').size[0]))
        self.add_slim(spec)
        spec.geom(PREFIX + 'cushion').conaffinity |= LAP_BIT
        if self.mine['cover']:
            r = self.cup + 2 * slim.BAR + 0.002
            spec.body('slim_cup').add_geom(name='slim_cover', type=mujoco.mjtGeom.mjGEOM_ELLIPSOID, size=[r, self.cup + slim.ROOT + 0.01, r], mass=0.0, contype=CLOTH_CONTACT_BIT, conaffinity=0, friction=[0.2, 0.005, 0.0001],
                                           rgba=[0.75, 0.85, 0.95, 0.5])
        q = spec.add_equality(name='slim_fuse', type=mujoco.mjtEq.mjEQ_CONNECT, objtype=mujoco.mjtObj.mjOBJ_BODY, name1='slim_cup', name2=PREFIX + 'left_hand')
        q.active, q.solref, q.solimp = False, [0.02, 1.0], [0.98, 0.99, 0.001, 0.5, 2]
        wide, front = size_for(float(spec.geom(PREFIX + 'left_upperarm').size[0]))
        w = self.gownway
        self.gown = EasyGown(w.get('wide') or wide, w.get('front') or front, w.get('cuff', 0.0), w.get('slit', 0.0), w.get('lining', GOWN['lining']), w.get('hook_low', GOWN['hook_low']), w.get('scoop', 0), w.get('hook_y', GOWN['hook_y']))
        self.gown.firm, self.gown.skin = w.get('firm', GOWN['firm']), SKINS[int(w.get('skin', GOWN['skin']))]
        self.add_carriers(spec)
        if self.mine['rim']:
            c = spec.geom(PREFIX + 'cushion')
            (a, t, b), x = c.size, np.array(c.pos)
            for k, (p, q) in enumerate((((-a, -b), (a, -b)), ((a, -b), (a, b)), ((a, b), (-a, b)), ((-a, b), (-a, -b)))):
                c.parent.add_geom(name=PREFIX + 'cushion_rim%d' % k, type=mujoco.mjtGeom.mjGEOM_CAPSULE, fromto=[*(x + [p[0], 0, p[1]]), *(x + [q[0], 0, q[1]])], size=[t, 0, 0], mass=0.0, contype=CLOTH_CONTACT_BIT, conaffinity=0, rgba=c.rgba)
        add_gown(spec, self.gown)
        self.good = good_arm(self.who['person'])
        hold_out(spec, self.good)

    def add_carriers(self, spec):
        self.gown.add_hands(spec)

    def bind_tools(self):
        m, d = self.m, self.d
        names = [m.geom(k).name for k in range(m.ngeom)]
        self.slim, self.cup_body, self.jaws = m.body(self.SLIM).id, m.body('slim_cup').id, slim.Jaws(m, self.cup)
        self.is_tool[:-1] = [n.startswith(('slim_', CottonGown.prefix)) and bool(m.geom_contype[k]) for k, n in enumerate(names)]
        self.is_grip[:-1] = [n.startswith('slim_') for n in names]
        self.rides = True
        self.guess_weight()
        self.high = 0.0
        for j, a in self.good.items():
            d.qpos[m.joint(PREFIX + j).qposadr[0]] = a
        still = Bare(self.who, cloth=False)
        still.settle()
        d.qpos[self.adr] = still.d.qpos[still.adr]
        mujoco.mj_forward(m, d)
        self.home = self.arm()[3]
        self.R, self.jaws.want, self.room = self.other_side()
        self.near = self.seen()[3] - 0.12 * ahead(self.R, self.jaws.want)
        self.at = self.near - self.mine['back'] * self.R[:, 1]
        self.last, self.smooth = self.at.copy(), np.zeros(3)
        self.bind_gown()

    def other_side(self, been=()):
        """From where the slim hand comes: (the turn of its tube, the bend of its wrist, the least room on the way), another way than those in ``been``."""
        return Room({**self.who, 'tube': self.way['tube'], 'long': self.way['long']}, cloth=False).best(self.d.qpos[self.adr], been)

    def make_tools(self):
        return Tools(self, **self.gownway)

    def bind_gown(self):
        self.gown.bind(self.world(self.m, self.d))
        if self.mine['quick']:
            self.m.opt.solver, self.m.opt.iterations = mujoco.mjtSolver.mjSOL_CG, 1000
        self.m.opt.tolerance = self.gownway.get('tol') or self.m.opt.tolerance
        self.holds_cloth = list(self.gown.hold['left'].values())
        if self.mine['late']:
            self.lifted_before()
        if not self.holds:
            self.start()
        self.cx, self.cR = self.beside(self.root(self.at, self.R, self.jaws.want), self.R) if not self.holds else self.riding()
        self.t = self.make_tools()
        self.t.hang(self.cx, self.cR)
        self.counts = Counts(self)

    def lifted_before(self):
        """The arm is taken and lifted in a simulation without the gown; this one goes on from there."""
        a = self.light = (self.LIGHT or Light)(self.who, self.watch and self.watch.light, **{**self.asked, **getattr(self, 'ways', {}), 'late': 0})
        a.run()
        self.why, self.ready, self.before = a.why, a.ready, a.worst[0]
        if not a.ready:
            if self.mine['careful']:                         # no stand is looked for then: card #442's rows said "no stand" for four people whose hand was not caught or whose arm was stuck
                raise NotLifted(a)
            return
        for j in range(a.m.njnt):
            i, n = self.m.joint(a.m.joint(j).name), {0: (7, 6), 1: (4, 3)}.get(int(a.m.jnt_type[j]), (1, 1))
            self.d.qpos[i.qposadr[0]:i.qposadr[0] + n[0]] = a.d.qpos[a.m.jnt_qposadr[j]:a.m.jnt_qposadr[j] + n[0]]
        for u in range(a.m.nu):
            self.d.ctrl[self.m.actuator(a.m.actuator(u).name).id] = a.d.ctrl[u]
        for k in ('want', 'bent', 'goal', 'closing', 'locked', 'felt', 'mark', 'hard'):
            setattr(self.jaws, k, getattr(a.jaws, k))
        self.jaws.bend(self.m, slim.LOCK)
        for k in ('at', 'R', 'holds', 'give', 'felt_pull', 'turned', 'level', 'still', 'toward', 'sag', 'low', 'gives', 'last', 'smooth', 'hold_force', 'takes', 'tries', 'first', 'thought', 'frees', 'planned'):
            if hasattr(a, k):
                setattr(self, k, getattr(a, k))
        self.peak, self.log, self.worst = a.peak, a.log, a.worst
        mujoco.mj_forward(self.m, self.d)

    @staticmethod
    def world(m, d):
        from types import SimpleNamespace
        return SimpleNamespace(model=m, data=d)

    # ------------------------------------------------------------- moving
    def beside(self, at, R):
        """The left hoop while the gown rides on the slim hand: its middle on the tube, behind the wrist joint."""
        F = frame_of('left', R[:, 1])
        return at - self.behind() * R[:, 1], F

    def put(self):
        if self.rides:
            self.t.goal['left'] = (self.cx, self.cR, -self.t.v['sideways'] * self.t.v['out_first'])
            if self.steps % 25 == 0:
                self.t.goal['right'] = self.t.wait_goal()

    def control(self):
        self.d.qfrc_applied[:] = 0
        super().control()
        if self.fused and self.mine['careful']:
            self.socket()
        if len(self.beside_arm):
            self.lay_aside()
        if not self.t.gone:
            self.t.move()

    def drag(self):
        return np.array([0, 0, max(self.gown.pull(s) for s in SIDES)])

    def lap(self):
        x = super().lap()
        edge = self.d.geom_xpos[self.m.geom(PREFIX + 'cushion').id][0] + self.wrong[0] + CUSHION
        x[0] = min(self.seen()[0][0] + 0.02, edge - 0.07)
        return x

    def think(self, goal, legs=(None,)):
        Hold.WIDE = CUSHION                                  # the simulation in which the ways are tried has the same cushion
        try:
            return super().think(goal, legs)
        finally:
            Hold.WIDE = limp.Scene.WIDE

    def lay_down(self):
        self.pace_to(self.mine['lay_step'])
        return super().lay_down()

    def leave(self):
        weak = OPEN_NM * (0.45 if self.mine['careful'] else 1.0)      # with 1 Nm a jaw that opens into the lap cushion pressed with 20 N (card #469)
        x, down = self.at.copy(), np.array([0, 0, 0.06])     # the hand goes on down, slowly, until the lap carries the arm: let go of any higher, the arm drops and jerks at the shoulder
        if not self.go('set down', 3.0, lambda u: x - u * down, until=lambda: self.felt_pull[2] < 1.0 or self.mine['soft_open'] and self.now['robot'] > 1.0):
            return False
        if self.fused:                                       # the jaws open round the hand, which then lies between them again
            if self.mine['careful']:
                self.m.actuator_forcerange[self.jaws.act] = [-weak, weak]
                self.jaws.bend(self.m, 0.5 * weak)
                self.gives = False                           # where it is now is right: it carries what it carries and no longer leads the arm
                self.at, self.give, self.low = self.slim_at()[0] + [0, 0, max(0.0, self.felt_pull[2]) / self.way['spring'] - self.sag], 0.0, 0.0
            self.jaws.closing = False
            if not self.go('open the jaws', 10.0, until=lambda: self.jaws.goal > self.jaws.wide - 0.01):
                return False
            self.pace_to(self.mine['step'])
            self.fuse(False)
        self.pace_to(self.mine['step'])
        if self.mine['soft_open']:
            self.m.actuator_forcerange[self.jaws.act] = [-weak, weak]
            self.jaws.bend(self.m, weak)
        return super().leave()

    def go(self, name, seconds, slim=None, clamp=None, until=None):
        """As card #369's, but an open hand that presses goes up a little."""
        if name in LETS_GO and self.mine['soft_open']:       # and so does the hand that has let go, or is opening: up to 10 cm, and it does not come down again (card #442: 27 and 844 N on the cushion)
            x0, asked, self.higher = self.at.copy(), slim, 0.0

            def slim(u):
                x, R = asked(u) if asked else (x0, self.R)
                self.higher = min(0.10, self.higher + (0.10 * hands.STEP if self.now['robot'] > 1 else 0.0))
                return x + [0, 0, self.higher], R
        elif name in ('come', 'take the hand') and slim is not None and self.mine['careful']:
            slim = self.careful_go(name, slim)
        elif name in ('come', 'take the hand') and slim is not None:      # where the open hand itself presses, on the lap cushion or the armrest, it goes up a little
            asked = slim

            def slim(u):
                x, *R = asked(u)
                self.higher = float(np.clip(self.higher + (0.05 if self.now['robot'] > 2 else -0.005) * hands.STEP, 0, 0.03))
                return (x + [0, 0, self.higher], *R)
        return super().go(name, seconds, slim, clamp, until)

    def with_arm(self, x0, R0):
        return self.cx, self.cR

    def up(self, k=4):
        return up_the_arm(self.t.env, 'left')

    def read(self):
        out, s = super().read(), self.gown.strap_on_neck()
        out['cloth'] += s
        out['all'] += s
        self.t.magnets()
        self.t.shorten()
        counts = out['all']
        if self.stage == 'lay the arm down' and not self.lies:
            self.carried = max(self.carried, float(self.felt_pull[2]))
            self.lies = self.felt_pull[2] < 0.6 * self.carried
        if self.stage in ALONE or self.lies:                 # the limp arm comes to rest on the lap, as before the dressing, now with the gown under it: its own weight is shown apart
            self.by_itself = max(self.by_itself, counts)
            counts = out['robot'] + max(0.0, -float(self.felt_pull[2]))          # what a robot itself presses with counts to the end, and so does a hand that pushes the arm down
        if counts > 10:                                      # how long the mark is passed, and what one part of the body feels then
            self.over += hands.STEP
            k, f = self.hardest_part()
            if f > self.part[0]:
                self.part = f, k
        if counts > self.worst[0]:
            self.worst = counts, self.stage, self.presses() if counts > 8 else ''
        self.counts.step(counts, self.stage in ALONE or self.lies)
        return out

    def hardest_part(self):
        """The part of the body that cloth and tools press most now, and with how much in all (N); the neck ribbon's pull is not in it."""
        m, d, f, parts = self.m, self.d, np.zeros(6), {}
        for i in range(d.ncon):
            c = d.contact[i]
            g = [int(k) for k in c.geom if k >= 0]
            mine = [k for k in g if self.is_person[k]]
            if len(mine) != 1 or c.efc_address < 0 or any(self.is_grip[k] for k in g) or any(m.geom(k).name.endswith('_flesh') for k in g):
                continue
            mujoco.mj_contactForce(m, d, i, f)
            k = m.geom(mine[0]).name.split('/')[-1]
            parts[k] = parts.get(k, 0.0) + float(np.linalg.norm(f[:3]))
        k = max(parts, key=parts.get, default='')
        return k, parts.get(k, 0.0)

    def presses(self):
        """What presses the person hardest now."""
        m, d, f, best = self.m, self.d, np.zeros(6), (0.0, '')
        for i in range(d.ncon):
            c = d.contact[i]
            g = [int(k) for k in c.geom if k >= 0]
            mine = [k for k in g if self.is_person[k]]
            if not mine or len(mine) == len(g) == 2 or any(m.geom(k).name.endswith('_flesh') for k in g) or any(self.is_grip[k] for k in g) and self.is_hand[mine[0]]:
                continue
            mujoco.mj_contactForce(m, d, i, f)
            n = float(np.linalg.norm(f[:3]))
            if n > best[0]:
                other = [k for k in g if k not in mine]
                best = n, '%s on %s' % (m.geom(other[0]).name.split('/')[-1] if other else 'cloth', m.geom(mine[0]).name.split('/')[-1])
        return best[1]

    # ------------------------------------------------------------- the script
    def grasp(self):
        if self.mine['careful']:
            return self.grasp_carefully()
        slim.SQUEEZE = (slim.SQUEEZE[0], self.mine['squeeze'])
        if self.at is not None and self.rides and self.takes == 1:
            x0 = self.at.copy()
            if not self.go('come', max(1.5, self.mine['back'] / 0.15), lambda u: (x0 + u * (self.near - x0), self.R), self.riding):
                return False
        w, side = self.way, lambda a: 0.01 * (a[0] * self.R[:, 0] + a[1] * hands.cross(self.R[:, 0], ahead(self.R, self.jaws.want)))
        self.jaws.bend(self.m, w['weak'])                    # as card #369's from here on, but the jaws are open again before the next try, and the hand is looked for below its place too, before the corners
        for self.tries, a in enumerate(((0, 0), (0, -2), (2, 0), (-2, 0), (0, 2), (0, -3.5), (2.5, -2.5), (-2.5, -2.5), (2.5, 2.5), (-2.5, 2.5)), 1):
            aside = side(a)
            self.planned = self.jaws.want if self.tries == 1 else self.planned
            if not self.go('take the hand', 1.2, lambda u: (self.seen()[3] + aside + [0, 0, w['rise']] - 0.12 * (1 - u) * ahead(self.R, self.jaws.want), self.R), self.riding):      # noqa: B023
                return False
            self.jaws.closing, self.jaws.hard = True, w['first']
            if not self.go('take the hand', 2.0, lambda u: (self.seen()[3] + aside + [0, 0, w['rise']], self.R), self.riding, until=lambda: self.aim() or self.jaws.locked):      # noqa: B023
                return False
            if self.jaws.on_hand(self.d) and norm(self.arm()[3] - self.slim_at()[0]) < 0.02:
                self.jaws.bend(self.m, slim.LOCK)
                return True
            self.jaws.closing, x = False, self.at.copy()
            if not self.go('take the hand', 1.0, lambda u: (x - 0.12 * u * ahead(self.R, self.jaws.want), self.R), self.riding):      # noqa: B023
                return False
            if not self.go('take the hand', 3.0, lambda u: (x - 0.12 * ahead(self.R, self.jaws.want), self.R), self.riding, until=lambda: self.jaws.goal > self.jaws.wide - 0.02):      # noqa: B023
                return False
        self.why = 'hand not caught'
        return False

    beside_arm = ()

    def lay_aside(self):
        """Part of making the start, as threading the sleeve on the tube is: where the gown's back crosses the way of the limp arm it is led outwards, to the side on which the clamp holds it."""
        d, k = self.d, self.beside_arm
        S, E, W, H = self.arm()
        x, line = d.xpos[self.gown.vbody[k]], [self.cx, H + 0.02 * unit(H - W), W, E]
        off = np.full(len(k), 9.0)
        for a, b in zip(line, line[1:]):
            t = np.clip((x - a) @ (b - a) / max(float((b - a) @ (b - a)), 1e-9), 0, 1)
            off = np.minimum(off, np.linalg.norm(x - a - t[:, None] * (b - a), axis=1))
        out = unit(self.cR[:, 0] * [1, 1, 0])
        v = np.array([d.cvel[b, 3:] for b in self.gown.vbody[k]])
        near = off < 0.12
        d.xfrc_applied[self.gown.vbody[k], :3] = self.gown.mass[k][:, None] * near[:, None] * (30.0 * np.clip((0.12 - off) / 0.06, 0, 1)[:, None] * out - 8.0 * v)

    def hang_up(self):
        """The gown comes into the simulation when the arm is up already, and its stored shape knows no arm: its back lay up to 5 cm deep in the forearm (card #469: 22 to 49 N as it came out, and
        the back then lay across the arm). So nothing of the person and the slim hand touches the cloth until the clamps have swung the back aside, as they would be while the arm is lifted."""
        m, d = self.m, self.d
        off = np.flatnonzero((self.is_person | self.is_grip | self.is_tool)[:-1] & (m.geom_contype & CLOTH_CONTACT_BIT > 0))
        off = np.array([g for g in off if m.geom(g).name != 'slim_tube' and not m.geom(g).name.endswith(('thigh', 'cushion', 'seat'))])
        had, ok = m.geom_contype[off].copy(), True
        steel = np.array(sorted(self.t.mine['left'] | self.t.mine['right']))      # the good side's tool goes to where it waits, and swings its clamp out there: before, beside the good hand (3,755 N once)
        bits = m.geom_contype[steel].copy(), m.geom_conaffinity[steel].copy()
        for k in range(5):
            m.geom_contype[off] = had & ~CLOTH_CONTACT_BIT
            m.geom_contype[steel], m.geom_conaffinity[steel] = bits[0] & CLOTH_CONTACT_BIT, 0
            self.beside_arm = np.array([k for k, w in enumerate(self.gown.data['what']) if w.startswith('left back') and k not in self.gown.hold['left']])
            ok = self.go('hang up', 1.0, clamp=self.riding)
            self.beside_arm = ()
            m.geom_contype[steel], m.geom_conaffinity[steel] = bits
            m.geom_contype[off] = had
            d.xfrc_applied[self.gown.vbody] = 0
            mujoco.mj_forward(m, d)
            c = d.contact
            cloth, who = (c.flex[:d.ncon] >= 0).any(axis=1), c.geom[:d.ncon].max(axis=1)
            self.inside = -float(min([0.0, *c.dist[:d.ncon][cloth & (self.is_person[who] | self.is_grip[who])]]))
            hit = np.isin(c.geom[:d.ncon], steel).any(axis=1) & (self.is_person[c.geom[:d.ncon]].any(axis=1))
            if not ok or k and self.inside < 0.008 and self.t.behind('right') < 0.03 and not hit.any():
                break
            self.mine['further'] += 0.04 * (self.inside >= 0.008)                     # and further back on the slim hand's tube
        keep = m.flex_solimp.copy()
        m.flex_solimp[:, :2] = [0.9, 0.95]                   # what still lies in the hand comes out slowly
        ok = ok and self.go('hang up', 0.5, clamp=self.riding)
        m.flex_solimp[:] = keep
        return ok

    def draw(self):
        self.rides = False
        if self.mine['fuse'] and not self.fused:
            self.fuse(True)
        self.pace_to(self.mine['dress_step'])
        try:
            self.t.all()
        except Failed as e:
            self.why = str(e)
            return False
        return True

    def run(self):
        if not self.mine['late']:
            super().run()
        elif self.ready:
            self.held = self.end = self.loose = -2.0
            self.steps, self.hardest, self.d.time = 0, 0.0, self.light.d.time
            if self.mine['fuse']:
                self.fuse(True)
                self.pace_to(self.mine['dress_step'])
            ok = (not self.t.v['out_first'] or self.hang_up()) and self.go('wait', 1.0, clamp=self.riding) and self.draw()
            ok = ok and self.lay_down() and self.leave()
            self.end = self.loose = self.up() if ok else -2.0
        else:
            self.held, self.end, self.loose, self.steps, self.hardest = -2.0, -2.0, -2.0, 0, 0.0
            self.why = 'the arm did not come up: ' + (self.light.why or 'no way')
        t, self.low, self.hole = self.t, dict.fromkeys(SIDES, 9.0), dict.fromkeys(SIDES, 9.0)
        if t.gone and not self.why:
            self.damp_inside(True)
            self.pace_to(self.mine['dress_step'])
            for _ in range(20):
                if not self.go('alone', 0.5):
                    break
                self.low = {s: min(self.low[s], up_the_arm(t.env, s)) for s in SIDES}
                self.hole = {s: min(self.hole[s], up_the_arm(t.env, s, 'armhole')) for s in SIDES}
        self.after = {s: up_the_arm(t.env, s) for s in SIDES}
        return self

    def row(self):
        r, t = super().row(), self.t
        r.update({k: round(float(v), 3) for k, v in t.row.items()}, locked=int(t.caught and not t.gave), tips_mm=round(1000 * t.tips_apart, 1), low_l=round(self.low['left'], 3), low_r=round(self.low['right'], 3), hole_l=round(self.hole['left'], 3), hole_r=round(self.hole['right'], 3),
                 after_l=round(self.after['left'], 3), after_r=round(self.after['right'], 3), magnet=round(t.magnet_n, 2), wide=t.wide, round_cm=round(200 * np.pi * t.arm_r, 1),
                 peak=self.worst[0], when=self.worst[1], what=self.worst[2], alone=self.by_itself, over10=round(self.over, 3), part=round(self.part[0], 1), part_of=self.part[1], tries=getattr(self, 'tries', 0), takes=getattr(self, 'takes', 0))
        s = {}
        for (k, what), v in self.log.items():
            if what == 'all':
                s[k] = round(v, 1)
        if hasattr(self, 'counts'):
            r.update(self.counts.row(getattr(self, 'before', 0.0)))
        r['stages'] = ' '.join('%s:%s' % (k.replace(' ', '_'), v) for k, v in s.items())
        return r


class Light(ThreeHands):
    """The same person and the same slim hand without a gown, up to the lifted arm."""

    def add_carriers(self, spec):
        pass

    def tools(self, spec):
        self.cup = slim.cup(float(spec.geom(PREFIX + 'left_hand').size[0]))
        self.add_slim(spec)
        self.good = good_arm(self.who['person'])
        hold_out(spec, self.good)

    def bind_gown(self):
        self.holds_cloth, self.cx, self.cR = [0], *self.beside(self.root(self.at, self.R, self.jaws.want), self.R)
        self.start()

    def put(self):
        pass

    def control(self):
        self.d.qfrc_applied[:] = 0
        super(ThreeHands, self).control()
        if self.fused and self.mine['careful']:
            self.socket()

    def drag(self):
        return np.zeros(3)

    def read(self):
        out = Hands.read(self)
        if out['all'] > self.worst[0]:
            self.worst = out['all'], self.stage, self.presses() if out['all'] > 8 else ''
        return out

    def draw(self):
        self.ready = True
        return False

    def up(self, k=4):
        return -2.0

    def run(self):
        return Hands.run(self)
