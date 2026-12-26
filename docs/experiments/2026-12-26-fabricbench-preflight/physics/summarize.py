"""Fail-closed matched evaluation summary; no filtering failed runs."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import statistics as stats


def summarize(data,frozen):
    expect={(x[0],mode) for x in frozen["placements"] for mode in ("pinch","attach")}
    rows=data["rows"]
    match={(r["placement"],r["mode"]):r for r in rows}
    if len(rows)!=len(expect) or set(match)!=expect:
        raise ValueError("missing/duplicate/unexpected trial; denominator incomplete")
    if data["profile"]!=frozen["profile"] or data["config"]!=frozen["profile_values"] or data["gates"]!=frozen["gates"] or data["code_sha256"]!=frozen["fixture_sha256"]:
        raise ValueError("configuration/source not frozen")
    for placement,dx,dy,yaw in frozen["placements"]:
        for mode in ("pinch","attach"):
            r=match[(placement,mode)]
            if (r["dx"],r["dy"],r["yaw"])!=(dx,dy,yaw):
                raise ValueError("placement mismatch")
            if r.get("numerical_valid") and r.get("steps")!=frozen["expected_steps_per_full_trial"]:
                raise ValueError("valid row missing full simulation")
    out=dict(expected=len(expect),actual=len(rows),failed_attempts=sum(not r.get("passed",False) for r in rows),modes={},pairs=[])
    for mode in ("pinch","attach"):
        v=[r for r in rows if r["mode"]==mode]
        valid=[r for r in v if r.get("numerical_valid")]
        values=lambda key,reduce=max:[reduce(r[key]) if isinstance(r[key],list) else r[key] for r in valid]
        summarize_vals=lambda l:dict(n=len(l),min=min(l),median=stats.median(l),max=max(l)) if l else dict(n=0)
        out["modes"][mode]=dict(attempts=len(v),numerically_valid=len(valid),passes=sum(r.get("passed",False) for r in v),
            fail_reasons=dict(Counter(x for r in v for x in r.get("fail_reasons",[]))),
            stage_gate_passes=dict(Counter(k for r in v for k,b in r.get("checks",{}).items() if b)),
            max_pad_force_n=summarize_vals(values("peak_pad_resultant_n")),max_pad_penetration_m=summarize_vals(values("peak_penetration_m")),
            worst_grip_lift_min_m=summarize_vals(values("hold_lift_min_m",min)),worst_grip_slip_m=summarize_vals(values("hold_slip_max_m")),
            worst_grip_drop_min_m=summarize_vals(values("release_drop_min_m",min)),max_attachment_n=summarize_vals(values("peak_attachment_n")),
            final_contact_window_steps=summarize_vals(values("close_final_both_grippers_steps")),
            min_hold_clear_fraction=summarize_vals(values("hold_clear_fraction_min")),
            final_table_projection_fraction=summarize_vals(values("final_table_projection_fraction")),
            release_force_max_n=summarize_vals(values("release_force_max_n")))
    gains=losses=0
    for placement,dx,dy,yaw in frozen["placements"]:
        p,a=match[(placement,"pinch")],match[(placement,"attach")]
        gains+=p["passed"] and not a["passed"]
        losses+=a["passed"] and not p["passed"]
        out["pairs"].append(dict(placement=placement,dx_mm=dx*1000,dy_mm=dy*1000,yaw_deg=yaw,
                          pinch_pass=p["passed"],attach_pass=a["passed"],pinch_failure=p.get("fail_reasons",[]),attach_failure=a.get("fail_reasons",[]),
                          pinch_max_pad_n=max(p["peak_pad_resultant_n"]) if p.get("numerical_valid") else None,
                          pinch_max_penetration_mm=1000*max(p["peak_penetration_m"]) if p.get("numerical_valid") else None,
                          pinch_min_lift_mm=1000*min(p["hold_lift_min_m"]) if p.get("numerical_valid") else None,
                          pinch_worst_slip_mm=1000*max(p["hold_slip_max_m"]) if p.get("numerical_valid") else None,
                          pinch_min_drop_mm=1000*min(p["release_drop_min_m"]) if p.get("numerical_valid") else None,
                          attach_max_force_n=max(a["peak_attachment_n"]) if a.get("numerical_valid") else None))
    k=gains+losses
    out["discordant_pairs"]=dict(pinch_only=gains,attach_only=losses,
        exact_mcnemar_two_sided_p=min(1.,2*sum(math.comb(k,i) for i in range(min(gains,losses)+1))/2**k) if k else 1.)
    return out


if __name__=="__main__":
    q=argparse.ArgumentParser(description=__doc__);q.add_argument("--evaluation",type=Path,default=Path("evaluation.json"))
    q.add_argument("--frozen",type=Path,default=Path("FROZEN.json"));q.add_argument("--out",type=Path,default=Path("summary.json"))
    a=q.parse_args();out=summarize(json.loads(a.evaluation.read_text()),json.loads(a.frozen.read_text()))
    a.out.write_text(json.dumps(out,indent=2)+"\n");print(json.dumps(out,indent=2))
