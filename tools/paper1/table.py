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

# Every switch that the code reads. None: not set at all. What stands in the shell never counts.
COMMON = {
    'ASSISTIVE_FRICTION': 'true', 'ASSISTIVE_CLOTH_SKIN': 'arm, shared', 'ASSISTIVE_WRIST': 'measured',
    'ASSISTIVE_CLOTH_CONTACT': None, 'ASSISTIVE_BED': None, 'ASSISTIVE_AIR': None, 'ASSISTIVE_HANG': None, 'ASSISTIVE_CHAIR': None, 'ASSISTIVE_STAND': None, 'ASSISTIVE_ARMPIT': None, 'ASSISTIVE_PARTS': None,
    'ASSISTIVE_MORE': '', 'ASSISTIVE_WRONG': '', 'ASSISTIVE_ARM': '', 'ASSISTIVE_GIVES': '', 'ASSISTIVE_PLACE': None, 'ASSISTIVE_UNTIL': None,
    'ASSISTIVE_STOP': None,                                               # whole runs; see OPEN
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
ROOM = dict(chair=0.030, trunk=0.015)                                       # m, the dressed arm at the start; written into every sleeve's row and counted, it stops nothing
WRIST = {'male': 0.1759, 'female': 0.1548}                                # m round, times the hand's scale
# The hand's hold. A sleeve: as the original did it, three points of 5 g; however many points hold now, together the same weight (1 %) and the same force at 1 mm (10 %), and each as strong as the next (10 %).
GRIP = {
    'sleeve on': dict(points=5, original=3, mass=0.005, hold=dict(solref=0.02, solimp=(0.98, 0.99), width=0.001)),
    'sleeve off': dict(points=5, original=3, mass=0.005, hold=dict(solref=0.02, solimp=(0.98, 0.99), width=0.001)),      # each time the hand takes the sleeve
    'bib': dict(attachments=8, hold=dict(solref=0.015, solimp=(0.9, 0.95), width=0.001)), 'blanket': _SHEET, 'towel': _SHEET,
}
SCORE = {'sleeve on': dict(up=0.60), 'sleeve off': dict(rings_left=0, on_at_start=0.40), 'bib': dict(covered=0.90), 'blanket': dict(covered=0.90), 'towel': dict(covered=0.90)}

# Values whose repair is not merged yet: a check run reports them and goes on, a rehearsal and the final test do not start.
# The force: the original's three points hold with 3.75 N at 1 mm. With contact 'arm, shared' the hold is 2.76 N on both meshes, also after the repair (card-531-grip, 72a6f1d3), because MuJoCo's impedance stops at 0.9999.
# Mass and equal forces are repaired and checked now; which force is the right one is a question for the check of the plan.
WAITS = {'grip: force': 'card 531: the original\'s 3.75 N, or 2.76 N as today\'s mesh holds with this contact?'}
# Questions that the plan leaves open. A rehearsal and the final test do not start while one stands here.
OPEN = (
    "C on real US sizes, sleeves: final_plan.json says 'follows, tuned for real sizes' with card 433's numbers in tools/real_sizes/numbers.py; the used-people rows that the plan quotes (0/57 and 52/57) used card 458's newer numbers, which are not in this branch.",
    "PPO for sleeve off on real US sizes: the plan says 'repaired-body US PPO', read here as card 474's sleeve_off_repaired_body_ppo; final_plan.json still names card 446's sleeve_off_real_sizes_ppo.",
    'Whole runs or the early stop after 2 s without a move (ASSISTIVE_STOP=2)? The plan does not say; its 34 hours for sleeve on were measured with the early stop.',
)

_P = 'tools/compare/policies/'


def _three(kind, name, after='|slow=0.03'):
    return tuple('%s=%s%s%d.npz%s' % (kind, _P, name, k, after) for k in range(3))


# S script, C tuned simple controller, P PPO, B plain copying, D Diffusion Policy
METHODS = {
    ('sleeve on', 'usual'): dict(S=('way, by the elbow',), C=('follows|slow=0.03',), P=_three('rl', 'sleeve_on_ppo'), B=_three('copy', 'sleeve_on_copied'), D=_three('diffusion', 'sleeve_on_diffusion')),
    ('sleeve on', 'real'): dict(S=('way, by the elbow',), C=('follows, tuned for real sizes|slow=0.03',), P=_three('rl', 'sleeve_on_repaired_body_ppo'), B=_three('copy', 'sleeve_on_real_sizes_copied'), D=_three('diffusion', 'sleeve_on_real_sizes_diffusion')),
    ('sleeve off', 'usual'): dict(S=('script|slow=0.03',), C=('follows|slow=0.03',), P=_three('rl', 'sleeve_off_ppo'), B=_three('copy', 'sleeve_off_copied', '|slow=0.03|further=1'), D=_three('diffusion', 'sleeve_off_diffusion', '|slow=0.03|grips=1|further=1')),
    ('sleeve off', 'real'): dict(S=('script, thick bodies|slow=0.03',), C=('follows, tuned for real sizes|slow=0.03',), P=_three('rl', 'sleeve_off_repaired_body_ppo'), B=_three('copy', 'sleeve_off_real_sizes_copied', '|slow=0.03|further=1'),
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
    return {**COMMON, **SWITCHES[task], **BODIES[body], **ONLY.get((task, body), {})}


def of_place(v, place):
    return v[place] if isinstance(v, dict) and place in v else v
