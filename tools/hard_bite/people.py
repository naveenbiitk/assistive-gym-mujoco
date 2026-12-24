"""People who bite on the spoon, and people who close the mouth as soon as they feel it (card 399).

They have card 374's faces, mouths and ways to open the mouth. New is how they close it. ``REFERENCES.md`` says which
numbers are measured and which are assumed.
"""
import numpy as np

from tools.feed_faces.mouth import JAW_KP, Eater, eater

GROUPS = ('usual', 'firm', 'clamp', 'early')


def biter(seed, group):
    """How this person eats: card 374's draw for this seed, with the bite of ``group``."""
    p, rng = eater(seed), np.random.default_rng([399, seed])
    if p['kind'] == 'closes early':                          # those are a group of their own here
        p.update(kind='usual', feels=float(rng.uniform(0.2, 0.6)))
    p['bite'] = float(np.exp(rng.normal(np.log(0.8), 0.5)))  # N: as people hold food between the front teeth
    firm, clamp, lasts, reacts = rng.uniform(2, 4), np.exp(rng.uniform(np.log(8), np.log(30))), rng.uniform(2, 8), rng.uniform(0.03, 0.2)
    p.update(group=group, clamp=0.0, lasts=0.0, reacts=0.0)
    if group == 'firm':                                      # bites and does not let go while something is between the teeth
        p['bite'] = float(firm)
    elif group == 'clamp':                                   # the bite reflex: clamps when the teeth feel the spoon, lets go after a while
        p.update(clamp=float(clamp), lasts=float(lasts))
    elif group == 'early':                                   # closes as soon as anything touches lips, teeth or tongue
        p.update(kind='closes early', feels=0.0, reacts=float(reacts))
    return p


class Biter(Eater):
    """Closes the mouth on the first touch if this person does so, and clamps the teeth on the spoon for a while if this person does that.

    The person moves 50 times a second and the muscle's force changes in every physics step, whoever holds the spoon: ``beat`` is
    called by ``measure.Push``. The gym's own call (10 times a second with a robot) does nothing."""
    RISES = 300.0                                            # N/s: how fast a bite gets stronger (measured peak when food is bitten through) and weaker
    EVERY = 0.02                                             # s

    def __init__(self, *a, **k):
        self.now_bites = None
        super().__init__(*a, **k)
        self.touched = self.teeth = self.bites_on = self.let_go = False
        self.clamped_at, self.first_touch, self.last_step = None, None, -1.0
        self.now_bites = self.wants = self.way['bite']

    def step(self, tip, dt):
        """The gym's call; see ``beat``."""

    def beat(self, tip, touched, teeth):
        now, w, d = self.sim.data.time, self.way, self.sim.data
        self.touched, self.teeth = touched, teeth
        if touched and self.first_touch is None and self.state == 'open':
            self.first_touch = now
        if now - self.last_step >= self.EVERY - 1e-6:
            self.last_step = now
            self.think(tip, now)
        change = self.RISES * self.sim.timestep
        self.now_bites += float(np.clip(self.wants - self.now_bites, -change, change))
        self.sim.model.actuator_forcerange[self.jaw_a, 0] = -self.now_bites * self.mouth.reach
        if self.bites_on:                                    # the servo aims behind the teeth, so that the jaw really presses with that force
            d.ctrl[self.jaw_a] = d.qpos[self.jaw_q] - 1.2 * self.now_bites * self.mouth.reach / JAW_KP

    def think(self, tip, now):
        w = self.way
        super().step(tip, self.EVERY)
        if w['group'] == 'early' and self.state == 'open' and self.first_touch is not None and now - self.first_touch >= w['reacts']:
            self.state, self.since = 'closed', now
            self.log.append((round(now, 2), 'closed'))
        if w['clamp'] and self.clamped_at is None and self.teeth and self.state in ('open', 'closed') and self.deep > 0.005:
            self.clamped_at, self.state, self.since = now, 'closed', now
            self.log.append((round(now, 2), 'clamps'))
        clamping = self.clamped_at is not None and now - self.clamped_at < w['lasts']
        if self.clamped_at is not None and not clamping and not self.let_go:
            self.let_go = True
            self.log.append((round(now, 2), 'lets go'))
        self.wants = w['clamp'] if clamping else w['bite']
        fades = self.let_go and self.now_bites > w['bite'] + 0.1
        self.bites_on = self.state == 'closed' and (clamping or fades or w['group'] == 'firm' and (self.bites_on or self.teeth))
