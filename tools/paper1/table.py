"""The first paper's one setup, as numbers, with the four experiments of the wiki page Paper-1-Next-Experiments (locked 31 December 2026). The setup is that of Paper-1-Locked-Plan, sections 2 and 4, unchanged; the final test's own
table stands in commit c6e5a36d.

This is the only place where a value of the paper stands. ``run.py`` builds the whole environment from it, ``check.py`` reads the compiled model back against it.
When a repair of card 531 is merged: change its value here and take its name out of ``WAITS``.
"""
PLAN = 'Paper-1-Next-Experiments, 31 December 2026'
MUJOCO = '4.2.0'
LIMITS = (10.0, 15.0)                                                     # N, every run is scored at both
CONTROL = 0.1                                                             # s, between two orders of a controller
WRONG, SEES = 0.02, 0.01                                                  # m: the body's place, the edge of a bed cloth
BLOCKS = {'rehearsal': (446000, 446029), 'final': (876000, 876299)}       # the planned people
USED = ((446030, 446129), (604000, 604059), (611000, 611059), (612000, 612059))      # for checks only
CHECK_MOST = 40                                                           # people a part in a check: the plan's section 6 asks for 40
LOCKED = ((500000, 500299), (620000, 620299), (876000, 876299))            # every scene refuses them too: assistive_mujoco/closed.py
RINGS = 9                                                                 # of the sleeve, as they are counted
DEADLINE = 300                                                            # steps of the removal (0.1 s each), N2: what a run had reached by then is written down, and it goes on (beside.py)
MASK, FORCE_AT = '@no force', 62                                          # N3: behind a policy's name, and where in what it reads the cloth's force on the person stands
GO_AHEAD = '~/research/data/paper1-next/go-ahead-limit.json'                   # not the file of commit f3530c6c (go-ahead.json): its programs read theirs again for every run. Written by go_ahead.py from Codex's own answer and Naveen's own words; run.allowed() reads it
EVIDENCE = {'rehearsal': ('Clearance',), 'final': ('Clearance', 'Rehearsal', 'Checks', 'Frozen')}      # what Codex has read for each stage; its approval names the SHA-256 of each file (go_ahead.py)
SENTENCES = {'rehearsal': 'All checks of the next experiments passed. Approved for the 30-person rehearsal.', 'final': 'All checks of the next experiments passed. Approved for the final runs.'}      # what Codex has to write, as a line of its own

# ---- Decided by Naveen, 28 December 2026: yes to all four. The runner's check demands each of them.
HEALTHY = True                                                            # 1. only people without an impairment in every sleeve task: sleeve on, both bodies, and sleeve off on the usual body (on real sizes it was so before)
IDEAL_HAND = True                                                         # 2. an ideal hand puts the sleeve on before sleeve off, for every method (tools/sleeve_off/room.py: Dresser); the robot itself pressed up to 59 N
RING_OVER_THE_SHOULDER = True                                             # 3. in the dressed start a ring on the upper arm's round end over the shoulder joint counts as on. Only there: the rings left at the end of a run are counted as before
CONTROLLER = 'card 458'                                                   # 4. the simple controller on real sizes, both sleeves, with the numbers of the rows that the plan quotes ('card 433': the numbers in tools/real_sizes/numbers.py)
# ----

# Every switch that the code reads. None: not set at all. What stands in the shell never counts.
COMMON = {
    'ASSISTIVE_FRICTION': 'true', 'ASSISTIVE_CLOTH_SKIN': 'arm, shared', 'ASSISTIVE_WRIST': 'measured',
    'ASSISTIVE_CLOTH_CONTACT': None, 'ASSISTIVE_BED': None, 'ASSISTIVE_AIR': None, 'ASSISTIVE_HANG': None, 'ASSISTIVE_CHAIR': None, 'ASSISTIVE_STAND': None, 'ASSISTIVE_ARMPIT': None, 'ASSISTIVE_PARTS': None,
    'ASSISTIVE_MORE': '', 'ASSISTIVE_WRONG': '', 'ASSISTIVE_ARM': '', 'ASSISTIVE_GIVES': '', 'ASSISTIVE_PLACE': None, 'ASSISTIVE_UNTIL': None,
    'ASSISTIVE_STOP': None,                                               # whole runs, decided on 28 December
    'ASSISTIVE_RINGS': None,
    'ASSISTIVE_RL_SLOW': None, 'ASSISTIVE_RL_GENTLE': None, 'ASSISTIVE_RL_TASK': None, 'ASSISTIVE_RL_BEFORE': None,      # only read while a network is taught
    'FRICTION': None, 'STRETCH': None, 'STEP': None, 'TASK': None, 'WORKERS': None, 'WAIT': None, 'IN_BED': None, 'AS_IT_IS': None,
}
BODIES = {
    'usual': {'ASSISTIVE_SIZES': 'usual', 'ASSISTIVE_CHEST': 'trunk'},
    'real': {'ASSISTIVE_SIZES': 'real', 'ASSISTIVE_BODY': 'real', 'ASSISTIVE_CHEST': 'measured'},
}
_SLEEVE = {'ASSISTIVE_BODY': 'tubes', 'ASSISTIVE_CLOTH_MESH': '2', 'ASSISTIVE_STEP': '0.00125', 'ASSISTIVE_ROOM': 'arm,sleeve', 'ASSISTIVE_SCENE': ''}      # no 'start' in ROOM: that is the retry with 30 N, which the plan forbids
_BROAD = {'ASSISTIVE_BODY': 'real', 'ASSISTIVE_CLOTH_MESH': None, 'ASSISTIVE_ROOM': None, 'ASSISTIVE_SCENE': 'final', 'ASSISTIVE_START': '', 'ASSISTIVE_GRIP': None, 'ASSISTIVE_GRAB': None}
SWITCHES = {
    'sleeve on': dict(_SLEEVE, ASSISTIVE_GRIP='bar', ASSISTIVE_GRAB=None, ASSISTIVE_START=''),
    'sleeve off': dict(_SLEEVE, ASSISTIVE_GRIP=None, ASSISTIVE_GRAB='bar', ASSISTIVE_START=''),
    'bib': dict(_BROAD, ASSISTIVE_STEP='0.0025'), 'blanket': dict(_BROAD, ASSISTIVE_STEP='0.005'), 'towel': dict(_BROAD, ASSISTIVE_STEP='0.005'),
}
ONLY = {('sleeve off', 'real'): {'ASSISTIVE_START': 'way'}}               # who puts the sleeve on: with the usual body the old start (final_plan.json)

SOLVER = dict(cone=1, impratio=100.0, solver=2, iterations=100, ls_iterations=50, tolerance=1e-8, ls_tolerance=0.01, integrator=3, noslip_iterations=0, jacobian=2, disableflags=0, enableflags=0)      # cone 1: elliptic; the plan names these two, the others are what the code had on 28 December
CONTACT = dict(inside=1000 / 0.3e-3, edge=100 / 6e-3)                     # Pa per m of depth, and N per m of edge and m of depth: 1 kPa at 0.3 mm, 100 N per m at 6 mm
_SHEET = dict(attachments=2, hold=dict(solref=0.02, solimp=(0.9, 0.95), width=0.001))

# points and triangles: of the compiled cloth. density: kg per m2 of its free part. thick: half the thickness for contacts, m. stretch: how the threads give (time constant, damping, impedance; the sleeve's is that of the
# original, 0.98 to 0.99, on a grid twice as fine). bending: springs, N per m, N s per m. The plan names the fabrics; these last four are what they were on 28 December.
_WOVEN = dict(damping=0.02, stretch=(0.02, 1.0, 0.9, 0.95), bending=(0, 0.0, 0.0))
CLOTH = {
    'sleeve on': dict(name='cloth/sleeve', step=0.00125, friction=0.39, response=0.005, density=0.16 / 1.099, points=408, triangles=768, size=(0.22, 0.11, 0.075), thick=0.005, damping=0.0, stretch=(0.02, 1.0, 0.995, 0.9975), bending=(192, 0.5, 0.004)),
    'bib': dict(name='cloth/bib', step=0.0025, friction=0.45, response=0.025, density=0.42, points=178, triangles=296, size=(0.60, 0.65), thick=0.004, **_WOVEN),
    'blanket': dict(name='blanket/sheet', step=0.005, friction=0.45, response=0.025, density=0.32, points=14 * 19, triangles=2 * 13 * 18, size=(1.3, 1.8), thick=0.008, **_WOVEN),
    'towel': dict(name='blanket/sheet', step=0.005, friction=0.45, response=0.025, density=0.45, points={'chest': 13 * 8, 'middle': 13 * 10, 'lower legs': 13 * 8}, triangles={'chest': 2 * 12 * 7, 'middle': 2 * 12 * 9, 'lower legs': 2 * 12 * 7}, size={'chest': (1.2, 0.7), 'middle': (1.2, 0.9), 'lower legs': (1.2, 0.7)}, thick=0.008, **_WOVEN),
}
CLOTH['sleeve off'] = CLOTH['sleeve on']
MATTRESS = 1.0
ROOM = dict(chair=0.030, trunk=0.015)                                       # m, at the start of both sleeves: who has less is left out for every method
WIDTHS = (1.0, 1.15, 1.3, 1.45)                                             # of the sleeve, times the usual
WRIST = {'male': 0.1759, 'female': 0.1548}                                # m round, times the hand's scale
# The hand's hold. The sleeve's was made on mesh 1: three points of 5 g side by side, or one point as between two finger tips. The finer mesh has the points between them too: five together, or one. However many there are,
# together the same weight (1 %) and the same force with the hand 1 mm away (10 %), and each as strong as the next (10 %). The force is measured on mesh 1 with the same contact, width of the sleeve and place of the hold
# (tools/skin_contact/hold.py; ~/research/data/card531/r2-start/grip/widths.csv): N of three points, one has a third of it.
HOLD = {'top': {1.0: 2.76308, 1.15: 3.17747, 1.3: 3.59184, 1.45: 3.7129}, 'cuff': {1.0: 1.88392, 1.15: 2.16646, 1.3: 2.44898, 1.45: 2.73149}}
POINTS = {3: 5, 1: 1}                                                     # of mesh 1: of the finer mesh
GRIP = {
    'sleeve on': dict(mass=0.005), 'sleeve off': dict(mass=0.005),        # each time the hand takes the sleeve
    'bib': dict(attachments=8, hold=dict(solref=0.015, solimp=(0.9, 0.95), width=0.001)), 'blanket': _SHEET, 'towel': _SHEET,
}
# What each method of sleeve off can take, as it is frozen: at which end how many points (of mesh 1), and how far the robot's hand may be from the middle one when it closes (m). The hand's own rules, read from the code:
#   S  "ours|...|grips=0.05": first the shoulder end with 3 points, then the cuff with 3, or 1 when it has seen the wrist or the elbow tremble. Its fingers are 7 cm below and 4 cm beside the hand (at the shoulder end 7 cm
#      below); they close on what is within 5 cm of that place. Real sizes: before the cuff also the cuff's side, 3 points, 7 cm beside the hand.
#   C  the cuff, always 3 points, the same place between the fingers, within 5 cm. It never takes one point, also not of a trembling arm.
#   P  either end, always 3 points, whatever is nearest to the hand itself, within 8.5 cm.
#   B, D  either end, 3 points or 1 (the network says so), within 5 cm of a place that the network chooses anew every 0.1 s, up to 10 cm from the hand along each of the three axes.
# S and C at the cuff: the 4 cm lie along the forearm, the 7 cm straight down (S: or square to the forearm). Straight down is square to a level forearm only; the more it rises, the more the two add up, and with the 5 cm of the fingers
# that is 0.16 m at most. S at the shoulder end (``far_top``) takes it from straight above: 0.07 + 0.05. Commit f3530c6c had the right angle here for every grip (0.131 m): on 1 January 2027 a share of its final runs stopped at a grip of S that was right, 0.1377 m from the hand.
REACH = {'S': dict(top=(3,), cuff=(3, 1), far=0.07 + 0.04 + 0.05, far_top=0.07 + 0.05), 'C': dict(top=(), cuff=(3,), far=0.07 + 0.04 + 0.05), 'P': dict(top=(3,), cuff=(3,), far=0.085),
         'B': dict(top=(3, 1), cuff=(3, 1), far=0.1 * 3 ** 0.5 + 0.05), 'D': dict(top=(3, 1), cuff=(3, 1), far=0.1 * 3 ** 0.5 + 0.05)}
REACH.update(M=REACH['P'], Y=REACH['C'])                                  # the same networks without the force; the yielding controller goes to the edge and closes its hand with the simple controller's own code
# The commit that the final runs began with, and the SHA-256 of its table.py. Of all values only how far S, C and Y may be was another one there: 0.131 m for every grip. At the cuff a row that passed there
# passes here; for S at the shoulder end that was too much, so analysis.reach looks at those grips once more. Which of its rows count: run.versions, and person by person join.allotted.
BEGUN = ('f3530c6cac32733ef5e7892bf0416b38045d31f1', '593f9d17c93684e88cf05db9a80e0ba3da76c6389ccd9e643f9762c3c7fc643f')
SCORE = {'sleeve on': dict(up=0.60), 'sleeve off': dict(rings_left=0, on_at_start=0.40), 'bib': dict(covered=0.90), 'blanket': dict(covered=0.90), 'towel': dict(covered=0.90)}

# Values whose repair is not merged yet: a check run reports them and goes on, a rehearsal and the final test do not start.
WAITS = {}
# Questions that only Naveen can answer. A rehearsal and the final test do not start while one stands here. The four of 28 December are answered: see the top of this file.
OPEN = ()

_P = 'tools/compare/policies/'


def _three(kind, name, after='|slow=0.03'):
    return tuple('%s=%s%s%d.npz%s' % (kind, _P, name, k, after) for k in range(3))


# The controller that gives way, as card 463 left it (searched on the usual body, moist and dry skin; no numbers of its own for US sizes). check.py reads its numbers back from the code: speed m/s, heights m, N per m, s, N, slow-down rule m, steps.
YIELDS = 'gives way, both skins|slow=0.03'
YIELDING = dict(cuff=1.0, speed=0.018, over=0.138, high=0.56, stiff=60.0, slow=0.104, dead=1.04, damper=0.03, steps=700.0)

# S script, C simple controller (bib), P PPO, M the same PPO networks with 0 where they read the cloth's force, Y the controller that gives way
_OFF = {'usual': _three('rl', 'sleeve_off_ppo'), 'real': _three('rl', 'sleeve_off_repaired_body_ppo')}
METHODS = {
    ('bib', 'usual'): dict(S=('script, repaired',), C=('follows',)), ('bib', 'real'): dict(S=('script, repaired',), C=('follows',)),
    ('sleeve off', 'usual'): dict(S=('script|slow=0.03',), P=_OFF['usual'], M=tuple(m + MASK for m in _OFF['usual']), Y=(YIELDS,)),
    ('sleeve off', 'real'): dict(S=('script, thick bodies|slow=0.03|ends=(4.0,0.5,1)|soft=10',), P=_OFF['real'], M=tuple(m + MASK for m in _OFF['real']), Y=(YIELDS,)),
}
# The four questions, fixed on 31 December: (name, part, this, against this, scored at). 'good_30': after 300 steps; 'good': at each method's own end. All four are judged together, at 10 N.
QUESTIONS = (
    ('N1', 'bib, real', 'C', 'S', 'good'),
    ('N2', 'sleeve off, usual', 'P', 'S', 'good_30'),
    ('N3', 'sleeve off, usual', 'P', 'M', 'good'),
    ('N4', 'sleeve off, usual', 'S', 'Y', 'good'),
)
CREDIBLE = 20                                                             # %, N4: below this at 10 N the controller that gives way is called a weak comparison, whatever comes out
# SHA-256 of every network, as in the final test.
FILES = {
    'tools/compare/policies/sleeve_off_ppo0.npz': 'cc728756a3ea516dd273ee2685188ba7aee504c10a392289d09f92d1664fed02',
    'tools/compare/policies/sleeve_off_ppo1.npz': '70dc28ff8fda666c25013dfb2753d8f748ab31323fd6f2e63842a505f4239d1f',
    'tools/compare/policies/sleeve_off_ppo2.npz': 'f68a03472184389d045b24113d5645ee886897947790386e5a8f5a99e9f003e9',
    'tools/compare/policies/sleeve_off_repaired_body_ppo0.npz': 'f5f7efcf4f16bba32d9b55d301ef7600927f96733a41e64d7190a2265cd41afc',
    'tools/compare/policies/sleeve_off_repaired_body_ppo1.npz': '6d0f2724b25cd1ad6cf44b5bb63811d3592ccab7baa878451c7829479e31262a',
    'tools/compare/policies/sleeve_off_repaired_body_ppo2.npz': '4f3b2ce2be00f88e6d284b9f5353421a631a9eb3f567f89c987a9834c4662dde',
}
PLACES = {'towel': ('chest', 'middle', 'lower legs')}
PARTS = tuple('%s, %s' % k for k in METHODS)


def split(part):
    task, _, body = part.rpartition(', ')
    if (task, body) not in METHODS:
        raise SystemExit('no part %r, only: %s' % (part, '; '.join(PARTS)))
    return task, body


def switches(part):
    """Every switch of this part; None is one that must not be set."""
    task, body = split(part)
    out = {**COMMON, **SWITCHES[task], **BODIES[body], **ONLY.get((task, body), {})}
    if HEALTHY and task.startswith('sleeve'):
        out['ASSISTIVE_ARM'] = 'healthy=1'
    if RING_OVER_THE_SHOULDER and task == 'sleeve off':
        out['ASSISTIVE_RINGS'] = 'end'
    return out


def healthy(part):
    """Must everybody in this part be without an impairment? Sleeve off on real sizes: tools/thick_bodies/off.py has 'healthy=1' since card 418."""
    return part == 'sleeve off, real' or HEALTHY and part.startswith('sleeve')


def of_place(v, place):
    return v[place] if isinstance(v, dict) and place in v else v
