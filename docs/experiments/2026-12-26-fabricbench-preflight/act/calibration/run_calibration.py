"""No robot I/O: actual ACT chunk + empirical source and conditional reference audits."""
import argparse, hashlib, json, xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq
from calibration import *
from adapter import Adapter,CAMERAS,H,W,STATE,sha256,load_json

def reference(reference_dir):
    prov=load_json(reference_dir/"provenance.json")
    for repo in prov:
        for p in repo["paths"]:
            require(sha256(reference_dir/p["local_name"])==p["sha256"],"manufacturer reference digest mismatch")
    urdf=ET.parse(reference_dir/"piper.urdf")
    xml=ET.parse(reference_dir/"mujoco.xml")
    require(xml.find("compiler").attrib["angle"]=="radian","reference MJCF angle unit changed")
    # The MoveIt README table states 3 rad/s and 5 rad/s^2 for each joint.
    text=(reference_dir/"moveit.md").read_text()
    sdk=(reference_dir/"double_piper.MD").read_text()
    require("0.001 degrees" in sdk and "µm" in sdk,"SDK unit text changed")
    require("0.035 meters" in text and "0.07" in text,"gripper reference changed")
    lower=[];upper=[];speed=[];acc=[];details=[]
    for j in range(1,7):
        k=f"joint{j}"
        u=urdf.find(f"./joint[@name='{k}']/limit").attrib
        q=xml.find(f".//worldbody//joint[@name='{k}']").attrib
        ctrl=xml.find(f"./actuator/position[@name='{k}']").attrib
        ur=[float(u["lower"]),float(u["upper"])]
        mj=list(map(float,q["range"].split()))
        cr=list(map(float,ctrl["ctrlrange"].split()))
        # Narrow intersection is only a conditional reference policy, not claimed hardware limits.
        lo=max(ur[0],mj[0],cr[0]);hi=min(ur[1],mj[1],cr[1])
        v=min(float(u["velocity"]),3.)
        lower.append(lo);upper.append(hi);speed.append(v);acc.append(5.)
        details.append({"joint":k,"urdf_position_rad":ur,"urdf_velocity_rad_s":float(u["velocity"]),
                        "mjcf_joint_range_rad":mj,"mjcf_control_range_rad":cr,"reference_intersection_rad":[lo,hi],
                        "conditional_reference_velocity_rad_s":v,"conditional_reference_acceleration_rad_s2":5.})
    # Full gap for two symmetric fingers; target mapping remains only assumption.
    g=urdf.find("./joint[@name='joint7']/limit").attrib
    lower.append(0.);upper.append(2*float(g["upper"]));speed.append(2*float(g["velocity"]));acc.append(np.nan)
    def twice(a):return np.tile(a,2)
    return prov,details,twice(lower),twice(upper),twice(speed),twice(acc)

def run(download,previous):
    m=download/"model";d=download/"dataset";f=download/"frames"
    adapter=Adapter.from_files(m,d)
    table=pq.read_table(d/"data/chunk-000/file-000.parquet",columns=[ACTION,STATE,"episode_index","frame_index","timestamp"]).to_pydict()
    a=np.asarray(table[ACTION],dtype=np.float32);q=np.asarray(table[STATE],dtype=np.float32)
    episode=np.asarray(table["episode_index"]);frame=np.asarray(table["frame_index"]);ts=np.asarray(table["timestamp"])
    same=episode[1:]==episode[:-1]
    require(len(a)==41464 and len(set(episode))==200 and same.sum()==41264,"unexpected dataset dimensions")
    require(np.all(frame[1:][same]==frame[:-1][same]+1) and np.max(np.abs((ts[1:]-ts[:-1])[same]-1/FPS))<1e-5,"noncontiguous source timestamps")
    rate=np.abs(a-q)*FPS
    next_err=np.abs(q[1:][same]-a[:-1][same])
    joint_idx=[i for i in range(14) if i not in GRIPPERS]
    stats={"frames":len(a),"episodes":int(len(set(episode))),"within_episode_transitions":int(same.sum()),
           "arm_joint_next_state_equals_previous_action_exact_values":int((next_err[:,joint_idx]==0).sum()),
           "arm_joint_next_state_total_values":int(next_err[:,joint_idx].size),
           "joint_next_state_vs_previous_action_max_abs_error":float(next_err[:,joint_idx].max()),
           "gripper_next_state_vs_previous_action_max_abs_error":float(next_err[:,GRIPPERS].max()),
           "source_max_command_rate_native":rate.max(axis=0).tolist(),
           "source_max_joint_command_rate_native":float(rate[:,joint_idx].max()),
           "paired_independent_actuator_measurements":False}
    frames=load_json(f/"provenance.json");images={}
    for k in CAMERAS:
        n=k.rsplit(".",1)[1];r=next(v for v in frames if v["camera"]==n);p=f/(n+".rgb")
        require(sha256(p)==r["decoded_rgb_sha256"],"source frame mismatch")
        images[k]=np.fromfile(p,dtype=np.uint8).reshape(H,W,3)
    x=adapter.encode(q[0],images,NAMES)
    import torch
    from lerobot.policies.act.modeling_act import ACTPolicy
    from lerobot.configs.policies import PreTrainedConfig
    torch.set_num_threads(2);torch.set_num_interop_threads(1);torch.manual_seed(0)
    cfg=PreTrainedConfig.from_pretrained(m,local_files_only=True);cfg.device="cpu";cfg.pretrained_backbone_weights=None
    require(tuple(cfg.image_features)==CAMERAS,"unexpected ACT camera order")
    p=ACTPolicy.from_pretrained(m,config=cfg,strict=True,local_files_only=True)
    with torch.inference_mode(): z=p.predict_action_chunk({k:torch.from_numpy(v) for k,v in x.items()}).numpy()
    physical=adapter.decode(z)
    def digest_f32(x):return hashlib.sha256(np.ascontiguousarray(x,dtype=np.float32).tobytes()).hexdigest()
    require(digest_f32(physical)==previous["decoded_output_sha256"],"ACT chunk failed exact previous-run replay")
    prov,details,lo,hi,vmax,amax=reference(download/"piper-reference")
    scale=np.ones(14);scale[GRIPPERS]=.07
    reference_demo=reference_screen(a[:CHUNK],q[0],scale,lo,hi,vmax,amax)
    reference_pred=reference_screen(physical,q[0],scale,lo,hi,vmax,amax)
    # Check both rad and degree hypotheses over recorded range. Compatibility does not verify units.
    rad=a*scale;deg_scale=scale.copy();deg_scale[joint_idx]=np.pi/180;deg=a*deg_scale
    unit_hypotheses={"identity_rad_violating_joint_coordinates":int(((rad<lo)|(rad>hi))[:,joint_idx].sum()),
                     "degree_to_rad_violating_joint_coordinates":int(((deg<lo)|(deg>hi))[:,joint_idx].sum()),
                     "joint_coordinates_total":int(a[:,joint_idx].size),
                     "source_joint_units_verified":False,"source_sign_zero_kinematic_mapping_verified":False}
    return {"status":"actual ACT replay and conditional reference screen complete; mapping calibration blocked",
            "model_revision":MODEL_REV,"dataset_revision":DATA_REV,"episode":0,"frame":0,
            "exact_previous_prediction_sha256":digest_f32(physical),"source_data":stats,
            "source_scope":"training collection only, not hardware feedback", "source_empirical":source_audit(physical,q[0],a.min(axis=0),a.max(axis=0),rate.max(axis=0)),
            "reference_sources":prov,"reference_joint_details":details,
            "reference_limits":{"target_units":["rad"]*6+["m"]+["rad"]*6+["m"],"lower":lo.tolist(),"upper":hi.tolist(),"velocity":vmax.tolist(),"acceleration":[float(v) if np.isfinite(v) else None for v in amax]},
            "reference_gripper_full_gap_mapping":"conditional only: normalized [0,1] to [0,.07] m (two symmetric 0.035 m fingers). Gripper acceleration unspecified.",
            "unit_position_compatibility_not_verification":unit_hypotheses,
            "conditional_reference_demonstration_first100":reference_demo,"conditional_reference_model_chunk":reference_pred,
            "actual_proposal_without_verified_mapping":propose(physical,q[0],None),
            "calibration_blocker":"FabricBench exact embodiment source/MJCF and independent paired reference measurements not released; source metadata omits source joint units/zero/direction. No cross-embodiment or robot command.",
            "licenses":{"model":"Apache-2.0 per model card","dataset":"Apache-2.0 per dataset card","manufacturer_sources":"links and derived values only; original files not redistributed"},
            "approval":"no actual calibrated manifest or approved simulator/robot dispatch"}
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--download",type=Path,default=Path("download"));ap.add_argument("--prior-result",type=Path,required=True);ap.add_argument("--output",type=Path,required=True);args=ap.parse_args()
    out=run(args.download.resolve(),load_json(args.prior_result));args.output.write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
    print(json.dumps({k:v for k,v in out.items() if k not in ("reference_sources","reference_joint_details")},indent=2,allow_nan=False))
