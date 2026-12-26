"""Post-hoc mechanism accounting only; no new simulation or parameter fitting."""
from collections import Counter
import argparse
import json
from pathlib import Path
from math import dist
from statistics import median

p=argparse.ArgumentParser(description=__doc__);p.add_argument("rows",type=Path);p.add_argument("--out",type=Path)
a=p.parse_args()
rows=[r for r in map(json.loads,a.rows.read_text().splitlines()) if r["method"]=="bounded_teacher" and not r["error"]]
results=[]
for r in sorted(rows,key=lambda r:r["person"]):
    cs=r["commands"][:-1]
    acquired=[{"decision":c["decision"],"edge":c["grip_event"]["edge"],"distance_m":c["grip_event"]["distance_m"]}
              for c in cs if c["grip_event"].get("acquired")]
    close=[c["grip_event"] for c in cs if c["grip_event"]["type"]=="close"]
    out=dict(person=r["person"],phases=dict(Counter(c["teacher_phase"] for c in cs)),acquired=acquired,
             close_attempts=len(close),close_misses=sum(not e["acquired"] for e in close),
             saturated_commands=sum(c["commanded_delta_cm"]>=5.999999 for c in cs),
             commanded_travel_m=sum(c["commanded_delta_cm"] for c in cs)/100,
             net_tick_path_m=sum(dist(c["initial_tip_xyz_m"],c["final_tip_xyz_m"]) for c in cs),
             end_rings=r["endpoint"]["rings_left"],peak_force_n=r["final"]["off_n"],budget=r["budget_reached"])
    results.append(out)
S=dict(per_person=results,runs=len(results),acquired_any=sum(bool(r["acquired"]) for r in results),
       acquired_cuff=sum(any(x["edge"]=="cuff" for x in r["acquired"]) for r in results),
       budget=sum(r["budget"] for r in results),reached_pull_phase=sum(r["phases"].get("pull",0)>0 for r in results),
       total_saturated=sum(r["saturated_commands"] for r in results),
       median_down=median(r["phases"].get("down",0) for r in results),
       median_reach=median(r["phases"].get("reach",0) for r in results),
       median_pull=median(r["phases"].get("pull",0) for r in results),
       median_tick_path_m=median(r["net_tick_path_m"] for r in results))
text=json.dumps(S,indent=2,allow_nan=False)+"\n"
if a.out:a.out.write_text(text)
print(text,end="")
