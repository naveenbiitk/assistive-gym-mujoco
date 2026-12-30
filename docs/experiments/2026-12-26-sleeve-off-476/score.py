"""Strict scorer: 40 rows, matched starts, all native force/ring histories audited."""
from collections import Counter
import argparse
import json
import math
from pathlib import Path
from statistics import median,mean

PEOPLE=(421004,421006,421007,421008,421009,421010,421011,421012,421013,421014)
METHODS=("native_script","bounded_teacher","fixed_path","no_motion")


def close(a,b):return math.isclose(a,b,abs_tol=1e-9,rel_tol=1e-10)


def validate(r):
    if r["error"]:
        if any(r[k] for k in ("good_native10","good_native15","good_retained10","good_retained15")):
            raise ValueError("error counted as success")
        return False
    if not r["match_start"]:raise ValueError("uncaught start mismatch")
    end,fin=r["endpoint"],r["final"]
    F,R=r["force_history_peak_per_tick_n"],r["ring_history"]
    n=end["off_steps"]
    assert len(F)==len(R)==fin["off_steps"]==n+10 and n>0
    assert r["retention_rings"]==R[n:] and len(R[n:])==10
    assert end["rings_left"]==R[n-1] and fin["rings_left"]==R[-1]
    for i,k in enumerate(("off_n","off_cloth_n","off_robot_n")):
        assert close(end[k],max(f[i] for f in F[:n])) and close(fin[k],max(f[i] for f in F))
    assert r["settled_off"]==(end["rings_left"]==0 and not any(R[n:]))
    for cap in (10,15):
        assert r[f"good_native{cap}"]==(r["eligible_start"] and end["rings_left"]==0 and end["off_n"]<=cap)
        assert r[f"good_retained{cap}"]==(r["eligible_start"] and r["settled_off"] and fin["off_n"]<=cap)
    if r["method"]!="native_script":
        commands=r["commands"]
        assert len(commands)==r["active_decisions"]+1<=60
        assert n==(len(commands)-1)*10
        for k,c in enumerate(commands):
            a=c["action"]
            delta=a["delta_cm"]
            assert c["decision"]==k and close(c["seconds"],1.) and math.hypot(*delta)<=6.+1e-9
            assert close(c["commanded_delta_cm"],math.hypot(*delta))
            assert all(close(y-x,v/100) for x,y,v in zip(c["initial_tip_xyz_m"],c["target_xyz_m"],delta))
            assert a["fingers"] in ("open","closed")
            if r["method"]=="no_motion": assert a=={"delta_cm":[0.,0.,0.],"fingers":"open"}
        assert commands[-1]["action"]=={"delta_cm":[0.,0.,0.],"fingers":"open"}
    return True


def score(rows):
    keys=[(r["method"],r["person"]) for r in rows]
    expected={(m,s) for m in METHODS for s in PEOPLE}
    count=Counter(keys)
    if set(count)!=expected or any(v!=1 for v in count.values()):
        raise ValueError("partial, duplicate or wrong predeclared cohort")
    for r in rows: validate(r)
    by={m:sorted((r for r in rows if r["method"]==m),key=lambda r:r["person"]) for m in METHODS}
    matching=all(len({r["start_digest"] for r in rows if r["person"]==s and "start_digest" in r})==1
                 and all(r["match_start"] for r in rows if r["person"]==s) for s in PEOPLE)
    def stats(rr):
        valid=[r for r in rr if not r["error"]]
        def p(which,cap):return sum(r[f"good_{which}{cap}"] for r in rr)
        F=[r["final"]["off_n"] for r in valid]
        commands=[c for r in valid for c in r.get("commands",[])]
        failed=[]
        for r in rr:
            if r["good_retained10"]:continue
            reasons=[]
            if r["error"]:reasons.append("error: "+r["error"])
            else:
                if not r["eligible_start"]:reasons.append("invalid start")
                if r["endpoint"]["rings_left"]:reasons.append("rings left at endpoint")
                if any(r["retention_rings"]):reasons.append("rings remained/reentered during hold")
                if r["final"]["off_n"]>10:reasons.append("over 10N")
            events=[c["grip_event"] for c in r.get("commands",[]) if c["grip_event"]["type"]=="close"]
            failed.append(dict(person=r["person"],reasons=reasons,stop_reason=r.get("stop_reason"),
                               acquired=sum(bool(e["acquired"]) for e in events),close_attempts=len(events),
                               min_close_distance_m=min((e["distance_m"] for e in events),default=None)))
        return dict(n=len(rr),valid=len(valid),starts=sum(r["eligible_start"] for r in rr),
            good_native10=p("native",10),good_native15=p("native",15),
            good_retained10=p("retained",10),good_retained15=p("retained",15),
            endpoint_off=sum(r["endpoint"]["rings_left"]==0 for r in valid),retained_off=sum(r["settled_off"] for r in valid),
            over10_endpoint=sum(r["endpoint"]["off_n"]>10 for r in valid),over10_full=sum(v>10 for v in F),over15_full=sum(v>15 for v in F),
            median_full_force_n=median(F) if F else None,max_full_force_n=max(F,default=None),
            max_cloth_force_n=max((r["final"]["off_cloth_n"] for r in valid),default=None),
            max_robot_force_n=max((r["final"]["off_robot_n"] for r in valid),default=None),
            mean_final_rings=mean(r["final"]["rings_left"] for r in valid) if valid else None,
            median_native_steps=median(r["endpoint"]["off_steps"] for r in valid) if valid else None,
            max_commanded_delta_cm=max((c["commanded_delta_cm"] for c in commands),default=None),
            max_actual_travel_m=max((c.get("actual_max_travel_m",0.) for c in commands),default=None),
            acquired_runs=sum(any(c["grip_event"].get("acquired",False) for c in r.get("commands",[])) for r in valid),
            budget_hits=sum(bool(r.get("budget_reached")) for r in rr),failed=failed,
            errors=sum(bool(r["error"]) for r in rr))
    S={m:stats(rr) for m,rr in by.items()}
    def paired(a,b):
        A=[r["good_retained10"] for r in by[a]];B=[r["good_retained10"] for r in by[b]]
        return dict(a_only=sum(x and not y for x,y in zip(A,B)),b_only=sum(y and not x for x,y in zip(A,B)),
                    both=sum(x and y for x,y in zip(A,B)),neither=sum(not x and not y for x,y in zip(A,B)))
    return dict(rows=len(rows),people=list(PEOPLE),matched_start_fingerprints=matching,metrics=S,
                bridge_vs_native=paired("bounded_teacher","native_script"),bridge_vs_fixed=paired("bounded_teacher","fixed_path"),
                gate_pass=bool(matching and S["bounded_teacher"]["valid"]==10 and S["bounded_teacher"]["good_retained10"]>=8),
                independent_models=0)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("rows",type=Path);p.add_argument("--out",type=Path)
    a=p.parse_args()
    s=json.dumps(score([json.loads(l) for l in a.rows.read_text().splitlines()]),allow_nan=False,indent=2)+"\n"
    if a.out:a.out.write_text(s)
    print(s,end="")
