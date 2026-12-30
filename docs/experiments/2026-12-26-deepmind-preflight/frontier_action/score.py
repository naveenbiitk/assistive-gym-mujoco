"""Summarize the frozen card 476 cohort; refuse partial or duplicate results."""
from collections import Counter
import argparse
import json
from pathlib import Path
from statistics import mean, median

PEOPLE=tuple(range(441000,441010))
METHODS=("native_script","teacher_bridge","no_motion","fixed_sequence")


def score(rows):
    expected={(m,s) for m in METHODS for s in PEOPLE}
    pairs=[(r["method"],r["person"]) for r in rows]
    count=Counter(pairs)
    if set(count)!=expected or any(n!=1 for n in count.values()):
        raise ValueError(f"wrong cohort: missing={expected-set(count)}, extra={set(count)-expected}, duplicate={[p for p,n in count.items() if n!=1]}")
    by={m: sorted((r for r in rows if r["method"]==m),key=lambda r:r["person"]) for m in METHODS}
    def row_stats(rr):
        valid=[r for r in rr if not r["error"] and not r["invalid_action"] and r["physics"]=={"cone":1,"impratio":100.0,"body":"real","mattress":1.0}]
        if any(r["good_10"] and r not in valid for r in rr):
            raise ValueError("marked success without valid audited physics")
        peaks=[r["cloth_n"] for r in rr if "cloth_n" in r]
        return dict(n=len(rr),valid=len(valid),errors=len(rr)-len(valid),
            good_10=sum(r["good_10"] for r in rr),good_15=sum(r["good_15"] for r in rr),
            over_10=sum(v>10 for v in peaks),over_15=sum(v>15 for v in peaks),force_samples=len(peaks),
            median_cloth_n=round(median(peaks),4) if peaks else None,
            max_cloth_n=max(peaks) if peaks else None,
            mean_retained_coverage=round(mean(r["target_min"] for r in valid),4) if valid else None,
            forced_release=sum(r["forced_release"] for r in rr),median_seconds_wall=round(median(r["elapsed_wall_s"] for r in rr),3),
            total_decision_calls=sum(r["decision_calls"] or 0 for r in rr))
    metrics={m:row_stats(r) for m,r in by.items()}
    def pair(a,b):
        A=[r["good_10"] for r in by[a]]; B=[r["good_10"] for r in by[b]]
        return dict(a_better=sum(x and not y for x,y in zip(A,B)),
                    b_better=sum(y and not x for x,y in zip(A,B)),
                    both=sum(x and y for x,y in zip(A,B)),neither=sum(not x and not y for x,y in zip(A,B)))
    # Gate consists of coverage/success and observation-only no-motion; a broken
    # observation/enforced physics or incomplete row must not accidentally pass it.
    gate=metrics["teacher_bridge"]["good_10"]>=8 and metrics["no_motion"]["good_10"]==0 and all(metrics[m]["valid"]==10 for m in ("teacher_bridge","no_motion"))
    return dict(rows=len(rows),people=list(PEOPLE),metrics=metrics,
                teacher_vs_native=pair("teacher_bridge","native_script"),
                teacher_vs_fixed=pair("teacher_bridge","fixed_sequence"),
                original_preflight_gate_pass=gate,
                fixed_control_beat_or_tie_teacher_aggregate=metrics["fixed_sequence"]["good_10"]>=metrics["teacher_bridge"]["good_10"],
                independent_model_runs=0)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("rows",type=Path); p.add_argument("--out",type=Path)
    a=p.parse_args()
    result=json.dumps(score([json.loads(x) for x in a.rows.read_text().splitlines()]),indent=2)+"\n"
    if a.out:a.out.write_text(result)
    print(result,end="")
