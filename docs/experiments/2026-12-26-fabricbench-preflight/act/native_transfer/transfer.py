"""Two-scene, offline ACT vision-backbone transfer audit. Never dispatch actions."""
import argparse, hashlib, io, json, sys, time, resource
from pathlib import Path
import numpy as np
from PIL import Image
import pyarrow.parquet as pq
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from adapter import MODEL_ID,MODEL_REV,CHECKPOINT_SHA256,NORMALIZER_SHA256,CAMERAS,read_norm_safetensors,require,sha256
TRAIN_SEED,EVAL_SEED=441000,441003
MANIFEST_SHA256="4f0981fb974a5aac7ddc5d7affcbf7743bbaaa989815f4d55bf01d516d647978"
CAPTURE_SHA="bf9833666927a14460e495183449c11000d7a835"
FRAME_HASHES={TRAIN_SEED:"0868c4d757454ff0ba17f1446791417821a2d085bd7f541581a65f724946a6dd",
              EVAL_SEED:"ba87c964dcec306fdcb63dbbebdaec97a738d813f5019cf6591fada402e52e8b"}
EXPECTED_ROWS={TRAIN_SEED:116,EVAL_SEED:129}
NATIVE_CAM=("observation.images.overhead","observation.images.oblique")
NATIVE_ACTION=("robot/bed_forward","robot/side_offset","robot/up_offset",
               "robot2/bed_forward","robot2/side_offset","robot2/up_offset","release_both")
SCALES=np.array([.3,.1,.1,.3,.1,.1])
ALPHA=.1
def digest(a):
    return hashlib.sha256(np.ascontiguousarray(a,dtype="<f4").tobytes()).hexdigest()
def read_data(dataset):
    mpath=dataset/"manifest.json"
    require(sha256(mpath)==MANIFEST_SHA256,"native source manifest hash mismatch")
    m=json.loads(mpath.read_text())
    require(m["source_sha"]==CAPTURE_SHA and m["schema_version"]=="care-demo-arrow-v1" and m["fps"]==10
            and m["image_shape_hwc"]==[256,256,3],"native source metadata mismatch")
    state_fields=m["state_fields"]; action_fields=m["action_fields"]
    require(len(state_fields)==38 and len(set(v[0] for v in state_fields))==38,"unexpected state names")
    require(tuple(v[0] for v in action_fields)==NATIVE_ACTION and np.array_equal([v[2] for v in action_fields[:6]],SCALES),"wrong action names/scales")
    out={}
    for spec in m["episodes"]:
        seed=spec["seed"]
        require(seed in EXPECTED_ROWS,"unexpected seed")
        path=dataset/spec["folder"]/"frames.parquet"
        h=sha256(path)
        require(h==FRAME_HASHES[seed] and h==spec["frames"]["sha256"],"native episode frames hash mismatch")
        rows=pq.read_table(path).to_pydict()
        n=EXPECTED_ROWS[seed]
        q=np.asarray(rows["observation.state"],np.float32);a=np.asarray(rows["action"],np.float32)
        require(q.shape==(n,38) and a.shape==(n,7) and np.isfinite(q).all() and np.isfinite(a).all(),"native row shape/finite mismatch")
        require(np.array_equal(rows["frame_index"],np.arange(n)) and np.max(np.abs(np.asarray(rows["timestamp"])-np.arange(n)/10))<1e-9,
                "native frame/time mismatch")
        require(np.all(np.asarray(rows["episode_index"])==spec["episode_index"]) and len(set(rows["task_index"]))==1,"native episode/task mismatch")
        require(np.all(np.abs(a[:,:6])<=1) and np.array_equal(a[:,-1],np.r_[-np.ones(n-1),1]),"source teacher action bounds/release mismatch")
        images={}
        for camera in NATIVE_CAM:
            rgb=[]
            for b in rows[camera]:
                x=np.asarray(Image.open(io.BytesIO(b)).convert("RGB"))
                require(x.dtype==np.uint8 and x.shape==(256,256,3),"camera decode shape/dtype")
                rgb.append(x)
            images[camera]=np.stack(rgb)
        out[seed]={"state":q,"action":a,"images":images,"frame_hash":h,"rows":n}
    require(set(out)=={TRAIN_SEED,EVAL_SEED},"exact development seeds required")
    return m,out

def feature_blocks(train,evaluate):
    train=np.asarray(train,dtype=np.float64); evaluate=np.asarray(evaluate,dtype=np.float64)
    require(train.ndim==2 and evaluate.ndim==2 and train.shape[1]==evaluate.shape[1] and np.isfinite(train).all() and np.isfinite(evaluate).all(),"invalid feature block")
    mean=train.mean(axis=0);std=train.std(axis=0)
    keep=std>=1e-6
    require(keep.any(),"all features inactive")
    tr=(train[:,keep]-mean[keep])/std[keep]/np.sqrt(keep.sum())
    ev=(evaluate[:,keep]-mean[keep])/std[keep]/np.sqrt(keep.sum())
    return tr,ev,int(keep.sum())

def ridge(train_x,train_y,test_x,alpha=ALPHA):
    x=np.asarray(train_x,dtype=np.float64); y=np.asarray(train_y,dtype=np.float64);e=np.asarray(test_x,dtype=np.float64)
    require(x.ndim==2 and e.ndim==2 and y.ndim==2 and len(x)==len(y) and e.shape[1]==x.shape[1],"ridge shape mismatch")
    mu=x.mean(axis=0);ym=y.mean(axis=0);c=x-mu
    z=np.linalg.solve(c@c.T+alpha*np.eye(len(c)),y-ym)
    w=c.T@z
    return (c@w+ym),(e-mu)@w+ym

def metrics(pred,true):
    p=np.asarray(pred,float); y=np.asarray(true,float)
    require(p.shape==y.shape and p.ndim==2 and p.shape[1]==7 and np.isfinite(p).all(),"prediction mismatch")
    motion=y[:,-1]<0
    err=np.abs(p[motion,:6]-y[motion,:6])
    out=(p[:,:6]<-1)|(p[:,:6]>1)
    rel=p[:,-1]>=0; rel_true=y[:,-1]>0
    signs=np.abs(y[motion,:6])>=.05; wrong=(np.sign(p[motion,:6])!=np.sign(y[motion,:6]))&signs
    tp=int((rel&rel_true).sum());fp=int((rel&~rel_true).sum());fn=int((~rel&rel_true).sum());tn=int((~rel&~rel_true).sum())
    return {"motion_rows":int(motion.sum()),"normalized_motion_mae":float(err.mean()),
            "normalized_motion_mae_per_action":err.mean(axis=0).tolist(),
            "physical_scaled_motion_mae_per_action":(err.mean(axis=0)*SCALES).tolist(),
            "motion_sign_relevant_coordinates":int(signs.sum()),"motion_sign_mismatch_coordinates":int(wrong.sum()),
            "motion_sign_mismatch_fraction":float(wrong.sum()/signs.sum()) if signs.any() else None,
            "continuous_raw_out_of_range_coordinates":int(out.sum()),"continuous_raw_out_of_range_rows":int(out.any(axis=1).sum()),
            "continuous_raw_range":[float(p[:,:6].min()),float(p[:,:6].max())],
            "release_raw_range":[float(p[:,-1].min()),float(p[:,-1].max())],
            "release_raw_out_of_range_scores":int(((p[:,-1]<-1)|(p[:,-1]>1)).sum()),
            "release_confusion":{"tp":tp,"fp":fp,"fn":fn,"tn":tn},
            "release_recall":tp/(tp+fn) if tp+fn else None,"release_precision":tp/(tp+fp) if tp+fp else None,
            "release_predicted_count":int(rel.sum()),"first_release_frame":int(np.flatnonzero(rel)[0]) if rel.any() else None,
            "release_final_correct":bool(rel[-1] and rel_true[-1]),"premature_releases":int(rel[:-1].sum()),
            "exact_release_schedule":bool(np.array_equal(rel,rel_true)),
            "prediction_sha256":digest(p),"execution_authorized":False}

def evaluate_gate(eval_metrics):
    c=eval_metrics["state_act_visual"];s=eval_metrics["state_only"];b=eval_metrics["teacher_mean"]
    gain_s=1-c["normalized_motion_mae"]/max(1e-15,s["normalized_motion_mae"])
    gain_b=1-c["normalized_motion_mae"]/max(1e-15,b["normalized_motion_mae"])
    conditions={"mae_improves_state_by_10percent":bool(gain_s>=.10),
                "mae_improves_mean_by_10percent":bool(gain_b>=.10),
                "normalized_motion_mae_at_most_point10":bool(c["normalized_motion_mae"]<=.10),
                "no_raw_continuous_bound_violations":c["continuous_raw_out_of_range_coordinates"]==0,
                "exact_release_schedule":c["exact_release_schedule"]}
    return {"pass":all(conditions.values()),"conditions":conditions,
            "relative_mae_reduction_over_state":gain_s,"relative_mae_reduction_over_mean":gain_b,
            "decision":"offline check only; no rollout or model GIF" if all(conditions.values()) else "STOP before rollout; no model-result GIF"}

def run(dataset,model_dir):
    start=time.perf_counter();m,d=read_data(dataset)
    require(sha256(model_dir/"model.safetensors")==CHECKPOINT_SHA256,"wrong ACT checkpoint")
    normalizer=model_dir/"policy_preprocessor_step_3_normalizer_processor.safetensors"
    require(sha256(normalizer)==NORMALIZER_SHA256,"wrong ACT normalization state")
    stats=read_norm_safetensors(normalizer)
    mean,std=stats[CAMERAS[0]+".mean"],stats[CAMERAS[0]+".std"]
    require(all(np.array_equal(stats[k+".mean"],mean) and np.array_equal(stats[k+".std"],std) for k in CAMERAS),"ACT camera stats differ; transfer assumption invalid")
    import torch
    from lerobot.policies.act.modeling_act import ACTPolicy
    from lerobot.configs.policies import PreTrainedConfig
    from safetensors.torch import safe_open
    torch.set_num_threads(2);torch.set_num_interop_threads(1);torch.manual_seed(0)
    cfg=PreTrainedConfig.from_pretrained(model_dir,local_files_only=True);cfg.device="cpu";cfg.pretrained_backbone_weights=None
    p=ACTPolicy.from_pretrained(model_dir,config=cfg,strict=True,local_files_only=True)
    backbone=p.model.backbone.eval()
    for param in backbone.parameters(): param.requires_grad_(False)
    keys=list(backbone.state_dict());source_keys=[]
    with safe_open(str(model_dir/"model.safetensors"),framework="pt",device="cpu") as sf:
        for key,value in backbone.state_dict().items():
            name="model.backbone."+key
            require(name in sf.keys() and torch.equal(value.cpu(),sf.get_tensor(name)),"frozen backbone differs from pinned source weights: "+name)
            source_keys.append(name)
    print(f"Strict loaded and exact matched {len(keys)} backbone tensors",flush=True)
    visions={};shape=None
    with torch.inference_mode():
        for seed in (TRAIN_SEED,EVAL_SEED):
            blocks=[]
            for camera in NATIVE_CAM:
                rgb=d[seed]["images"][camera]
                rows=[]
                for i in range(0,len(rgb),8):
                    x=rgb[i:i+8].transpose(0,3,1,2).astype(np.float32)/np.float32(255)
                    x=(x-mean)/(std+np.float32(1e-8))
                    y=backbone(torch.from_numpy(x))["feature_map"]
                    shape=tuple(y.shape[1:])
                    row=y.mean(dim=(2,3)).cpu().numpy()
                    require(row.shape==(len(x),512) and np.isfinite(row).all(),"backbone shape/nonfinite mismatch")
                    rows.append(row)
                blocks.append(np.concatenate(rows))
                print(f"seed {seed} {camera}: {len(rgb)} actual native frames encoded",flush=True)
            visions[seed]=np.concatenate(blocks,axis=1)
    tr,ev=d[TRAIN_SEED],d[EVAL_SEED]
    s_train,s_eval,s_dim=feature_blocks(tr["state"],ev["state"])
    v_train,v_eval,v_dim=feature_blocks(visions[TRAIN_SEED],visions[EVAL_SEED])
    y_train,y_eval=tr["action"],ev["action"]
    state_predictions=ridge(s_train,y_train,s_eval)
    combined_predictions=ridge(np.concatenate([s_train,v_train],axis=1),y_train,np.concatenate([s_eval,v_eval],axis=1))
    mean=y_train.mean(axis=0); mean_predictions=(np.tile(mean,(len(y_train),1)),np.tile(mean,(len(y_eval),1)))
    predictions={"teacher_mean":mean_predictions,"state_only":state_predictions,"state_act_visual":combined_predictions}
    t_metrics={k:metrics(a,y_train) for k,(a,b) in predictions.items()};e_metrics={k:metrics(b,y_eval) for k,(a,b) in predictions.items()}
    return {"status":"actual frozen FabricBench ACT vision-backbone/native-action ridge experiment completed",
            "model_id":MODEL_ID,"model_revision":MODEL_REV,"checkpoint_sha256":CHECKPOINT_SHA256,"backbone_tensors_exact_match":len(source_keys),
            "native_capture_sha":CAPTURE_SHA,"native_manifest_sha256":MANIFEST_SHA256,"native_used_train_seed":TRAIN_SEED,
            "native_used_eval_seed":EVAL_SEED,"frames":{str(seed):{"rows":d[seed]["rows"],"frame_sha256":d[seed]["frame_hash"],"feature_sha256":digest(visions[seed])} for seed in d},
            "feature_map_shape_chw":list(shape),"vision_features_per_camera":512,"vision_features_raw_total":1024,
            "native_camera_order":list(NATIVE_CAM),"image_input_shape_chw":[3,256,256],"image_resized":False,
            "state_names_units":m["state_fields"],"action_names_units_scales":m["action_fields"],"fps":m["fps"],
            "state_features_retained":s_dim,"vision_features_retained":v_dim,"ridge_alpha":ALPHA,
            "train_metrics":t_metrics,"eval_metrics":e_metrics,"gate":evaluate_gate(e_metrics),
            "wall_s":time.perf_counter()-start,"rss_peak_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "limitations":["Frozen ACT visual backbone only; new native 7D head, no Piper action-head transfer",
                           "Two already-used scenes, one each for train and eval; no generalization or seed-level uncertainty claim",
                           "Teacher uses ideal equality grip and privileged scripted labels, policy does not receive true cloth geometry, person force or teacher future actions",
                           "Offline same-index teacher imitation only; no executed actions or model-result GIF", "no threshold tuning"],
            "execution_authorized":False}
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--dataset",type=Path,required=True);ap.add_argument("--model-dir",type=Path,required=True);ap.add_argument("--output",type=Path,required=True);args=ap.parse_args()
    r=run(args.dataset.resolve(),args.model_dir.resolve());args.output.write_text(json.dumps(r,indent=2,allow_nan=False)+"\n")
    print(json.dumps({"eval_metrics":r["eval_metrics"],"gate":r["gate"],"wall_s":r["wall_s"],"rss_peak_kib":r["rss_peak_kib"]},indent=2))
