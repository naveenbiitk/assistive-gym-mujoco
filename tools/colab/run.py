"""Run an experiment command on Google Colab machines and bring its rows back.

    python -m tools.colab.run --name try1 --commit <full sha on GitHub> --people 604000-604009 --out rows.csv \\
        --env ASSISTIVE_FRICTION=true -- -m tools.fair.through_arm --task "sleeve on" --step 0.0025 \\
        --methods "way, by the elbow" --workers {workers} --people {people} --out {out}

What follows -- is given to python on the machine, in a fresh checkout of the commit. {people}, {out} and {workers} are filled in;
with --machines 2 the people are divided over two machines and the rows are put together again. The code comes from the public
repository, so the commit has to be pushed; nothing else leaves the laptop. Only the --env values given here are set.
Machines are stopped at the end. One exception: when the command was started and its rows could not be fetched (no connection, the
time limit), the machine stays on, KEPT is printed, and the same command with --again fetches them; look with: colab sessions.
On 28 December 2026 a free account had one machine with 2 processors; with compute units --high-mem gives 8 processors for about
0.26 units an hour.
Needs the colab command, signed in (Colab CLI 0.8.1).
"""
import argparse
import base64
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = 'https://github.com/naveenbiitk/assistive-gym-mujoco.git'
COLAB = shutil.which('colab') or os.path.join(os.path.dirname(sys.executable), 'colab')


def colab(*a, limit=120):
    r = subprocess.run([COLAB, *a], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=limit)
    if r.returncode:
        raise RuntimeError('colab %s: %s' % (a[0], (r.stdout + r.stderr)[-2000:]))
    return r.stdout


def vm(session, job, limit=120):
    told = base64.b64encode(json.dumps(job).encode()).decode()
    return colab('exec', '-s', session, '--timeout', '0', '--env', 'JOB=' + told, '-f', os.path.join(HERE, 'on_vm.py'), limit=limit)


def divide(people, n):
    a, b = (int(x) for x in people.split('-'))
    n = min(n, b - a + 1)
    cut = [a + (b - a + 1) * i // n for i in range(n + 1)]
    return ['%d-%d' % (x, y - 1) for x, y in zip(cut[:-1], cut[1:])]


def say(session, text):
    print(time.strftime('%H:%M:%S'), session, text, flush=True)


def machine(a, session, job):
    """Colab does not let you choose the processor: look at the one it gave, hand the machine back if it is another kind and ask again."""
    for i in range(1, a.tries + 1):
        made = colab('new', '-s', session, *(['--high-mem'] if a.high_mem else []))
        if 'READY' not in made:
            raise RuntimeError('no machine: ' + made)
        got = vm(session, dict(job, do='processor')).split('PROCESSOR ', 1)[1].splitlines()[0]
        if a.processor.lower() in got.lower():
            return say(session, 'processor: ' + got)
        if i == a.tries:
            return say(session, 'processor: %s, NOT %s, after %d tries; going on with it' % (got, a.processor, i))
        say(session, 'processor: %s, not %s; asking for another machine' % (got, a.processor))
        colab('stop', '-s', session)
        time.sleep(5)


def saved(path, last):
    """On the disk before anything else happens, and only then under its last name."""
    with open(path, 'rb+') as f:
        os.fsync(f.fileno())
    os.replace(path, last)
    folder = os.open(os.path.dirname(os.path.abspath(last)), os.O_RDONLY)
    os.fsync(folder)
    os.close(folder)


def digest(path):
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def ending(out, seen=None):
    """How the command ended and which rows belong to it, as the machine said it: on the disk beside the rows, before they are fetched. Rows without it, or with another checksum, are not known to be whole."""
    if seen is None:
        try:
            with open(out + '.end') as f:
                end = json.load(f)
            return end if {'ended', 'rows', 'sha256', 'log'} <= set(end) else None
        except (OSError, ValueError):
            return None
    with open(out + '.end.new', 'w') as f:
        json.dump({k: seen.get(k) for k in ('ended', 'rows', 'sha256', 'log')}, f)
    saved(out + '.end.new', out + '.end')


def stop(session, times=5):
    """Hands the machine back. '' or what is wrong: then it is still on."""
    for i in range(times):
        try:
            say(session, colab('stop', '-s', session).strip().replace('\n', ' '))
            return ''
        except Exception as e:
            why = str(e)[-300:]
            if i < times - 1:
                time.sleep(20)
    return why


def gone(session):
    """Is there surely no machine of this name any more? A list that does not come says nothing."""
    try:
        there = colab('sessions')
    except (RuntimeError, subprocess.TimeoutExpired):
        return False
    return '[%s]' % session not in there and ('No active sessions' in there or 'Hardware' in there)


def one(a, session, people, out):
    """One machine: make it, prepare it, start the command, look until it has ended, fetch the rows, stop it."""
    t, begun, safe = time.time(), a.again, False                          # begun: there may be work on the machine; safe: all of it is here
    try:
        end = ending(out) if a.again else None
        if a.again and os.path.exists(out) and end and digest(out) == end['sha256']:
            safe = True                                                   # as the first time: also a command that failed has brought its rows
            if end['ended'] != '0':
                raise RuntimeError('the command ended with %r: %s' % (end['ended'], end['log']))
            say(session, 'the rows are here already')
            return ''
        if os.path.exists(out):                                           # nobody knows any more how its command ended, or it is another file: kept, and fetched again
            os.replace(out, out + time.strftime('.unknown%d%H%M%S'))
            say(session, 'the rows here are not known to be whole: put aside, fetched again')
        if a.again and gone(session):
            begun = False
            raise RuntimeError('GONE: there is no machine of this name any more')
        job = dict(name=a.name, commit=a.commit, repo=REPO, people=people, command=a.command, env=dict(x.split('=', 1) for x in a.env))
        if not a.again:
            machine(a, session, job)
            say(session, vm(session, dict(job, do='setup', requirements=open(os.path.join(HERE, 'requirements.txt')).read()), 900).strip())
            say(session, 'ready after %.0f s; people %s' % (time.time() - t, people))
            say(session, 'the command is started')
            begun = True
            vm(session, dict(job, do='start'))
        t, heard, before, idle = time.time(), time.time(), -1, None        # idle: since when the machine says that the command has never begun
        while True:
            time.sleep(20)                                                # looking also keeps the machine from being taken as idle
            try:
                seen = json.loads(vm(session, dict(job, do='look')).split('LOOK ', 1)[1].splitlines()[0])
                heard = time.time()
            except (RuntimeError, subprocess.TimeoutExpired, IndexError) as e:
                if time.time() - heard > a.patience * 60:
                    raise RuntimeError('no answer from the machine for %.0f minutes: %s' % (a.patience, e))
                continue
            if seen.get('none'):                                          # the connection was lost before the start, perhaps in the middle of the setup: nothing has run, and 'start' refuses a second time
                idle = idle or time.time()
                if time.time() - idle > a.patience * 60:
                    begun = False
                    raise RuntimeError('the command could not be started for %.0f minutes; nothing has run' % a.patience)
                say(session, 'the command had not begun; the machine is made ready and it is started now')
                try:
                    vm(session, dict(job, do='setup', requirements=open(os.path.join(HERE, 'requirements.txt')).read()), 900)
                    vm(session, dict(job, do='start'))
                except (RuntimeError, subprocess.TimeoutExpired) as e:
                    say(session, 'start: %s' % str(e)[-200:])
                heard = time.time()
                continue
            idle = None
            if seen['rows'] != before:
                before = seen['rows']
                say(session, '%d rows after %.0f s' % (before, time.time() - t))
            if seen['ended'] or time.time() - t > a.hours * 3600:
                break
        if seen['ended']:
            ending(out, seen)
        if seen['rows'] and seen['ended']:
            for i in range(20):
                try:
                    colab('download', '-s', session, '/content/out/%s/rows.csv' % a.name, out + '.new', limit=600)
                    if digest(out + '.new') == seen['sha256']:
                        break
                    raise RuntimeError('the rows that came are not those on the machine')
                except (RuntimeError, subprocess.TimeoutExpired, OSError) as e:
                    if i == 19:
                        raise
                    say(session, 'download, again: %s' % str(e)[:200])
                    time.sleep(30)
            saved(out + '.new', out)
        safe = bool(seen['ended'])                                        # it has ended, and its rows, if there are any, are here
        if seen['ended'] != '0':
            raise RuntimeError('the command ended with %r: %s' % (seen['ended'] or 'the time limit', seen['log']))
        say(session, 'done: %d rows in %.0f s' % (seen['rows'], time.time() - t))
        return ''
    except Exception as e:
        say(session, 'FAILED: %s' % e)
        return str(e)
    finally:
        if begun and not safe:
            say(session, 'KEPT: the machine stays on, its work is not here yet; the same command with --again fetches it')
        elif not (a.again and gone(session)):
            why = stop(session, 5 if begun else 2)
            if why and not gone(session):                                 # after a refused machine there is nothing to stop
                a.on.append(session)
                say(session, 'STILL ON, look with: colab sessions: ' + why)


def main():
    argv = sys.argv[1:]
    if '--' not in argv:
        sys.exit(__doc__)
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for x in ('name', 'commit', 'people', 'out'):
        a.add_argument('--' + x, required=True)
    a.add_argument('--env', action='append', default=[], metavar='KEY=VALUE')
    a.add_argument('--machines', type=int, default=1)
    a.add_argument('--high-mem', action='store_true', help='8 processors instead of 2; needs compute units')
    a.add_argument('--processor', default='AMD', help='the kind of processor to ask for; "" takes any')
    a.add_argument('--tries', type=int, default=5, help='machines to look at before taking another kind of processor')
    a.add_argument('--hours', type=float, default=3, help='stop waiting for a machine that takes longer; it stays on')
    a.add_argument('--patience', type=float, default=30, help='minutes without an answer from a machine before it is given up')
    a.add_argument('--again', action='store_true', help='make nothing and start nothing twice: go on waiting for the machine of this --name and fetch its rows')
    a = argparse.Namespace(**vars(a.parse_args(argv[:argv.index('--')])), command=argv[argv.index('--') + 1:])
    if os.path.exists(a.out):
        sys.exit(a.out + ' is there already')
    if len(a.commit) != 40 or not subprocess.run(['git', 'branch', '-r', '--contains', a.commit], capture_output=True, text=True, cwd=HERE).stdout.strip():
        sys.exit('the commit has to be a full sha that is on GitHub')
    a.on = []
    parts = divide(a.people, a.machines)
    files = ['%s.part%d' % (a.out, i) for i in range(len(parts))]
    with ThreadPoolExecutor(len(parts)) as pool:
        bad = [e for e in pool.map(lambda i: one(a, '%s-%d' % (a.name, i), parts[i], files[i]), range(len(parts))) if e]
    rows = [r for f in files if os.path.exists(f) for r in csv.DictReader(open(f, newline=''))]
    if rows and not bad:
        with open(a.out + '.new', 'w', newline='') as f:
            w = csv.DictWriter(f, rows[0])
            w.writeheader()
            w.writerows(rows)
        saved(a.out + '.new', a.out)
        for f in files:
            os.remove(f)
            os.remove(f + '.end')
        print('%d rows in %s' % (len(rows), a.out))
    return 1 if bad or not rows else 5 if a.on else 0                         # 5: the rows are here, but a machine could not be stopped


if __name__ == '__main__':
    sys.exit(main())
