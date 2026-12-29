"""The first paper's one setup, as numbers (hub card 531; section 2 and 4 of the wiki page Paper-1-Locked-Plan, 28 December 2026).

This is the only place where a value of the paper stands. ``run.py`` builds the whole environment from it, ``check.py`` reads the compiled model back against it.
When a repair of card 531 is merged: change its value here and take its name out of ``WAITS``.
"""
PLAN = 'Paper-1-Locked-Plan, 28 December 2026'
MUJOCO = '4.2.0'
LIMITS = (10.0, 15.0)                                                     # N, every run is scored at both
CONTROL = 0.1                                                             # s, between two orders of a controller
WRONG, SEES = 0.02, 0.01                                                  # m: the body's place, the edge of a bed cloth
BLOCKS = {'rehearsal': (446000, 446029), 'final': (620000, 620299)}       # the planned people
USED = ((446030, 446129), (604000, 604059), (611000, 611059), (612000, 612059))      # for checks only
CHECK_MOST = 2                                                            # people a part in a check
LOCKED = ((500000, 500299), (620000, 620299))
GO_AHEAD = '~/research/data/paper1/go-ahead.json'                         # made by hand after Codex's approval and Naveen's yes; nothing here writes it
SENTENCE = 'All listed repairs passed. Approved for the final experiment.'

# ---- Naveen decides these. Each is one line; a rehearsal and the final test do not start before its question is taken out of ``OPEN`` below.
HEALTHY = False                                                           # True: only people without an impairment in sleeve on (both bodies) and in sleeve off on the usual body. Sleeve off on real sizes has always had only healthy people
RING_OVER_THE_SHOULDER = False                                            # True: in the dressed start a ring on the upper arm's round end over the shoulder joint counts as on: eight more of the 60 used real-size people (612000-612059)
CONTROLLER = 'card 433'                                                   # 'card 458': the simple controller on real sizes, both sleeves, with the numbers of the rows that the plan quotes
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
REACH = {'S': dict(top=(3,), cuff=(3, 1), far=(0.07 ** 2 + 0.04 ** 2) ** 0.5 + 0.05), 'C': dict(top=(), cuff=(3,), far=(0.07 ** 2 + 0.04 ** 2) ** 0.5 + 0.05), 'P': dict(top=(3,), cuff=(3,), far=0.085),
         'B': dict(top=(3, 1), cuff=(3, 1), far=0.1 * 3 ** 0.5 + 0.05), 'D': dict(top=(3, 1), cuff=(3, 1), far=0.1 * 3 ** 0.5 + 0.05)}
SCORE = {'sleeve on': dict(up=0.60), 'sleeve off': dict(rings_left=0, on_at_start=0.40), 'bib': dict(covered=0.90), 'blanket': dict(covered=0.90), 'towel': dict(covered=0.90)}

# Values whose repair is not merged yet: a check run reports them and goes on, a rehearsal and the final test do not start.
WAITS = {}
# Questions that only Naveen can answer. A rehearsal and the final test do not start while one stands here: set the line at the top of this file, then take the question out.
OPEN = (
    'Only healthy people in the sleeve tasks (HEALTHY)? Now: as they are drawn, a quarter each healthy, limits, weak, tremor; sleeve off on real sizes only healthy ones.',
    'Is the ideal hand that puts the sleeve on before sleeve off accepted? It is in the program; the robot itself pressed up to 59 N.',
    'The eight used real-size people with 8 of 9 rings by the strict count (RING_OVER_THE_SHOULDER)? Now: left out.',
    "The simple controller's numbers for real sizes, sleeves (CONTROLLER)? Now card 433's (tools/real_sizes/numbers.py); the rows that the plan quotes (0/57 against our script's 52/57) used card 458's.",
)

_P = 'tools/compare/policies/'


def _three(kind, name, after='|slow=0.03'):
    return tuple('%s=%s%s%d.npz%s' % (kind, _P, name, k, after) for k in range(3))


# The simple controller on real sizes. Card 458's numbers are written behind the name exactly as in the reported rows: ~/research/data/card522/off_shared.csv (0 of 57) and on_stop_shared_mesh2_bar.csv.
_C = {'card 433': {'sleeve on': '', 'sleeve off': ''},
      'card 458': {'sleeve on': '|speed=0.2137|front=0.05867|past=0.2058|higher=-0.02608|end=1.054', 'sleeve off': '|cuff=1|speed=0.02116|over=0.07058|high=0.2503'}}
_REAL_C = {k: ('follows, tuned for real sizes%s|slow=0.03' % v,) for k, v in _C[CONTROLLER].items()}

# S script, C tuned simple controller, P PPO, B plain copying, D Diffusion Policy
METHODS = {
    ('sleeve on', 'usual'): dict(S=('way, by the elbow',), C=('follows|slow=0.03',), P=_three('rl', 'sleeve_on_ppo'), B=_three('copy', 'sleeve_on_copied'), D=_three('diffusion', 'sleeve_on_diffusion')),
    ('sleeve on', 'real'): dict(S=('way, by the elbow',), C=_REAL_C['sleeve on'], P=_three('rl', 'sleeve_on_repaired_body_ppo'), B=_three('copy', 'sleeve_on_real_sizes_copied'), D=_three('diffusion', 'sleeve_on_real_sizes_diffusion')),
    ('sleeve off', 'usual'): dict(S=('script|slow=0.03',), C=('follows|slow=0.03',), P=_three('rl', 'sleeve_off_ppo'), B=_three('copy', 'sleeve_off_copied', '|slow=0.03|further=1'), D=_three('diffusion', 'sleeve_off_diffusion', '|slow=0.03|grips=1|further=1')),
    ('sleeve off', 'real'): dict(S=('script, thick bodies|slow=0.03|ends=(4.0,0.5,1)|soft=10',), C=_REAL_C['sleeve off'], P=_three('rl', 'sleeve_off_repaired_body_ppo'), B=_three('copy', 'sleeve_off_real_sizes_copied', '|slow=0.03|further=1'),
                                 D=tuple('diffusion=~/research/data/card470/diffusion%d.npz|slow=0.03|grips=1|further=1' % k for k in range(3))),
    ('bib', 'usual'): dict(S=('script, repaired',), C=('follows',)), ('bib', 'real'): dict(S=('script, repaired',), C=('follows',)),
    ('blanket', 'usual'): dict(S=('script, repaired',), C=('follows, looks',)), ('blanket', 'real'): dict(S=('script, repaired',), C=('follows, looks, tuned for real sizes',)),
    ('towel', 'usual'): dict(S=('script, repaired',), C=('follows, looks',)), ('towel', 'real'): dict(S=('script, repaired',), C=('follows, looks, tuned for real sizes',)),
}
# SHA-256 of every network. From final_plan.json where it names the file; the six others (US sleeve off: PPO of card 474, Diffusion Policy of card 470) from the files as they were on 28 December.
FILES = {
    'tools/compare/policies/sleeve_off_copied0.npz': '6ba30443b360990d45b56238656411ac49009cacffe12e44ae86c7f59cda303b',
    'tools/compare/policies/sleeve_off_copied1.npz': '725a495924ae3064fb9b454dd31c9f158fea2ca147f9197a70338a7c5d227f23',
    'tools/compare/policies/sleeve_off_copied2.npz': '8ef88934e33cd1f7a3107aa03ad6f35427daf24791724b3846642cc752b2596d',
    'tools/compare/policies/sleeve_off_diffusion0.npz': '431b350ba7bb1764d157b42755cf1a613e90ded98c8ee68311d5c022b7fcd4ec',
    'tools/compare/policies/sleeve_off_diffusion1.npz': '2d10fbeed8a055cdc33841cda662fda8d1cc09da10251041a6f6e39a0de6dd38',
    'tools/compare/policies/sleeve_off_diffusion2.npz': '5ddb5187599e8983900f1970a3c1c96a4d10da0e18fd04089898cfacbe49c5af',
    'tools/compare/policies/sleeve_off_ppo0.npz': 'cc728756a3ea516dd273ee2685188ba7aee504c10a392289d09f92d1664fed02',
    'tools/compare/policies/sleeve_off_ppo1.npz': '70dc28ff8fda666c25013dfb2753d8f748ab31323fd6f2e63842a505f4239d1f',
    'tools/compare/policies/sleeve_off_ppo2.npz': 'f68a03472184389d045b24113d5645ee886897947790386e5a8f5a99e9f003e9',
    'tools/compare/policies/sleeve_off_real_sizes_copied0.npz': '88ca4be901eb1846ce50904f1d316e4610ea790e46e81be07edf897e1a92c92c',
    'tools/compare/policies/sleeve_off_real_sizes_copied1.npz': 'b24e8a6dff7c4f9e697e60e9af3334aab6ed12fe548c2582002129cea96ef551',
    'tools/compare/policies/sleeve_off_real_sizes_copied2.npz': '56e3738b75fb3c21857349e91a9f3c862175e6fe3ae12a9d5a0afe1d61066563',
    'tools/compare/policies/sleeve_off_repaired_body_ppo0.npz': 'f5f7efcf4f16bba32d9b55d301ef7600927f96733a41e64d7190a2265cd41afc',
    'tools/compare/policies/sleeve_off_repaired_body_ppo1.npz': '6d0f2724b25cd1ad6cf44b5bb63811d3592ccab7baa878451c7829479e31262a',
    'tools/compare/policies/sleeve_off_repaired_body_ppo2.npz': '4f3b2ce2be00f88e6d284b9f5353421a631a9eb3f567f89c987a9834c4662dde',
    'tools/compare/policies/sleeve_on_copied0.npz': 'bc18c3d1d098265837809235b238405a0afc37dcbb1927b9d5b31c5eb08f82ac',
    'tools/compare/policies/sleeve_on_copied1.npz': '7205461dfbb4505f5a9384bdeee5812f37bf88cac3c1f89e41a4273463f2d394',
    'tools/compare/policies/sleeve_on_copied2.npz': '0bcd337c40fd401e510422caeab6fba74009767e57725cfd98e4d54df35f0263',
    'tools/compare/policies/sleeve_on_diffusion0.npz': 'afbfe7a513582ddbab63ef6e878bba5560884c3c5fd32e5f4fa30d01fdd8852c',
    'tools/compare/policies/sleeve_on_diffusion1.npz': 'fe22c29f7d658ef2772bcf392af72a7da88681e8d5658db42ae818081fa7d4f6',
    'tools/compare/policies/sleeve_on_diffusion2.npz': 'edf33be95027db6fa6b362c11d87a34499d85f89d33f308a7519b661ee6ffe66',
    'tools/compare/policies/sleeve_on_ppo0.npz': 'b6dad713a247f49d69b04de130d87bc59dcc844f50181f58560ad7fb479d710a',
    'tools/compare/policies/sleeve_on_ppo1.npz': 'f23917a76c12200b7050d341a662a827d802874443cd51d96b15e76514b79aa1',
    'tools/compare/policies/sleeve_on_ppo2.npz': '2a74760cfe696542959d9fffc6af4d43c9f5434585a1e0cdb172e9b75623429c',
    'tools/compare/policies/sleeve_on_real_sizes_copied0.npz': '7385e9c5f86e24e5f56bf1f3c22e72a09c8e80882bf4b5a505e38577b26e108d',
    'tools/compare/policies/sleeve_on_real_sizes_copied1.npz': '1c1997779669cf976fbc3317c170a7309fef6611444ccd5028f7820b950babb6',
    'tools/compare/policies/sleeve_on_real_sizes_copied2.npz': '636151e6abf7798dd94d438cbb6ff41e054b971653740a12f8306e6146865660',
    'tools/compare/policies/sleeve_on_real_sizes_diffusion0.npz': 'a96e7ca90843a13c4839ceb827606c609b00a7a8eb323467d46d19c04894ead8',
    'tools/compare/policies/sleeve_on_real_sizes_diffusion1.npz': '06f25f6120947043e431c4037f0b283421ad9be9f93e09fe98b5b11a2419ab70',
    'tools/compare/policies/sleeve_on_real_sizes_diffusion2.npz': 'd2bec67c0d33ce8a14fa8c37b8316e87862f91abd4199e5e158ecb8138c7318f',
    'tools/compare/policies/sleeve_on_repaired_body_ppo0.npz': 'f17a8a8e153c5d7ce1cb9636c109ed01e0a6ed141f4496752faa1ef9c5a9d515',
    'tools/compare/policies/sleeve_on_repaired_body_ppo1.npz': '0b04f214a6dde505a74b6177eacfe80c224ee0a80606572068d07154df00e832',
    'tools/compare/policies/sleeve_on_repaired_body_ppo2.npz': 'a005ae00665a37a5b8acd206179522081610718fdf3893a18f0c28c1a9111367',
    '~/research/data/card470/diffusion0.npz': 'dda822553c24f3652656dce590723bfd287df58705144afaa7bd6820be06ebf3',
    '~/research/data/card470/diffusion1.npz': '28ae78152e836da41edbbe74ff20af5636f2ad0a0f33bbe4a3e8d199f98fdbb2',
    '~/research/data/card470/diffusion2.npz': '9118d6e5bdd534143a689bc2efeb52b8837a098e8c3a5e01eeb3bdaf5ad6a044',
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
