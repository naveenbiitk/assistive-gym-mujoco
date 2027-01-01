"""SmolVLA on the two-robot tasks (bib, blanket, towel): it sees two pictures and what the robots feel, nobody tells it where the person is.

    R="python tools/friction/friction.py cone=1,impratio=100 tools.compare.vla"; export ASSISTIVE_BODY=real MUJOCO_GL=egl
    $R record --out DIR --people 462000-462099 --workers 8            # the scripts' runs: pictures, senses, orders
    PY_WITH_LEROBOT -m tools.compare.vla train --out DIR --steps 20000
    PY_WITH_LEROBOT -m tools.compare.vla serve --out DIR --net DIR/net_20000 &       # answers on DIR/policy.sock
    $R test --out DIR --people 441000-441019 --workers 6 --rows rows.csv
    $R record --out DIR2 --sock DIR/policy.sock --people 462100-462159         # the model drives, the script says what it would have ordered; every run is kept
    PY_WITH_LEROBOT -m tools.compare.vla train --out DIR2 --net DIR/net_20000.pt --steps 10000        # goes on from there; put DIR's runs beside the new ones first
"""
import argparse
import csv
import io
import json
import multiprocessing as mp
import os
import time
from pathlib import Path

os.environ.setdefault('OMP_NUM_THREADS', '1')

import numpy as np                                                                                       # noqa: E402

SIZE, EVERY, CHUNK, AGAIN = 256, 2, 50, 10             # picture's side; a picture every so many steps; orders the model plans at once, and after how many it plans anew
SAYS = {'bib': 'Put the bib over the head of the person in the wheelchair and close it behind the neck.', 'blanket': 'Pull the blanket over the person in bed up to the chin.',
        'towel chest': "Lay the towel over the person's chest.", 'towel middle': "Lay the towel over the person's hips.", 'towel lower legs': "Lay the towel over the person's lower legs."}
# where the pictures are taken from: what it looks at, distance (m), direction and height (degrees)
VIEWS = {'bed': (((-0.15, -0.2, 0.8), 2.5, 90, -89), ((-0.15, -0.1, 0.85), 2.2, 35, -28)), 'chair': (((0.0, 0.0, 1.0), 1.3, 90, -25), ((0.0, 0.05, 1.1), 1.3, -90, -40))}


class Pictures:
    def __init__(self, scene):
        import mujoco
        self.d, self.r, self.cams = scene.sim.data, mujoco.Renderer(scene.sim.model, SIZE, SIZE), []
        sitting = hasattr(scene, 'view')
        for look, far, turn, up in VIEWS['chair' if sitting else 'bed']:
            c = mujoco.MjvCamera()
            c.lookat[:], c.distance, c.azimuth, c.elevation = look, far, turn, up
            self.cams.append(c)

    def take(self):
        out = []
        for c in self.cams:
            self.r.update_scene(self.d, c)
            out.append(self.r.render().copy())
        return out

    def close(self):
        self.r.close()


def jpeg(a):
    from PIL import Image
    b = io.BytesIO()
    Image.fromarray(a).save(b, 'JPEG', quality=90)
    return b.getvalue()


def senses(scene, act, n):
    """Only what the robots know of themselves: where the hands are, the pull on them, the last orders, the time."""
    if scene.forces is None:
        scene._feel()
    tips = np.array([b.tip() for b in scene.bases])
    return np.concatenate([(tips - [0.0, 0.0, 1.0]).ravel(), np.minimum([scene.forces.grip([scene.grips[i]]) for i in range(2)], 30.0) / 10, act, [n / 300]]).astype(np.float32)


def record_one(job):
    """One run, kept as one file: jpegs, senses and the script's orders. The script drives, with some noise, and only good runs are kept; or the model drives (``sock``), and every run is kept."""
    from tools.compare.two_hands import job_of, parts
    pair, person, out, noise, sock = job
    task, cond, t, run = parts(pair)
    model = Remote(sock, pair, 1000 * (person % 1000)) if sock else None
    rng, drift, S, Y, J, state = np.random.default_rng([403, person]), np.zeros(6), [], [], [], dict(act=np.r_[np.zeros(6), -1.0], held=0)

    def pilot(scene, order):
        s = state
        s.setdefault('pic', None)
        s['pic'] = s['pic'] or Pictures(scene)
        S.append(senses(scene, s['act'], len(S)))
        Y.append(order.astype(np.float32))
        if len(S) % EVERY == 1:
            J.extend(jpeg(p) for p in s['pic'].take())
        if model:
            model.pic = s['pic']
            got = model(scene, order)
            s['act'] = s['act'] if got is None else got
            return got
        s['held'] += order[6] > 0
        drift[:] = 0.9 * drift + noise * rng.normal(size=6)
        s['act'] = np.r_[np.clip(order[:6] + drift, -1, 1), 1.0 if s['held'] > 8 else -1.0]
        return s['act']
    if model:                                                            # the teacher knows the place exactly: a picture cannot show the 2 cm by which the script is told wrong
        t = dict(t, methods=dict(t['methods'], script=t['methods']['script, exact']))
    row = run.episode(*job_of(task, cond, t, person), pilot=pilot)
    if state.get('pic'):
        state['pic'].close()
    ok = False
    try:
        ok = bool(run.good({**dict.fromkeys(run.FIELDS, ''), **row}, force=10.0))
    except (ValueError, KeyError, TypeError):
        pass
    if model:
        model.c.close()
    if ok or model and len(S) > 20:                                      # from the script it learns only what ended well
        at = np.cumsum([0] + [len(j) for j in J])
        np.savez(Path(out, 'runs', '%s_%d.npz' % (pair.replace(' ', '-'), person)), pair=pair, S=np.array(S), Y=np.array(Y), at=at, J=np.frombuffer(b''.join(J), np.uint8))
    return dict(pair=pair, person=person, good=int(ok), steps=len(S), error=row.get('error', ''))


class Remote:
    """The model as a method: asks the server for the next orders every ``AGAIN`` steps."""

    def __init__(self, sock, pair, seed):
        from multiprocessing.connection import Client
        self.c, self.pair, self.seed, self.n, self.act, self.plan, self.pic = Client(sock, 'AF_UNIX'), pair, seed, 0, np.r_[np.zeros(6), -1.0], None, None

    def __call__(self, scene, order):
        self.pic = self.pic or Pictures(scene)
        if self.n >= 420:
            return None
        k = self.n % AGAIN
        if k == 0:
            self.c.send_bytes(json.dumps([self.pair, self.seed + self.n]).encode())
            self.c.send_bytes(senses(scene, self.act, self.n + 1).tobytes())
            for p in self.pic.take():
                self.c.send_bytes(p.tobytes())
            self.plan = np.frombuffer(self.c.recv_bytes(), np.float32).reshape(-1, 7)
        self.n += 1
        self.act = np.clip(self.plan[k], -1, 1).astype(float)
        return self.act


def test_one(job):
    from tools.compare.two_hands import job_of, parts
    pair, person, sock = job
    task, cond, t, run = parts(pair)
    m = Remote(sock, pair, 1000 * (person % 1000))
    row = run.episode(*job_of(task, cond, t, person), pilot=m)
    m.c.close()
    if m.pic:
        m.pic.close()
    try:
        ok = bool(run.good({**dict.fromkeys(run.FIELDS, ''), **row}, force=10.0))
    except (ValueError, KeyError, TypeError):
        ok = False
    return dict(pair=pair, person=person, good=int(ok), share=row.get(t['share'], ''), peak=row.get(t['force'], ''), steps=m.n, error=row.get('error', ''))


class Data:
    """All runs in memory: jpegs stay jpegs until they are used."""

    def __init__(self, out, keep_back=20, goes_on=False):
        """``goes_on``: the model learned from the linked runs before, so only new ones, one in ten, are kept back to check it."""
        self.runs, self.index, self.kept, new = [], [], [], 0
        for f in sorted(Path(out, 'runs').glob('*.npz')):
            z = np.load(f)
            r = dict(pair=str(z['pair']), S=z['S'], Y=z['Y'], at=z['at'], J=z['J'].tobytes())
            k = len(self.runs)
            self.runs.append(r)
            new += not f.is_symlink()
            back = (not f.is_symlink() and new % 10 == 7) if goes_on else k % keep_back == 7
            (self.kept if back else self.index).extend((k, i) for i in range(0, len(r['S']), EVERY))
        S, Y = np.concatenate([r['S'] for r in self.runs]), np.concatenate([r['Y'] for r in self.runs])
        self.norm = dict(s_mean=S.mean(0), s_std=np.maximum(S.std(0), 1e-2), y_mean=Y.mean(0), y_std=np.maximum(Y.std(0), 5e-2))

    def one(self, ki):
        from PIL import Image
        r, i, n = self.runs[ki[0]], ki[1], self.norm
        p = [np.asarray(Image.open(io.BytesIO(r['J'][r['at'][2 * (i // EVERY) + v]:r['at'][2 * (i // EVERY) + v + 1]]))) for v in range(2)]
        y = r['Y'][np.minimum(np.arange(i, i + CHUNK), len(r['Y']) - 1)]        # after the end: the last order, let go
        return np.stack(p), (r['S'][i] - n['s_mean']) / n['s_std'], (y - n['y_mean']) / n['y_std'], r['pair']


def model_of(path):
    import torch
    from lerobot.configs.types import FeatureType, PolicyFeature
    from lerobot.policies.smolvla.modeling_smolvla import SmolVLAPolicy
    os.environ.setdefault('HF_HUB_OFFLINE', '1')
    m = SmolVLAPolicy.from_pretrained('lerobot/smolvla_base')
    m.config.input_features = {'observation.state': PolicyFeature(FeatureType.STATE, (16,)), **{'observation.images.camera%d' % (v + 1): PolicyFeature(FeatureType.VISUAL, (3, SIZE, SIZE)) for v in range(2)}}
    m.config.output_features = {'action': PolicyFeature(FeatureType.ACTION, (7,))}
    if path:
        m.load_state_dict(torch.load(path, map_location='cpu', weights_only=True), strict=False)
    return m.to('cuda')


def words(m):
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(m.config.vlm_model_name, local_files_only=True)
    t = tok([SAYS[p] + '\n' for p in SAYS], padding='max_length', max_length=m.config.tokenizer_max_length, truncation=True, return_tensors='pt')
    return list(SAYS), t['input_ids'].to('cuda'), t['attention_mask'].bool().to('cuda')


def batch_of(torch, pictures, states, which, tokens, masks):
    p = torch.as_tensor(np.ascontiguousarray(pictures)).to('cuda', non_blocking=True).permute(0, 1, 4, 2, 3).float() / 255
    return {'observation.images.camera1': p[:, 0], 'observation.images.camera2': p[:, 1], 'observation.state': torch.as_tensor(states, device='cuda').float(),
            'observation.language.tokens': tokens[which], 'observation.language.attention_mask': masks[which]}


def train(a):
    import torch
    from concurrent.futures import ThreadPoolExecutor
    torch.manual_seed(0)
    data, m, t0 = Data(a.out, goes_on=bool(a.net)), model_of(a.net), time.time()
    names, tokens, masks = words(m)
    if a.net:                                                             # the model goes on with the scales it knows
        data.norm = dict(np.load(Path(a.net).parent / 'norm.npz'))
    np.savez(Path(a.out, 'norm.npz'), **data.norm)
    learn = [p for p in m.parameters() if p.requires_grad]
    print('%d runs, %d moments, %d kept back, %.0f million numbers learn' % (len(data.runs), len(data.index), len(data.kept), sum(p.numel() for p in learn) / 1e6), flush=True)
    opt = torch.optim.AdamW(learn, lr=1e-4, betas=(0.9, 0.95), weight_decay=1e-6)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda k: min(1.0, (k + 1) / 500) * (0.03 + 0.485 * (1 + np.cos(np.pi * min(1.0, k / a.steps)))))
    by, rng = {n: [i for i in data.index if data.runs[i[0]]['pair'] == n] for n in names}, np.random.default_rng(0)
    names_in = [n for n in names if by[n]]

    def get(pool, items):
        P, S, Y, N = zip(*pool.map(data.one, items))
        return batch_of(torch, np.stack(P), np.stack(S), torch.tensor([names.index(n) for n in N], device='cuda'), tokens, masks) | dict(action=torch.as_tensor(np.stack(Y), device='cuda').float())
    draw = lambda: [by[n][rng.integers(len(by[n]))] for n in rng.choice(names_in, a.batch)]              # noqa: E731  every task the same share
    kept = [data.kept[k] for k in np.linspace(0, len(data.kept) - 1, min(len(data.kept), 512 if a.net else 128)).astype(int)] if data.kept else []

    def check(pool):
        """Mean error of the first second of the plans on runs it never learned from, in the orders' own units, and how often it is right about letting go."""
        m.eval()
        err, right = [], []
        with torch.no_grad(), torch.autocast('cuda', torch.bfloat16):
            for i in range(0, len(kept), 16):
                b = get(pool, kept[i:i + 16])
                y = b.pop('action').cpu().numpy() * data.norm['y_std'] + data.norm['y_mean']
                got = m.predict_action_chunk(b).float().cpu().numpy()[:, :, :7] * data.norm['y_std'] + data.norm['y_mean']
                err.append(np.abs(got[:, :AGAIN, :6] - y[:, :AGAIN, :6]).mean())
                right.append(((got[:, :AGAIN, 6] > 0) == (y[:, :AGAIN, 6] > 0)).mean())
        m.train()
        return float(np.mean(err)), float(np.mean(right))
    with ThreadPoolExecutor(4) as pool, ThreadPoolExecutor(1) as ahead:
        if a.net and kept:                                                # what the old model does on the new runs, to compare with
            e, r = check(pool)
            row = dict(step=0, kept_back_error=round(e, 4), let_go_right=round(r, 4))
            print(json.dumps(row), flush=True)
            with open(Path(a.out, 'progress.jsonl'), 'a') as f:
                f.write(json.dumps(row) + '\n')
        m.train()
        nxt, seen = ahead.submit(get, pool, draw()), []
        for k in range(1, a.steps + 1):
            b, nxt = nxt.result(), ahead.submit(get, pool, draw())
            with torch.autocast('cuda', torch.bfloat16):
                loss, _ = m.forward(b)
            opt.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(learn, 10)
            opt.step()
            sched.step()
            seen.append(float(loss.detach()))
            if k % a.log == 0 or k == a.steps:
                e, r = check(pool) if kept else (0, 0)
                row = dict(step=k, loss=round(float(np.mean(seen)), 4), kept_back_error=round(e, 4), let_go_right=round(r, 4), hours=round((time.time() - t0) / 3600, 2), gb=round(torch.cuda.max_memory_allocated() / 1e9, 1))
                seen = []
                print(json.dumps(row), flush=True)
                with open(Path(a.out, 'progress.jsonl'), 'a') as f:
                    f.write(json.dumps(row) + '\n')
            if k % a.save == 0 or k == a.steps:
                wanted = {n for n, p in m.named_parameters() if p.requires_grad}
                torch.save({n: v for n, v in m.state_dict().items() if n in wanted}, Path(a.out, 'net_%d.pt' % k))


def serve(a):
    import torch
    from multiprocessing.connection import Listener
    from threading import Lock, Thread
    m, norm, lock = model_of(a.net).eval(), dict(np.load(Path(a.out, 'norm.npz'))), Lock()
    names, tokens, masks = words(m)
    sock = str(Path(a.out, 'policy.sock'))
    if os.path.exists(sock):
        os.remove(sock)

    def talk(c):
        try:
            while True:
                pair, seed = json.loads(c.recv_bytes())
                s = (np.frombuffer(c.recv_bytes(), np.float32) - norm['s_mean']) / norm['s_std']
                p = np.stack([np.frombuffer(c.recv_bytes(), np.uint8).reshape(SIZE, SIZE, 3) for _ in range(2)])[None]
                with lock, torch.no_grad(), torch.autocast('cuda', torch.bfloat16):
                    g = torch.Generator('cuda').manual_seed(seed)
                    noise = torch.randn((1, m.config.chunk_size, m.config.max_action_dim), generator=g, device='cuda')
                    y = m.predict_action_chunk(batch_of(torch, p, s[None], torch.tensor([names.index(pair)], device='cuda'), tokens, masks), noise=noise)
                c.send_bytes((y[0, :, :7].float().cpu().numpy() * norm['y_std'] + norm['y_mean']).astype(np.float32).tobytes())
        except EOFError:
            pass
    with Listener(sock, 'AF_UNIX', backlog=32) as who:
        print('ready', flush=True)
        while True:
            Thread(target=talk, args=(who.accept(),), daemon=True).start()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('what', choices=('record', 'train', 'serve', 'test'))
    p.add_argument('--out', required=True)
    p.add_argument('--people')
    p.add_argument('--tasks', default=';'.join(SAYS))
    p.add_argument('--workers', type=int, default=8)
    p.add_argument('--net')
    p.add_argument('--sock', help='record: the server of a model that drives')
    p.add_argument('--steps', type=int, default=20000)
    p.add_argument('--batch', type=int, default=16)
    p.add_argument('--log', type=int, default=500)
    p.add_argument('--save', type=int, default=5000)
    p.add_argument('--rows')
    a = p.parse_args()
    if a.what in ('train', 'serve'):
        return globals()[a.what](a)
    lo, hi = map(int, a.people.split('-'))
    from tools.compare.run import LOCKED
    assert not {*range(lo, hi + 1)} & LOCKED, 'these people are locked for the final test'
    tasks, Path_ = a.tasks.split(';'), Path(a.out, 'runs')
    Path_.mkdir(parents=True, exist_ok=True)
    with mp.get_context('spawn').Pool(a.workers, maxtasksperchild=10) as pool:
        if a.what == 'record':
            rows = list(pool.imap_unordered(record_one, [(t, p, a.out, 0.05 if p % 2 and not a.sock else 0.0, a.sock) for p in range(lo, hi + 1) for t in tasks]))
        else:
            rows = list(pool.imap_unordered(test_one, [(t, p, str(Path(a.out, 'policy.sock'))) for p in range(lo, hi + 1) for t in tasks]))
    with open(a.rows or Path(a.out, 'recorded.csv'), 'a', newline='') as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for t in tasks:
        r = [r for r in rows if r['pair'] == t]
        print('%-17s good %3.0f %% (%d of %d), stopped with an error %d' % (t, 100 * np.mean([x['good'] for x in r]), sum(x['good'] for x in r), len(r), sum(bool(x['error']) for x in r)), flush=True)


if __name__ == '__main__':
    main()
