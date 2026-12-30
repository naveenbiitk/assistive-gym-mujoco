"""Card 483/478: bounded real-body cloth replay and portable Warp throughput preflight.

Execute from a checkout of the benchmark scenes, not from a substitute mini-scene.
Only the two fixed development seeds 441003/441004 may be used here.
"""
import argparse
import collections
import json
import multiprocessing as mp
import os
import platform
import time
from pathlib import Path

os.environ["ASSISTIVE_BODY"] = "real"
os.environ["ASSISTIVE_FRICTION"] = "true"
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np
import mujoco

SEEDS = {"blanket": 441003, "towel": 441004}
STATE = mujoco.mjtState.mjSTATE_INTEGRATION
FD = int(mujoco.mjtConstraint.mjCNSTR_FRICTION_DOF)
CAPACITY = dict(nconmax=1024, njmax=3000, njmax_nnz=200000)


def snapshot(m, d):
    out = np.empty(mujoco.mj_stateSize(m, STATE))
    mujoco.mj_getState(m, d, out, STATE)
    return out


def data_at(m, state):
    d = mujoco.MjData(m)
    mujoco.mj_setState(m, d, state, STATE)
    # Warp conversion also consumes derived fields. Refresh them, then restore
    # the original integrated state (including warmstart, ctrl and equality).
    mujoco.mj_forward(m, d)
    mujoco.mj_setState(m, d, state, STATE)
    return d


def servo_arrays(sim):
    m = sim.model
    act = np.flatnonzero(sim._servo_on)
    joints = m.actuator_trnid[act, 0]
    dof, qadr = m.jnt_dofadr[joints], m.jnt_qposadr[joints]
    slot = np.full(m.nv, -1, np.int32)
    slot[dof] = np.arange(len(act), dtype=np.int32)
    return tuple(np.asarray(x, dtype=np.int32) for x in (slot, act, qadr, dof)) + (
        sim.servo_rate[act].copy(),)


def native_step(m, d, serv):
    slot, act, qadr, dof, rate = serv
    mujoco.mj_step1(m, d)
    rows = np.flatnonzero(d.efc_type[:d.nefc] == FD)
    k = slot[d.efc_id[rows]]
    keep = k >= 0
    rows, k = rows[keep], k[keep]
    d.efc_aref[rows] = (rate[k].astype(float) * (d.ctrl[act[k]] - d.qpos[qadr[k]]) - d.qvel[dof[k]]) / m.opt.timestep
    mujoco.mj_step2(m, d)


def native_contacts(m, d, human):
    c = d.contact
    rows = []
    for i in range(d.ncon):
        geo, flex = tuple(c.geom[i]), tuple(c.flex[i])
        if max(flex) < 0 or max(geo) not in human or c.efc_address[i] < 0:
            continue
        f = np.zeros(6)
        mujoco.mj_contactForce(m, d, i, f)
        # The canonical task's Forces.cloth uses the sum of the vector
        # magnitudes including tangential forces, not the normal sum.
        rows.append((tuple(map(int, (*geo, *flex, *c.elem[i], *c.vert[i]))),
                     np.array(c.pos[i]), np.array(c.frame[i][:3]), float(np.linalg.norm(f[:3]))))
    return rows


def duplicate_pairs(rows, strict=True):
    # Same full contact identity AND spatially coincident point/normal.
    # Distinct elements touching the same foot are NOT duplicates.
    candidates = collections.defaultdict(list)
    for i, (key, pos, normal, force) in enumerate(rows):
        candidates[key if strict else key[:4]].append((i, pos, normal, force))
    return [(i, j) for group in candidates.values()
            for z, (i, p, n, _) in enumerate(group)
            for j, pp, nn, _ in group[z + 1:]
            if np.linalg.norm(p-pp) <= 1e-6 and np.linalg.norm(n-nn) <= 1e-5]


def capture(task, window):
    if task == "blanket":
        from tools.blanket_cover.scene import Cover, Way
        from tools.blanket_cover.run import way_of
        scene = Cover(SEEDS[task], Way(**way_of("real")))
    else:
        from tools.towel.scene import Lay, Way
        from tools.towel.run import way_of
        w = way_of("ours")
        w["length"] = w.pop("lengths", {}).get("lower legs", w.get("length", Way.length))
        scene = Lay(SEEDS[task], "lower legs", Way(**w))
    sim, m, d = scene.sim, scene.sim.model, scene.sim.data
    assert m.nflex > 0 and m.opt.cone == mujoco.mjtCone.mjCONE_ELLIPTIC and m.opt.impratio == 100
    if sim._clamp is not None or sim.substep_hooks:
        raise RuntimeError("replay cannot bypass custom post-step state changes")
    if m.nmocap:
        raise RuntimeError("replay does not implement changing mocap targets")
    serv = servo_arrays(sim)
    human = set(map(int, scene.human.geoms))
    initial_model = (m.eq_data.copy(), m.body_pos.copy(), m.body_quat.copy())
    original = sim.physics_step
    saved = []
    controls, equalities = [], []
    contact_start = None
    count = 0

    def record():
        nonlocal count, contact_start
        state = snapshot(m, d)
        ctrl, eq = d.ctrl.copy(), d.eq_active.copy()
        original()
        contacts = native_contacts(m, d, human)
        f = sum(x[3] for x in contacts)
        if count == 0 or (f > .5 and (contact_start is None or count % 200 == 0)):
            saved.append((count, state, ctrl, eq, d.qpos.copy(), f))
        if f > .5 and contact_start is None:
            contact_start = (count, state)
        if contact_start is not None and len(controls) < window:
            controls.append(ctrl)
            equalities.append(eq)
        count += 1
    sim.physics_step = record
    metrics = scene.run()
    sim.physics_step = original
    if not all(np.array_equal(a, b) for a,b in zip(initial_model,(m.eq_data,m.body_pos,m.body_quat))):
        raise RuntimeError("model changed during run: cannot replay fixed model")
    if contact_start is None or len(controls) != window:
        raise RuntimeError("not enough actual cloth-human-contact trajectory to replay")
    return m, human, serv, metrics, count, saved, contact_start, np.array(controls), np.array(equalities)


def warp_setup(cache, device):
    import warp as wp
    import mujoco_warp as mjw
    wp.config.kernel_cache_dir = str(cache)
    wp.init()
    if device == "cuda":
        devices = [x for x in wp.get_devices() if x.is_cuda]
        if not devices:
            raise RuntimeError("No CUDA device: GPU timing not attempted")
        selected = devices[0]
    else:
        selected = wp.get_device("cpu")
    wp.set_device(selected)

    @wp.kernel
    def reference(rows_type:wp.array2d(dtype=wp.int32), ids:wp.array2d(dtype=wp.int32),
                  nefc:wp.array(dtype=wp.int32), slot:wp.array(dtype=wp.int32),
                  act:wp.array(dtype=wp.int32), qadr:wp.array(dtype=wp.int32),
                  dof:wp.array(dtype=wp.int32), rate:wp.array(dtype=wp.float32),
                  qpos:wp.array2d(dtype=wp.float32), qvel:wp.array2d(dtype=wp.float32),
                  ctrl:wp.array2d(dtype=wp.float32), dt:float,
                  aref:wp.array2d(dtype=wp.float32)):
        w,r = wp.tid()
        if r < nefc[w] and rows_type[w,r] == 1:
            j = ids[w,r]
            if j >= 0 and j < slot.shape[0]:
                k = slot[j]
                if k >= 0:
                    aref[w,r] = (rate[k]*(ctrl[w,act[k]]-qpos[w,qadr[k]])-qvel[w,dof[k]])/dt

    @wp.kernel
    def controls_at(i:int, nu:int, neq:int, u:wp.array2d(dtype=wp.float32),
                    e:wp.array2d(dtype=wp.bool), ctrl:wp.array2d(dtype=wp.float32),
                    active:wp.array2d(dtype=wp.bool)):
        w,j = wp.tid()
        if j < nu:
            ctrl[w,j] = u[i,j]
        if j < neq:
            active[w,j] = e[i,j]

    @wp.kernel
    def guard(overflow:wp.array(dtype=wp.int32), nefc:wp.array(dtype=wp.int32),
              nacon:wp.array(dtype=wp.int32), ncmax:int, njmax:int,
              flags:wp.array(dtype=wp.int32), largest:wp.array(dtype=wp.int32)):
        w = wp.tid()
        if overflow[w] != 0 or nefc[w] > njmax or nacon[0] > ncmax:
            flags[w] = 1
        wp.atomic_max(largest, 0, nefc[w])
        if w == 0:
            wp.atomic_max(largest, 1, nacon[0])

    return wp,mjw,selected,reference,controls_at,guard


def advance(wp, mjw, kernel, wm, wd, servdev, dt):
    mjw.step1(wm, wd)
    wp.launch(kernel, dim=(wd.nworld,wd.njmax),
              inputs=[wd.efc.type,wd.efc.id,wd.nefc,*servdev,wd.qpos,wd.qvel,wd.ctrl,dt],outputs=[wd.efc.aref])
    mjw.step2(wm, wd)


def warp_contacts(wp,mjw,wm,wd,human):
    n = int(wd.nacon.numpy()[0])
    if n > wd.naconmax or np.any(wd.overflow.numpy()):
        raise RuntimeError("Warp data overflow")
    if n == 0:
        return []
    ids = wp.array(np.arange(n,dtype=np.int32),dtype=wp.int32)
    force = wp.zeros(n,dtype=wp.spatial_vector)
    mjw.contact_force(wm,wd,ids,False,force)
    f = force.numpy()
    c = wd.contact
    geo,flex,elem,vert = [x.numpy()[:n] for x in (c.geom,c.flex,c.elem,c.vert)]
    pos,normal = c.pos.numpy()[:n],c.frame.numpy()[:n,0,:]
    adr = c.efc_address.numpy()[:n,0]
    return [(tuple(map(int,(*geo[i],*flex[i],*elem[i],*vert[i]))),pos[i],normal[i],float(np.linalg.norm(f[i,:3])))
            for i in range(n) if max(flex[i])>=0 and max(geo[i]) in human and adr[i]>=0]


def cloth_qadrs(m):
    b = m.flex_vertbodyid
    if not np.all(m.body_dofnum[b]==3):
        raise RuntimeError("expected three slide joints for each cloth vertex")
    return m.jnt_qposadr[m.body_jntadr[b]][:,None]+np.arange(3)


def parity(args):
    wp,mjw,device,ref,_,_=warp_setup(args.cache,"cpu")
    m,human,serv,metrics,count,saved,start,u,e=capture(args.task,args.steps)
    wm=mjw.put_model(m)
    sdev=[wp.array(x.astype(np.float32) if x.dtype.kind=='f' else x) for x in serv]
    v=cloth_qadrs(m)
    rows=[]
    for index,state,ctrl,eq,original_q,original_force in saved:
        d=data_at(m,state)
        wd=mjw.put_data(m,d,nworld=1,**CAPACITY)
        native_step(m,d,serv)
        advance(wp,mjw,ref,wm,wd,sdev,m.opt.timestep)
        nc,wc=native_contacts(m,d,human),warp_contacts(wp,mjw,wm,wd,human)
        fn,fw=sum(x[3] for x in nc),sum(x[3] for x in wc)
        q=wd.qpos.numpy()[0]
        if not np.allclose(d.qpos, original_q, rtol=0, atol=1e-9) or not np.isclose(fn,original_force,rtol=0,atol=1e-6):
            raise RuntimeError(f'native replay does not reproduce original step {index}')
        rows.append(dict(step=index, native_contacts=len(nc),warp_contacts=len(wc),
                         native_n=fn,warp_n=fw,abs_force_error_n=abs(fn-fw),
                         native_coincident_duplicates=len(duplicate_pairs(nc)),warp_coincident_duplicates=len(duplicate_pairs(wc)),
                         native_coincident_geom_pairs=len(duplicate_pairs(nc,False)),warp_coincident_geom_pairs=len(duplicate_pairs(wc,False)),
                         native_duplicate_keys=[list(nc[i][0]) for i,j in duplicate_pairs(nc)],
                         warp_duplicate_keys=[list(wc[i][0]) for i,j in duplicate_pairs(wc)],
                         vertex_rms_mm=1000*float(np.sqrt(np.mean(np.sum((d.qpos[v]-q[v])**2,axis=1)))),
                         gate10_agree=bool((fn<=10)==(fw<=10)),gate15_agree=bool((fn<=15)==(fw<=15)),
                         constraints_native=int(d.nefc),constraints_warp=int(wd.nefc.numpy()[0])))
        print("checkpoint",rows[-1],flush=True)
    # Continuous bounded trajectory with fixed native-recorded controls.
    d=data_at(m,start[1]);wd=mjw.put_data(m,d,nworld=1,**CAPACITY)
    trail=[]
    for i,(ctrl,eq) in enumerate(zip(u,e)):
        d.ctrl[:],d.eq_active[:]=ctrl,eq
        wd.ctrl.assign(ctrl[None,:].astype(np.float32));wd.eq_active.assign(eq[None,:].astype(bool))
        native_step(m,d,serv);advance(wp,mjw,ref,wm,wd,sdev,m.opt.timestep)
        nc,wc=native_contacts(m,d,human),warp_contacts(wp,mjw,wm,wd,human)
        q=wd.qpos.numpy()[0]
        if not np.isfinite(q).all() or not np.isfinite(d.qpos).all():
            raise RuntimeError("nonfinite continuous replay")
        fn,fw=sum(x[3] for x in nc),sum(x[3] for x in wc)
        trail.append(dict(step=start[0]+i,native_n=fn,warp_n=fw,native_contacts=len(nc),warp_contacts=len(wc),
                          vertex_rms_mm=1000*float(np.sqrt(np.mean(np.sum((d.qpos[v]-q[v])**2,axis=1)))),
                          gate10_agree=bool((fn<=10)==(fw<=10)),gate15_agree=bool((fn<=15)==(fw<=15)),
                          native_coincident_duplicates=len(duplicate_pairs(nc)),warp_coincident_duplicates=len(duplicate_pairs(wc)),
                          native_coincident_geom_pairs=len(duplicate_pairs(nc,False)),warp_coincident_geom_pairs=len(duplicate_pairs(wc,False))))
    return dict(mode="cpu_parity",native_task=metrics,native_steps=count,
                snapshot_count=len(rows),first_contact_step=start[0],rows=rows,continuous=trail,
                warp_version=mjw.__version__ if hasattr(mjw,'__version__') else "4.2.0",
                warp_lang_version=wp.__version__,device=str(device))


def step_native_window(m, d, serv,u,e):
    for ctrl,eq in zip(u,e):
        d.ctrl[:],d.eq_active[:]=ctrl,eq
        native_step(m,d,serv)
    if not np.isfinite(d.qpos).all():
        raise RuntimeError("nonfinite native replay")


def cpu_worker(m,state,serv,u,e,repeats,barrier,queue):
    try:
        d=data_at(m,state);step_native_window(m,d,serv,u,e)
        stages=[]
        for _ in range(repeats):
            d=data_at(m,state);barrier.wait(timeout=120)
            t=time.perf_counter();step_native_window(m,d,serv,u,e);end=time.perf_counter()
            stages.append((t,end))
        queue.put(("ok",stages))
    except BaseException as exc:
        barrier.abort();queue.put(("error",repr(exc)))


def cpu_bench(args):
    m,human,serv,metrics,count,_,start,u,e=capture(args.task,args.steps)
    # Linux process workers use independent MjData objects, no shared simulation.
    ctx=mp.get_context("fork");barrier=ctx.Barrier(args.workers);queue=ctx.Queue()
    workers=[ctx.Process(target=cpu_worker,args=(m,start[1],serv,u,e,args.repeats,barrier,queue)) for _ in range(args.workers)]
    for p in workers:p.start()
    try:
        results=[queue.get(timeout=180) for p in workers]
        if any(r[0]!="ok" for r in results):
            raise RuntimeError(str(results))
        durations=[max(r[1][i][1] for r in results)-min(r[1][i][0] for r in results) for i in range(args.repeats)]
    finally:
        for p in workers:
            if p.is_alive():p.join(timeout=5)
            if p.is_alive():p.terminate()
            p.join()
    return dict(mode="cpu_native_throughput",native_task=metrics,first_contact_step=start[0],
                workers=args.workers,durations_s=durations,aggregate_steps_per_s=[args.workers*args.steps/x for x in durations])


def gpu_bench(args):
    wp,mjw,device,ref,controls_at,guard=warp_setup(args.cache,"cuda")
    m,human,serv,metrics,count,_,start,u,e=capture(args.task,args.steps)
    wm=mjw.put_model(m);sd=[wp.array(x.astype(np.float32) if x.dtype.kind=='f' else x) for x in serv]
    udev=wp.array(u.astype(np.float32));edev=wp.array(e.astype(bool))
    results=[]
    for b in args.batches:
        # Conservative lower-level scratch estimate, plus measured available
        # memory. Not a guarantee: catch OOM; never silently reduce capacity.
        estimated=b*(CAPACITY["njmax"]*m.nv*8+CAPACITY["njmax_nnz"]*12+CAPACITY["nconmax"]*500+4_000_000)
        free_before=int(device.free_memory)
        if estimated>0.7*free_before:
            results.append(dict(batch=b,status="skipped_memory_estimate",estimated_bytes=estimated,free_before=free_before));continue
        def allocate():
            return mjw.put_data(m,data_at(m,start[1]),nworld=b,**CAPACITY)
        def run(wd,n):
            flags=wp.zeros(b,dtype=wp.int32);largest=wp.zeros(2,dtype=wp.int32)
            wp.synchronize_device(device)
            t=time.perf_counter()
            for i in range(n):
                wp.launch(controls_at,dim=(b,max(m.nu,m.neq)),inputs=[i,m.nu,m.neq,udev,edev],outputs=[wd.ctrl,wd.eq_active])
                advance(wp,mjw,ref,wm,wd,sd,m.opt.timestep)
                wp.launch(guard,dim=b,inputs=[wd.overflow,wd.nefc,wd.nacon,wd.naconmax,wd.njmax],outputs=[flags,largest])
            wp.synchronize_device(device);elapsed=time.perf_counter()-t
            if np.any(flags.numpy()) or not np.isfinite(wd.qpos.numpy()).all():
                raise RuntimeError("overflow or nonfinite; invalid throughput")
            return elapsed,largest.numpy().tolist()
        try:
            warm=allocate();warm_s,_=run(warm, min(args.steps,8));del warm
            times=[];caps=[]
            for _ in range(args.repeats):
                wd=allocate();dt,cap=run(wd,args.steps);times.append(dt);caps.append(cap);del wd
            results.append(dict(batch=b,status="measured",warmup_s=warm_s,durations_s=times,aggregate_steps_per_s=[b*args.steps/x for x in times],
                                peak_constraints_and_contacts=caps,free_before=free_before,free_after=int(device.free_memory)))
        except Exception as exc:
            results.append(dict(batch=b,status="failed",error=repr(exc),free_before=free_before));break
    return dict(mode="cuda_physics_replay_throughput",device=str(device),device_name=device.name,warp_version=wp.__version__,
                native_task=metrics,first_contact_step=start[0],results=results)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--task",choices=list(SEEDS),default="blanket")
    p.add_argument("--mode",choices=["parity","cpu-throughput","cuda-throughput"],default="parity")
    p.add_argument("--steps",type=int,default=64)
    p.add_argument("--workers",type=int,default=12)
    p.add_argument("--batches",type=int,nargs="+",default=[64,256,1024])
    p.add_argument("--repeats",type=int,default=3)
    p.add_argument("--cache",type=Path,default=Path("/tmp/assistive-warp-cache"))
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    if args.steps<1 or args.workers<1 or args.repeats<1 or any(b<1 for b in args.batches):
        p.error("positive steps, workers, repeats, batches required")
    f={"parity":parity,"cpu-throughput":cpu_bench,"cuda-throughput":gpu_bench}[args.mode]
    out=f(args)
    out.update(task=args.task,seed=SEEDS[args.task],steps=args.steps,python=platform.python_version(),
               mujoco=mujoco.__version__,capacities=CAPACITY,friction="elliptic/impratio100",body="real",
               scene_branch="card-448-ppo-three-trainings",scene_commit="1bdcd4410caabf19a4df23b07330a6bb7655b836")
    args.out.write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps(out,indent=2))


if __name__=="__main__":
    main()
