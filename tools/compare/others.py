"""Sleeve off, bib, blanket and towel for the common command (card 389): which way of each task's own script is which method, and one row that looks the same for every task.

Every method takes the person to be 2 cm from where the person is, except 'script, exact'. Good is the task's own rule with at most 10 N on the person.
'simple path' is the first version of each task, never tuned: a fixed path from the measured places, without looking at the cloth. The classic controller of the table is 'follows' (card 390).

Card 423 adds: the simple paths of card 390 ('nothing', 'fixed', 'follows', 'gives way') and its ideal hands ('ideal', the ceiling, not a method); the scripts repaired for thick bodies in card 418
('script, thick bodies'); the bib's numbers from the search of card 392 ('script, searched'); the blanket by the robots' own cameras of card 394 ('script, camera'). Behind any method
'|name=number' changes one of its numbers. Sleeve off, 'start=today' (``--start today``): today's script puts the sleeve on, for every method alike, and the garment holds it where it is.
"""
import importlib
import json
import os

ARMS = ('same', 'low', 'bent', 'bent and low')                          # what the person did with the arm before the sleeve comes off
OFF = "ours|moment=True|side='outer'|around=0.1|grips=0.05"            # card 354; not worse than the one before: 88 against 87 % of 141 (24 December). The hand holds only what is within 5 cm, like the simple controllers' (card 414)
TASKS = {
    'sleeve off': dict(module='tools.sleeve_off.run', share='rings_left', force='off_n', methods={
        'simple path': 'top|wrong=0.02', 'along the forearm': 'cuff|wrong=0.02', 'script': OFF + '|wrong=0.02', 'script, exact': OFF, 'simple path, exact': 'top'}),
    'bib': dict(module='tools.bib_place.run', share='cover_min', force='cloth_n', methods={
        'simple path': 'dot|wrong=0.02', 'script': 'shut|straps=0.2|wrong=0.02', 'script, exact': 'shut|straps=0.2', 'script, not closed': 'ours|density=0.42|friction=0.45|wrong=0.02'}),
    'blanket': dict(module='tools.blanket_cover.run', share='cover_min', force='cloth_n', methods={
        'simple path': 'dot|density=0.32|friction=0.45|wrong=0.02', 'script': 'wide|wrong=0.02|sees=0.01', 'script, exact': 'wide', 'script, does not look': 'wide|wrong=0.02'}),
    'towel': dict(module='tools.towel.run', share='target_min', force='cloth_n', conds=('chest', 'middle', 'lower legs'), methods={
        'simple path': 'first|wrong=0.02', 'script': 'ours|chin=0.06|wrong=0.02|sees=0.01', 'script, exact': 'ours|chin=0.06', 'script, does not look': 'ours|chin=0.06|wrong=0.02'}),
}
CLASSIC = ('nothing', 'fixed', 'follows', 'gives way', 'follows, looks')      # card 390: the floor and the simple controllers, each tuned on used people; 'follows' is the classic controller of the table, for blanket and towel with a look at the cloth's edge (card 414)
SIMPLE = {**{k: k for k in CLASSIC}, 'ideal': 'ideal'}
CAMERA, TUNED = 'script, camera', 'follows, tuned for real sizes'
TUNED_LOOKS = 'follows, looks, tuned for real sizes'                      # blanket and towel: the simple controller that sees the cloth's edge, searched on real sizes (card 433)
#: ``--scene final`` (card 433): what cards 415 and 424 changed in the scene, for every method alike. The person lies in the bed, the robots stay clear of a wide body, the bed goes down, the chest's towel has a cut-out for the neck. The bed is
#: let down as far as the scripts' own carry height needs it (``bed_for``), so that a method which carries higher does not get another bed.
FINAL = {'blanket': '|in_bed=True|clear=0.06|bed_down=0.12|bed_for=0.25', 'towel': '|in_bed=True|clear=0.06|bed_down=0.25|only_high=True|bed_for=0.15', 'bib': ''}
CUT = {('towel', 'chest'): '|notch=(0.10,0.1,0.3)'}
REPAIRED = 'script, repaired'                                           # and what the same cards changed in the scripts' paths; with --scene final these are the scripts of cards 415 ('higher', 'softer') and 424 ('cut2')
PATHS = {'bib': '|over=0.1', 'blanket': '|spread=-0.08|taut=0.0|above_body=0.25', 'towel': '|lay_ridge=0.4|follow=0.2|early=0.08|chin=0.04|fit=0.95'}
CHEST = '|lay_ridge=0.25|follow=0.2|early=0.08|chin=0.055|fit=0.98|least=0.03|yields=5'

#: Card 432: scripts that hold for dry and for moist skin and are not told which. Towel: over hips and thighs (``middle``) the hands start further apart, go slower and come together while they go down; chest and lower legs need nothing. Sleeve
#: off: when the hand feels that the sleeve sticks at the elbow it lets go, brings the cuff's back side round the elbow and takes the cuff again (``stuck`` in tools/sleeve_off/run.py). Sleeve on: by_way.py, ``way, both skins``.
BOTH = 'script, both skins'
SIMPLE_BOTH = {'sleeve off': 'follows, both skins', 'towel': 'follows, looks, both skins'}      # the simple controllers with numbers searched on both skins (tools/classic/numbers.py)
YIELDS = 'gives way, both skins'                                          # sleeve off: the simple controller of card 463, a slower hand that gives way
STUCK = "stuck=(2.0,{'drop':0.24,'behind':1.0,'ahead':0.10,'feel':5.0})|feel=6.0"
#: Card 454, sleeve off, usual body: the same, and when the sleeve still sticks the shoulder end is brought round the elbow too, and a hand that feels more than 7 N, or comes to its end with the sleeve still on, takes the cuff again (``tail``, ``most``, ``retry``).
ENDS = 'script, both ends'
TAIL = "tail=(3.0,{'drop':0.10,'behind':1.0,'ahead':0.10,'feel':5.0})|retry=3|most=7.0"
#: Card 463, sleeve off, usual body: the same script, and at the first sign that the sleeve sticks (``stuck``, ``tail``, or a grip that ended with it still on) a slow pull that lifts the cuff off the elbow: the simple controller's path, higher,
#: by a hand that holds 5 N while the cloth creeps along (``slow_pull``).
LIFTS = 'script, lifts'
LIFT = "late=(1,{'high':0.42,'more':1.5},3)|soon=('stuck','tail')"
#: Card 472, sleeve off, usual body: the same way, against single hard presses. The slow-down rule knows the joints' limits (``limits``), the first move ends when it feels 4 N (``ends``), the hand waits for the right moment with every arm that
#: trembles, before the first move too (``sees``, ``moment``), and a pull comes to its speed in 1 s (``soft``).
SOFTLY = 'script, softly'
SOFT = "limits=True|sees=0.005|moment='both'|ends=(4.0,0.5,1)|soft=10"
MIDDLE = 'spread=-0.08|speed=0.05|taut=0.12'


def scene_text(task, cond):
    return FINAL[task] + CUT.get((task, cond), '') if os.environ.get('ASSISTIVE_SCENE') == 'final' and task in FINAL else ''


def more_ways():
    from tools.thick_bodies.off import HEEL
    from tools.thick_bodies.run import TOWEL_2
    return {'sleeve off': {'script, thick bodies': OFF + '|wrong=0.02|' + HEEL}, 'towel': {'script, thick bodies': TASKS['towel']['methods']['script'] + '|' + TOWEL_2},
            'bib': {'script, searched': 'shut|straps=0.2|wrong=0.02|pass_by=0.03068|corridor=0.2994|high=0.1318|down=0.009985|speed=0.08134'}}


def rule(change):
    """Behind a simple controller 'slow=' is the slow-down rule of card 428, as behind every other method; the yielding hand's own number of that name is not changed here."""
    return '|'.join('damper=' + x[5:] if x.startswith('slow=') else x for x in change.split('|'))


def split(task, name, cond=''):
    """(simple path or None, its changed numbers, the way's text) of a method."""
    base, _, change = name.partition('|')
    if base == TUNED:
        from tools.real_sizes.numbers import FOLLOWS
        return 'follows', '|'.join(x for x in (FOLLOWS[task], rule(change)) if x), ''
    if base == TUNED_LOOKS:
        from tools.real_sizes.numbers import LOOKS
        return 'follows, looks', '|'.join(x for x in (LOOKS.get((task, cond)) or LOOKS[task], rule(change)) if x), ''
    if base == SIMPLE_BOTH.get(task):
        from tools.classic.numbers import BOTH_SKINS
        return base[:-len(', both skins')], '|'.join(x for x in (BOTH_SKINS[task], rule(change)) if x), ''
    if base == BOTH and task == 'towel':
        return split(task, '|'.join([REPAIRED] + ([MIDDLE] if cond == 'middle' else []) + ([change] if change else [])), cond)
    if base == BOTH and task == 'sleeve off':
        real = os.environ.get('ASSISTIVE_START') in ('today', 'way')    # real sizes: card 418's script as it is. It goes round the elbow for everybody; STUCK behind it changed nothing (22 used people)
        return None, '', '|'.join([more_ways()[task]['script, thick bodies'] if real else TASKS[task]['methods']['script'] + '|' + STUCK] + ([change] if change else []))
    if base == ENDS and task == 'sleeve off':
        assert os.environ.get('ASSISTIVE_START') not in ('today', 'way'), 'not tried on real sizes yet'
        return split(task, '|'.join([BOTH, TAIL] + ([change] if change else [])), cond)
    if base == LIFTS and task == 'sleeve off':
        return split(task, '|'.join([ENDS, LIFT] + ([change] if change else [])), cond)
    if base == SOFTLY and task == 'sleeve off':
        return split(task, '|'.join([LIFTS, SOFT] + ([change] if change else [])), cond)
    if base == YIELDS and task == 'sleeve off':
        from tools.classic.numbers import YIELDS_BOTH
        return 'gives way', '|'.join(x for x in (YIELDS_BOTH, rule(change)) if x), ''
    if base in SIMPLE:
        return SIMPLE[base], rule(change), ''
    if base == REPAIRED and task in PATHS:
        return None, '', TASKS[task]['methods']['script'] + (CHEST if cond == 'chest' else PATHS[task]) + ('|' + change if change else '')
    ways = {**TASKS[task]['methods'], **more_ways().get(task, {})}
    return None, '', ways[base] + ('|' + change if change else '') if base in ways else name


def jobs(task, methods, people):
    from tools.dressing_path.run import ROBOTS
    ways = {*TASKS[task]['methods'], *more_ways().get(task, {}), TUNED, *SIMPLE, *({CAMERA} if task == 'blanket' else ()), *({TUNED_LOOKS} if task in ('blanket', 'towel') else ()), *({REPAIRED} if task in PATHS else ()), *({BOTH, SIMPLE_BOTH[task]} if task in SIMPLE_BOTH else ()), *({ENDS, LIFTS, SOFTLY, YIELDS} if task == 'sleeve off' else ())}
    for m in methods:
        assert (m.partition('|')[0] in ways or m.startswith(IDEAL) and task == 'sleeve off' or '|' in m or m.startswith('net=') and task != 'sleeve off' or m.startswith((*LED, 'posture=')) and task == 'sleeve off') and (not m.startswith('follows, looks') or task in ('blanket', 'towel')), '%s has no method %s, only %s' % (task, m, ', '.join(sorted(ways)))
    if task == 'sleeve off':
        return [(task, ROBOTS[p % 5], ARMS[p // 5 % 4], m, p) for p in people for m in methods]
    return [(task, '', c, m, p) for p in people for c in TASKS[task].get('conds', ('',)) for m in methods]


def _nothing(u, t, go, steps):
    t.phase = 'pull'
    for _ in range(steps):
        go([0.0] * u.action_robot_len)
    return 0.0


LED = ('rl=', 'copy=', 'diffusion=', 'through=')


def leads(name, person):
    """Sleeve off: what takes the place of the script's hand from where it begins, or None: a policy (card 431), copies of the script (455, 466), the script through the copy's hand (455)."""
    if not name.startswith(LED):
        return None
    from tools.compare import copying_off, rl_off
    return rl_off.undress(name[3:]) if name.startswith('rl=') else copying_off.undress(name, person)


def sleeve_off(robot, arm, name, person):
    """One run with today's start (``--start today`` or ``way``), for the script and the simple paths alike."""
    from tools.classic import sleeves
    from tools.classic.numbers import numbers
    from tools.compare.sizes import puts_on, scene
    from tools.sleeve_off import run as off
    from tools.thick_bodies import off as thick
    policy = leads(name, person)                                                # card 446: a policy leads the hand from here on
    simple, change, way = (None, '', OFF + '|wrong=0.02') if policy else split('sleeve off', name)
    script, cond = off.undress, scene(robot, 'nominal', person)
    if simple in ('fixed', 'follows', 'gives way'):
        off.undress = lambda u, t, go, **kw: sleeves.pull_off(u, t, go, person, numbers('sleeve off', simple, change), simple)
    elif simple == 'nothing':
        off.undress = lambda u, t, go, **kw: _nothing(u, t, go, off.STEPS)
    elif policy:
        off.undress = lambda u, t, go, **kw: policy(u, t, go, robot)
    try:
        return thick.episode((None, puts_on() + (' ideal|' if simple == 'ideal' else '|'), person), cond=cond, text=way or OFF)
    finally:
        off.undress = script


IDEAL = 'ideal hands: '


def ideal_off(run, robot, cond, way, person):
    from tools.classic.hands import IdealHand
    script, toward, hand = run.undress, run.toward, []

    def undress(u, t, go, **kw):
        if not hand:                                                    # ``undress`` calls itself when it takes the cuff again
            hand.append(IdealHand(u))
            run.toward = lambda u, t, goal: hand[0].toward(goal)
        u.told_wrong, t.slow = None, None
        return script(u, t, go, **dict(kw, room=None))
    run.undress = undress
    try:
        return run.episode((robot, 'nominal', cond, way, person))
    finally:
        run.undress, run.toward = script, toward
        for h in hand:
            h.restore()


def episode(job):
    from tools.compare.sizes import puts_on, text
    task, robot, cond, name, person = job
    t, more = TASKS[task], '' if task == 'sleeve off' else scene_text(task, cond) + text(task, person) + os.environ.get('ASSISTIVE_MORE', '')
    run, (simple, change, way) = importlib.import_module(t['module']), (None, '', name) if name.startswith((*LED, IDEAL)) else split(task, name, cond)
    if task == 'sleeve off':
        if name.startswith(LED) and not puts_on():                      # card 431: a policy leads the hand from where the script begins to take the sleeve off
            script, hand = run.undress, leads(name, person)
            run.undress = lambda u, t, go, **kw: hand(u, t, go, robot)
            try:
                r = run.episode((robot, 'nominal', cond, OFF + '|wrong=0.02', person))
            finally:
                run.undress = script
        elif name.startswith('posture='):                               # card 419: the whole arm's posture is planned first. The sleeve is tied at the start as for every other method here
            from tools.posture import off as planned
            assert not puts_on() and os.environ.get('ASSISTIVE_SIZES', 'usual') == 'usual', 'not made for this start yet'
            r = planned.episode(robot, cond, name[8:].replace('|old ties', '') + '|old ties', person)
        elif puts_on():
            r = sleeve_off(robot, cond, name, person)
        elif simple:                                                    # on the scene of the script; what the controller is told is 2 cm wrong all the same
            from tools.classic import sleeves
            from tools.classic.numbers import numbers
            script, run.undress = run.undress, lambda u, t, go, **kw: _nothing(u, t, go, run.STEPS) if simple == 'nothing' else sleeves.pull_off(u, t, go, person, numbers(task, simple, change), simple)
            try:
                r = run.episode((robot, 'nominal', cond, OFF + '|wrong=0.02', person))      # for its slow-down rule; its path has the same 2 cm by itself
            finally:
                run.undress = script
        elif name.startswith(IDEAL):                                    # a hand in the air that knows the arm exactly, with a script's way: is there room at all? Not a method (card 454)
            r = ideal_off(run, robot, cond, split(task, name[len(IDEAL):], cond)[2], person)
        else:
            r = run.episode((robot, 'nominal', cond, way, person))
        if not r.get('error') and not r.get('size_mm'):
            from tools.tuned_script.run import arm_radius
            r = dict(r, size_mm=round(1000 * arm_radius(run.scene(robot, 'nominal')), 1))
        if r.get('start') == 'stopped':
            r.setdefault('up_moved', '')
    elif simple:
        from tools.classic import beds
        try:
            r = beds.episode(task, simple, person, change, target=cond or None, more=more, raw=True)
        except Exception as x:                                                                           # noqa: BLE001
            r = dict(error='%s: %s' % (type(x).__name__, str(x)[:100]))
    elif name == CAMERA:
        from tools.by_sight import blanket
        r = blanket.episode(('', '', 'camera', person), more=more)
    else:
        pilot = {}
        if name.startswith('net='):                                     # a trained network moves the hands (two_hands.py), with the script's cloth and senses
            from tools.compare.two_hands import Net, Pilot
            way, pilot = split(task, Net(name[4:]).about.get('script', 'script'), cond)[2], dict(pilot=Pilot(name[4:], (task + ' ' + cond).strip()))
        r = run.episode((person, cond, way + more) if task == 'towel' else (person, way + more), **pilot)
    row = dict(arm_mm=r.get('size_mm', ''), raw=json.dumps({k: v for k, v in r.items() if v not in ('', None)}, default=float), robot=robot, cond=cond or r.get('posture') or r.get('pose') or '', method=name, person=person, error=r.get('error', ''), gender=r.get('gender', ''), up=r.get(t['share'], ''), peak_n=r.get(t['force'], ''),
               cloth_n=r.get('off_cloth_n', r.get('cloth_n', '')), robot_n=r.get('off_robot_n', r.get('robot_person_n', '')))
    try:
        for k, most in (('good', 10.0), ('good15', 15.0)):
            row[k] = int(bool(run.good({**dict.fromkeys(run.FIELDS, ''), **r}, force=most)))
        row['start'] = '' if task != 'sleeve off' or run.was_on(r) else 'was not on'
        if row['start']:                                                # no valid start, no success (card 531)
            row.update(good=0, good15=0)
    except (ValueError, KeyError, TypeError) as x:                      # a stopped run without its numbers is not good
        row.update(good=0, good15=0, error=row['error'] or 'no numbers: %s' % x)
    return row
