"""What runs on a Grok cloud machine. The agent there only types the commands that tools/grok/run.py gives it:

    python3 tools/grok/on_vm.py start <name>    # returns at once; behind it: fresh checkout of the job's commit, the laptop's package versions, the experiment
    python3 tools/grok/on_vm.py wait <name>     # at most 4 minutes, then says how far it is; again until it prints ENDED
    python3 tools/grok/on_vm.py push <name>     # rows, log and facts about the machine to the branch of the results

The job itself waits as job.json on the branch grok-job-<name>. The agent types nothing but the short name: on 28 December 2026 it
retyped a long job as base64 and got a setting and the task wrong. Standard library only.
"""
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))                             # the agent's own checkout, which may push
WORK = os.environ.get('GROK_WORK') or os.path.expanduser('~/grok-work')
GYM, PY = WORK + '/gym', WORK + '/env/bin/python'


def sh(*command, **k):
    r = subprocess.run(command, capture_output=True, text=True, **k)
    if r.returncode:
        sys.exit('FAILED: %s\n%s%s' % (' '.join(command), r.stdout[-2000:], r.stderr[-2000:]))
    return r.stdout.strip()


def net(*command, tries=8, pause=15, **k):
    """A command that needs the network: the same again when it fails. 1 January 2027: GitHub dropped the connection in the middle of a checkout, and the whole share was lost. Git itself gives up a connection that says nothing for two minutes."""
    for i in range(tries):
        r = subprocess.run(command, capture_output=True, text=True, env=dict(os.environ, GIT_HTTP_LOW_SPEED_LIMIT='1', GIT_HTTP_LOW_SPEED_TIME='120'), **k)
        if not r.returncode:
            return r.stdout.strip()
        print('no success, time %d of %d: %s\n%s' % (i + 1, tries, ' '.join(command), r.stderr[-500:]), flush=True)
        if i + 1 < tries:
            time.sleep(pause)
    sys.exit('FAILED: %s\n%s%s' % (' '.join(command), r.stdout[-2000:], r.stderr[-2000:]))


def ordered(name, d):
    """The job: from GitHub for 'start', which keeps it on the disk for the other commands."""
    if os.path.exists(d + '/job.json'):
        with open(d + '/job.json') as f:
            return json.load(f)
    net('git', 'fetch', '-q', 'origin', 'refs/heads/grok-job-' + name, cwd=REPO)
    return json.loads(sh('git', 'show', 'FETCH_HEAD:job.json', cwd=REPO))


def uv():
    found = shutil.which('uv') or os.path.expanduser('~/.local/bin/uv')
    if os.path.exists(found):
        return found
    if not os.path.exists(WORK + '/uv/bin/uv'):                             # Grok's Ubuntu has pip, but not python3-venv
        net('python3', '-m', 'pip', 'install', '-q', '--target', WORK + '/uv', 'uv')
    return WORK + '/uv/bin/uv'


def about():
    """The machine, read by this script."""
    kinds = [l.split(':')[1].strip() for l in open('/proc/cpuinfo') if l.startswith('model name')]
    memory = int(next(l.split()[1] for l in open('/proc/meminfo') if l.startswith('MemTotal'))) / 2 ** 20
    limits = {}
    for f in ('cpu.max', 'memory.max'):                                   # a container may get less than the machine has
        if os.path.exists('/sys/fs/cgroup/' + f):
            limits[f] = open('/sys/fs/cgroup/' + f).read().strip()
    cpus = len(os.sched_getaffinity(0))
    quota = limits.get('cpu.max', 'max').split()
    if quota[0] != 'max':
        cpus = max(1, min(cpus, int(int(quota[0]) / int(quota[1]))))
    if limits.get('memory.max', 'max') != 'max':
        memory = min(memory, int(limits['memory.max']) / 2 ** 30)
    return dict(processor=(kinds or [platform.machine()])[0], processors=cpus, memory_gb=round(memory, 1), limits=limits, disk_gb=round(shutil.disk_usage(WORK).free / 2 ** 30))


def digest(f):
    return hashlib.sha256(open(f, 'rb').read()).hexdigest()


def start(job, d):
    if os.path.exists(d):
        sys.exit('this job has been started here already; use wait')
    os.makedirs(d)
    with open(d + '/job.json', 'w') as f:
        json.dump(job, f)
    log = open(d + '/log.txt', 'w')
    # the shell writes the exit code and the time when everything has ended
    subprocess.Popen(['bash', '-c', '"$@"; echo $? $(date +%%s) > %s/ended' % d, 'job', sys.executable, '-u', os.path.abspath(__file__), 'work', sys.argv[2]], stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True)
    print('STARTED %s. Now run the wait command.' % job['name'])


def work(job, d):
    if not os.path.isdir(GYM):
        net('git', 'clone', '-q', '--filter=blob:none', '--no-checkout', job['repo'], GYM)
        sh('git', 'sparse-checkout', 'set', '--no-cone', '/*', '!/docs/', '!/legacy/images/', cwd=GYM)
    net('git', 'checkout', '-q', '--detach', job['commit'], cwd=GYM)
    if sh('git', 'rev-parse', 'HEAD', cwd=GYM) != job['commit'] or sh('git', 'status', '--porcelain', cwd=GYM):
        sys.exit('FAILED: not a clean checkout of ' + job['commit'])
    if not os.path.exists(PY):
        net(uv(), 'venv', '-q', '--python', '3.11', WORK + '/env')
    net(uv(), 'pip', 'install', '-q', '--python', PY, '-r', os.path.join(REPO, 'tools', 'colab', 'requirements.txt'))
    facts = about()
    facts['versions'] = sh(PY, '-c', 'import sys,mujoco,numpy,scipy; print("python", sys.version.split()[0], "mujoco", mujoco.__version__, "numpy", numpy.__version__, "scipy", scipy.__version__)')
    workers = job.get('workers') or max(1, min(facts['processors'], int(facts['memory_gb'] / 1.5)))
    command = [PY, '-W', 'ignore'] + [x.format(people=job['people'], out=d + '/rows.csv', workers=workers) for x in job['command']]
    facts.update(name=job['name'], commit=job['commit'], people=job['people'], env=job['env'], asked=job['command'], command=command[3:], workers=workers, started=time.time())
    json.dump(facts, open(d + '/about.json', 'w'), indent=1)
    env = {k: v for k, v in os.environ.items() if not k.startswith('ASSISTIVE_') and k != 'MPLBACKEND'}
    env.update(job['env'], PYTHONPATH='.', OMP_NUM_THREADS='1')
    print('READY: %s, %d processors, %.0f GB, %d workers' % (facts['processor'], facts['processors'], facts['memory_gb'], workers))
    os.chdir(GYM)
    os.execve(PY, command, env)


def wait(job, d):
    t = time.time()
    while not os.path.exists(d + '/ended') and time.time() - t < 240:
        time.sleep(3)
    rows = max(0, sum(1 for _ in open(d + '/rows.csv')) - 1) if os.path.exists(d + '/rows.csv') else 0
    if os.path.exists(d + '/ended'):
        print('ENDED with code %s, %d rows. Now run the push command.' % (open(d + '/ended').read().split()[0], rows))
    else:
        print('STILL RUNNING, %s. Run the same wait command again.' % ('%d rows' % rows if os.path.exists(d + '/about.json') else 'preparing the machine'))


def push(job, d):
    if not os.path.exists(d + '/ended'):
        sys.exit('not ended yet: run the wait command again')
    code, ended = open(d + '/ended').read().split()
    facts = json.load(open(d + '/about.json')) if os.path.exists(d + '/about.json') else dict(about(), name=job['name'], commit=job['commit'], started=int(ended))
    facts.update(code=int(code), seconds=round(int(ended) - facts['started']), rows_sha256=digest(d + '/rows.csv') if os.path.exists(d + '/rows.csv') else '', dirty=sh('git', 'status', '--porcelain', '--untracked-files=no', cwd=GYM) if os.path.isdir(GYM) else '')
    json.dump(facts, open(d + '/about.json', 'w'), indent=1)
    # the results alone on a branch without history, made beside the agent's own files
    tree = WORK + '/push-' + job['name']
    sh('git', 'init', '-q', tree)
    for f in ('rows.csv', 'log.txt', 'about.json'):
        if os.path.exists(d + '/' + f):
            shutil.copy(d + '/' + f, tree)
    sh('git', 'add', '-A', cwd=tree)
    sh('git', '-c', 'user.name=Grok cloud', '-c', 'user.email=grok-cloud@localhost', 'commit', '-q', '-m', 'Rows of %s, commit %s\n\nSigned: Grok (xAI), cloud, started by Claude (Anthropic), on Naveen\'s laptop' % (job['name'], job['commit'][:8]), cwd=tree)
    sh('git', 'fetch', '-q', tree, 'HEAD', cwd=REPO)
    net('git', 'push', '-q', 'origin', 'FETCH_HEAD:refs/heads/' + job['branch'], cwd=REPO)     # never forced: a name that exists is refused
    print('PUSHED %s, sha256 of the rows %s' % (job['branch'], facts['rows_sha256']))


if __name__ == '__main__':
    what, folder = sys.argv[1], WORK + '/out/' + sys.argv[2]
    {'start': start, 'work': work, 'wait': wait, 'push': push}[what](ordered(sys.argv[2], folder), folder)
