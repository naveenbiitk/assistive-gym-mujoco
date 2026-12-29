"""Run an experiment command on a Grok cloud machine and bring its rows back.

    python -m tools.grok.run --name try1 --commit <full sha on GitHub> --people 604000-604009 --out rows.csv \\
        --env ASSISTIVE_FRICTION=true -- -m tools.fair.through_arm --task "sleeve on" --step 0.0025 \\
        --methods "way, by the elbow" --workers {workers} --people {people} --out {out}

As tools/colab/run.py, with one difference: an agent (an AI model) sits between us and the machine. It is told to type three
commands of tools/grok/on_vm.py and nothing else; the job waits on a branch grok-job-<name>, so that nothing is retyped. The rows come back on a branch grok-rows-<name> with the machine, the versions,
the commit and the checksum, and this script refuses them if any of these is wrong. Needs grok (2.0 or later), signed in, a plan
with cloud agents and GitHub connected. Start it in a clean checkout whose branch is on GitHub: the agent gets that branch.
"""
import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
REPO = 'https://github.com/naveenbiitk/assistive-gym-mujoco.git'
GROK = shutil.which('grok') or os.path.expanduser('~/.local/bin/grok')
VERSIONS = 'python 3.11.'                                                 # and the packages of tools/colab/requirements.txt
TELL = """Run a prepared job on this machine. You are only the operator: the script does all the work.

Run these commands in the root of the repository, exactly as they stand:

1. python3 tools/grok/on_vm.py start {name}
2. python3 tools/grok/on_vm.py wait {name}
   It returns after at most 4 minutes. Run it again and again until it prints ENDED. This can take up to {hours:g} hours.
3. python3 tools/grok/on_vm.py push {name}

Rules:
- Run the push command also when the job ended with an error code: its log comes back that way.
- Do not write, change or commit any file yourself, and do not open a pull request.
- Do not run any other experiment and do not repair anything. If a command fails, stop and quote its output.
- Never state a result that a command did not print. End with the last line of the push command, word for word.
"""


def git(*a, check=True):
    r = subprocess.run(['git', *a], capture_output=True, cwd=ROOT)
    if check and r.returncode:
        sys.exit('git %s: %s' % (a[0], r.stderr.decode()[-1000:]))
    return r.stdout


def order(job):
    """job.json alone, on a branch of its own without history."""
    def write(*a, text):
        return subprocess.run(['git', *a], input=text, capture_output=True, text=True, check=True, cwd=ROOT).stdout.strip()
    blob = write('hash-object', '-w', '--stdin', text=json.dumps(job, indent=1))
    commit = write('commit-tree', write('mktree', text='100644 blob %s\tjob.json\n' % blob), text="Job %s for a Grok cloud machine\n\nSigned: Claude (Anthropic), on Naveen's laptop\n" % job['name'])
    git('push', '-q', 'origin', commit + ':refs/heads/grok-job-' + job['name'])


def grok(*a, limit=180):
    r = subprocess.run([GROK, *a], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=limit, cwd=ROOT)
    if r.returncode:
        raise RuntimeError('grok %s: %s' % (' '.join(a[:2]), (r.stdout + r.stderr)[-2000:]))
    return r.stdout


def say(text):
    print(time.strftime('%H:%M:%S'), text, flush=True)


def fetched(branch):
    """The files of the results branch, or None while it is not there."""
    if not git('ls-remote', 'origin', 'refs/heads/' + branch).strip():
        return None
    git('fetch', '-q', 'origin', 'refs/heads/' + branch)
    return {f: git('show', 'FETCH_HEAD:' + f) for f in git('ls-tree', '--name-only', 'FETCH_HEAD').decode().split()}


def wrong(job, files):
    """Everything about the results that is not as ordered."""
    facts, bad = json.loads(files['about.json']), []
    wanted = dict(line.strip().split('==') for line in open(os.path.join(ROOT, 'tools', 'colab', 'requirements.txt')) if '==' in line)
    for k in ('name', 'commit', 'people', 'env'):
        if facts.get(k) != job[k]:
            bad.append('%s is %r' % (k, facts.get(k)))
    if facts.get('asked') != job['command']:
        bad.append('the command is %r' % facts.get('asked'))
    said = facts.get('versions', '')
    if VERSIONS not in said or any('%s %s' % (p, wanted[p]) not in said for p in ('mujoco', 'numpy', 'scipy')):
        bad.append('versions: ' + said)
    if facts.get('code') != 0:
        bad.append('the command ended with %s: %s' % (facts.get('code'), files.get('log.txt', b'').decode()[-1500:]))
    if facts.get('dirty'):
        bad.append('files were changed on the machine: ' + facts['dirty'])
    if hashlib.sha256(files.get('rows.csv', b'')).hexdigest() != facts.get('rows_sha256'):
        bad.append('the rows are not those the script wrote')
    return bad


def main():
    argv = sys.argv[1:]
    if '--' not in argv:
        sys.exit(__doc__)
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for x in ('name', 'commit', 'people', 'out'):
        a.add_argument('--' + x, required=True)
    a.add_argument('--env', action='append', default=[], metavar='KEY=VALUE')
    a.add_argument('--model', default='composer-2.5', help='the agent only types commands: the cheapest model of the plan')
    a.add_argument('--hours', type=float, default=2)
    a = argparse.Namespace(**vars(a.parse_args(argv[:argv.index('--')])), command=argv[argv.index('--') + 1:])
    if os.path.exists(a.out):
        sys.exit(a.out + ' is there already')
    if not re.fullmatch('[a-z0-9-]+', a.name):
        sys.exit('--name: small letters, digits and - only')
    if len(a.commit) != 40 or not git('branch', '-r', '--contains', a.commit, check=False).strip():
        sys.exit('the commit has to be a full sha that is on GitHub')
    here = git('branch', '--show-current').decode().strip()
    if git('status', '--porcelain').strip() or git('rev-parse', 'HEAD') != git('rev-parse', 'origin/' + here):
        sys.exit('commit and push this checkout first: the agent gets the branch as it is on GitHub')
    job = dict(name=a.name, branch='grok-rows-' + a.name, repo=REPO, commit=a.commit, people=a.people, command=a.command, env=dict(x.split('=', 1) for x in a.env))
    if fetched(job['branch']) is not None:
        sys.exit('the branch %s is there already: take another --name' % job['branch'])
    order(job)
    out = grok('cloud', 'send', '--model', a.model, '--format', 'json', '-m', TELL.format(name=a.name, hours=a.hours))
    agent = re.search(r'bc-[0-9A-Za-z-]+', out)
    say('sent: ' + (agent[0] if agent else out.strip()))
    t, files = time.time(), None
    while files is None and time.time() - t < a.hours * 3600 + 900:
        time.sleep(20)
        files = fetched(job['branch'])
    if files is None:
        sys.exit('no rows after %.1f hours; look with: grok cloud transcript --stdout %s' % ((time.time() - t) / 3600, agent and agent[0]))
    git('push', '-q', 'origin', '--delete', 'grok-job-' + a.name, check=False)      # done with; about.json has all of it
    bad = wrong(job, files)
    keep = a.out if not bad else a.out + '.refused'
    for f, name in (('rows.csv', keep), ('about.json', keep + '.about.json'), ('log.txt', keep + '.log')):
        if f in files:
            open(name, 'wb').write(files[f])
    facts = json.loads(files['about.json'])
    say('%s, %s processors, %s GB, %s workers; %s s; %s' % tuple(facts.get(k) for k in ('processor', 'processors', 'memory_gb', 'workers', 'seconds', 'versions')))
    if bad:
        sys.exit('REFUSED: ' + '; '.join(bad))
    say('%d rows in %s' % (len(list(csv.DictReader(files['rows.csv'].decode().splitlines()))), a.out))


if __name__ == '__main__':
    main()
