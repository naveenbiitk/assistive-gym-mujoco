"""Separate central replay validates reusable observer against frozen fixture readout."""
import json
from pathlib import Path
import numpy as np
import fixture as f
from grip_monitor import GripMonitor,GripSpec

def main():
    f.verify_freeze("v3")
    out=Path("grip_monitor_validation.json")
    if out.exists():raise FileExistsError(out)
    build,read=f.build,f.contacts
    monitors=[];count=0;max_diff=0.;hold_slip=np.zeros(2)
    p=f.PROFILES["v3"]
    close_time=p["settle_s"]+p["close_s"]+p["confirm_s"]
    close_step=round(close_time/f.DT)
    hold_end=round((close_time+p["lift_s"]+p["travel_s"]+p["hold_s"])/f.DT)
    hold_start=hold_end-round(f.GATES["hold_tail_s"]/f.DT)
    def patched_build(*args):
        m,d,ids=build(*args)
        for i in range(2):
            monitors.append(GripMonitor(m,GripSpec((f"pad_lo{i}",f"pad_hi{i}"),"sheet",f"carriage{i}",tuple(map(int,ids[i])))))
        return m,d,ids
    def patched_read(m,d):
        nonlocal count,max_diff
        z=read(m,d);count+=1
        for i,observer in enumerate(monitors):
            row=observer.observe(d)
            for key,src in zip(["normal_n","resultant_n","penetration_m"],z[:3]):
                delta=float(np.max(np.abs(row[key]-src[2*i:2*i+2])))
                max_diff=max(max_diff,delta)
                if delta>1e-10:raise RuntimeError(f"monitor disagrees with fixture {key} step {count}")
            if count==close_step:observer.latch_reference()
            if hold_start<count<=hold_end:
                hold_slip[i]=max(hold_slip[i],row["slip_m"])
        return z
    f.build,f.contacts=patched_build,patched_read
    try:r=f.trial("v3",("OBSERVER_REPLAY_CENTER",0.,0.,0.),"pinch")
    finally:f.build,f.contacts=build,read
    passed=bool(r["passed"] and count==3900 and max_diff<=1e-10 and np.allclose(hold_slip,r["hold_slip_max_m"],atol=1e-10,rtol=0)
                and all(x.last["force_released"] for x in monitors))
    z=dict(passed=passed,steps=count,max_discrepancy=max_diff,hold_slip_m=hold_slip.tolist(),
           fixture_hold_slip_m=r.get("hold_slip_max_m"),final_clear_steps=[x.clear for x in monitors],
           max_consecutive_bilateral_steps=[x.max_consecutive for x in monitors],
           peak_pad_tangent_n=[x.peak_tangent.tolist() for x in monitors],fixture_passed=r["passed"],fixture_error=r.get("error"))
    out.write_text(json.dumps(z,indent=2)+"\n");print(json.dumps(z,indent=2))
if __name__=="__main__":main()
