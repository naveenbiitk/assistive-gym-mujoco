"""What runs on the Colab machine. tools/colab/run.py sends this file; it is not started by hand. DO: processor, setup, start or look."""
import base64
import glob
import hashlib
import json
import os
import subprocess
import sys

HOME, PY = '/content/gym', '/content/env/bin/python'
job = json.loads(base64.b64decode(os.environ['JOB']))


def sh(*command, **k):
    r = subprocess.run(command, capture_output=True, text=True, **k)
    if r.returncode:
        sys.exit('%s\n%s%s' % (' '.join(command), r.stdout[-2000:], r.stderr[-2000:]))
    return r.stdout.strip()


if job['do'] == 'processor':
    print('PROCESSOR ' + next(l.split(':')[1].strip() for l in open('/proc/cpuinfo') if l.startswith('model name')))
elif job['do'] == 'setup':
    if not os.path.isdir(HOME):
        new = '%s.%d' % (HOME, os.getpid())                               # it gets its name when it is whole: a setup that was cut off can be made again
        sh('git', 'clone', '-q', '--filter=blob:none', '--no-checkout', job['repo'], new)
        sh('git', 'sparse-checkout', 'set', '--no-cone', '/*', '!/docs/', '!/legacy/images/', cwd=new)
        os.rename(new, HOME)
    sh('git', 'checkout', '-q', '--detach', job['commit'], cwd=HOME)
    assert sh('git', 'rev-parse', 'HEAD', cwd=HOME) == job['commit'] and not sh('git', 'status', '--porcelain', cwd=HOME)
    with open('/content/requirements.txt', 'w') as f:
        f.write(job['requirements'])
    if not os.path.exists(PY):
        sh('uv', 'venv', '-q', '--python', '3.11', '/content/env')
    sh('uv', 'pip', 'install', '-q', '--python', PY, '-r', '/content/requirements.txt')
    print(sh(PY, '-c', 'import sys,os,mujoco,numpy,scipy; print("python", sys.version.split()[0], "mujoco", mujoco.__version__, "numpy", numpy.__version__, "scipy", scipy.__version__, os.cpu_count(), "processors")'))
elif job['do'] == 'start':
    d = '/content/out/' + job['name']
    if not os.path.isdir(HOME) or not os.path.exists(PY):                 # before the folder: that one means the command has begun
        sys.exit('the machine is not ready')
    os.makedirs(d)                                                        # fails if this name has run here before: nothing is overwritten
    command = [PY, '-W', 'ignore'] + [x.format(people=job['people'], out=d + '/rows.csv', workers=os.cpu_count()) for x in job['command']]
    env = {k: v for k, v in os.environ.items() if not k.startswith('ASSISTIVE_') and k not in ('JOB', 'MPLBACKEND')}
    env.update(job['env'], PYTHONPATH='.', OMP_NUM_THREADS='1')
    log = open(d + '/log.txt', 'w')
    # the shell writes the exit code when the command has ended
    subprocess.Popen(['bash', '-c', '"$@"; echo $? > %s/ended' % d, 'job'] + command, cwd=HOME, env=env, stdout=log, stderr=log, start_new_session=True)
    print('started', ' '.join(command))
elif not os.path.isdir('/content/out/' + job['name']):                    # 'start' makes this folder first of all: without it the command has never begun
    print('LOOK ' + json.dumps({'rows': 0, 'ended': '', 'none': True, 'log': ''}))
else:
    d = '/content/out/' + job['name']
    rows = max(0, sum(1 for _ in open(d + '/rows.csv')) - 1) if os.path.exists(d + '/rows.csv') else 0
    log = open(d + '/log.txt').read()[-1500:] if os.path.exists(d + '/log.txt') else ''
    ended = open(d + '/ended').read().strip() if os.path.exists(d + '/ended') else ''
    whole = hashlib.sha256(open(d + '/rows.csv', 'rb').read()).hexdigest() if ended and rows else ''
    print('LOOK ' + json.dumps({'rows': rows, 'ended': ended, 'sha256': whole, 'log': log}))
