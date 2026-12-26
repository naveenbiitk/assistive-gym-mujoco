"""Run the real pinned ACT artifact on frame zero from an in-training demo.

No simulator calls; no task success or generalization claim. Use original
LeRobot CPU ACT implementation. Verify independent NumPy adapter matches
official saved processors before collecting prediction metrics.
"""
import argparse
import importlib.metadata
import json
from pathlib import Path
import time
import hashlib
import resource
import numpy as np
import pyarrow.parquet as pq
from adapter import *

def digest(a):
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()

def run(download):
    start=time.perf_counter()
    m=download/"model"; d=download/"dataset"; f=download/"frames"
    a=Adapter.from_files(m,d)
    meta=load_json(d/"meta/info.json")
    ds_stats=load_json(d/"meta/stats.json")
    comparisons={}
    for key in (STATE,ACTION,*CAMERAS):
        comparisons[key]={name:float(np.max(np.abs(a.stats[key+"."+name]-np.asarray(ds_stats[key][name],np.float32)))) for name in ("mean","std")}
    require(all(comparisons[k][s]==0 for k in (STATE,ACTION) for s in ("mean","std")),"state/action stats mismatch vs dataset")
    ep=next(pq.ParquetFile(d/"meta/episodes/chunk-000/file-000.parquet").iter_batches(batch_size=1)).to_pylist()[0]
    rows=next(pq.ParquetFile(d/"data/chunk-000/file-000.parquet").iter_batches(batch_size=CHUNK)).to_pylist()
    require(ep["episode_index"]==0 and ep["dataset_from_index"]==0 and ep["length"]>=CHUNK,"wrong episode")
    require(all(r["episode_index"]==0 and r["frame_index"]==i for i,r in enumerate(rows)),"action labels not contiguous")
    require(all(abs(r["timestamp"]-i/FPS)<1e-5 for i,r in enumerate(rows)),"timestamp mismatch")
    frames=load_json(f/"provenance.json")
    images={}
    for k in CAMERAS:
        name=k.rsplit(".",1)[1]
        record=next(r for r in frames if r["camera"]==name)
        path=f/(name+".rgb")
        require("error" not in record and sha256(path)==record["decoded_rgb_sha256"] and record["timestamp_s"]==0,"frame mismatch")
        require(ep["videos/"+k+"/from_timestamp"]==0 and ep["videos/"+k+"/chunk_index"]==0 and ep["videos/"+k+"/file_index"]==0,"episode video mismatch")
        images[k]=np.fromfile(path,dtype=np.uint8).reshape(H,W,3)
    x=a.encode(np.asarray(rows[0][STATE],np.float32),images,NAMES)
    y_true=np.asarray([r[ACTION] for r in rows],np.float32)
    import torch
    from lerobot.policies.act.modeling_act import ACTPolicy
    from lerobot.configs.policies import PreTrainedConfig
    from lerobot.processor import PolicyProcessorPipeline
    from lerobot.processor.converters import policy_action_to_transition,transition_to_policy_action
    torch.set_num_threads(2); torch.set_num_interop_threads(1)
    torch.manual_seed(0)
    # The saved checkpoint includes every backbone weight. Strict loading
    # permits disabling a redundant network fetch of ImageNet weights.
    config=PreTrainedConfig.from_pretrained(m,local_files_only=True)
    config.device="cpu";config.pretrained_backbone_weights=None
    require(tuple(config.image_features)==CAMERAS,"LeRobot camera order differs")
    t=time.perf_counter()
    p=ACTPolicy.from_pretrained(m,config=config,strict=True,local_files_only=True)
    load_s=time.perf_counter()-t
    pre=PolicyProcessorPipeline.from_pretrained(m,config_filename="policy_preprocessor.json",local_files_only=True,overrides={"device_processor":{"device":"cpu"}})
    post=PolicyProcessorPipeline.from_pretrained(m,config_filename="policy_postprocessor.json",local_files_only=True,to_transition=policy_action_to_transition,to_output=transition_to_policy_action)
    raw={STATE:torch.from_numpy(np.asarray(rows[0][STATE],np.float32))}
    for k in CAMERAS:raw[k]=torch.from_numpy(images[k].transpose(2,0,1).copy()).float()/255.0
    official=pre(raw)
    pre_error={k:float(np.max(np.abs(x[k]-official[k].detach().numpy()))) for k in x}
    require(max(pre_error.values())<1e-5,"offline preprocess differs from official")
    with torch.inference_mode():
        t=time.perf_counter(); z=p.predict_action_chunk(official); predict_s=time.perf_counter()-t
        t=time.perf_counter(); z2=p.predict_action_chunk(official); repeat_s=time.perf_counter()-t
        physical_official=post(z).detach().numpy()[0]
    normalized=z.detach().numpy()
    physical=a.decode(normalized)
    post_error=float(np.max(np.abs(physical_official-physical)))
    require(post_error<1e-5,"offline decode differs from official")
    err=physical-y_true
    joint_indices=[i for i in range(14) if i not in GRIPPERS]
    return {"status":"actual pinned checkpoint open-loop CPU inference executed",
            "model_id":MODEL_ID,"model_revision":MODEL_REV,"dataset_id":DATA_ID,"dataset_revision":DATA_REV,
            "checkpoint_sha256":sha256(m/"model.safetensors"),"normalizer_sha256":NORMALIZER_SHA256,
            "episode":0,"frame":0,"timestamp_s":0,"frames":frames,"source_metadata_hashes":{
                str(path.relative_to(download)):sha256(path) for path in (m/"config.json",m/"train_config.json",m/"policy_preprocessor.json",m/"policy_postprocessor.json",d/"meta/info.json",d/"meta/stats.json", d/"meta/episodes/chunk-000/file-000.parquet",d/"data/chunk-000/file-000.parquet",d/"experiment_config.yaml")},
            "camera_order":list(CAMERAS),"state_action_order":list(NAMES),"input_shapes":{k:list(v.shape) for k,v in x.items()},
            "dataset_vs_saved_stats_max_abs_diff":comparisons,"official_preprocessor_max_abs_diff":pre_error,
            "official_postprocessor_max_abs_diff":post_error,"normalized_output_shape":list(normalized.shape),
            "normalized_output_sha256":digest(normalized),"decoded_output_sha256":digest(physical),
            "same_input_repeat_max_abs_diff":float(np.max(np.abs(normalized-z2.detach().numpy()))),
            "training_demo_open_loop_mae_joint_native_units":float(np.abs(err[:,joint_indices]).mean()),
            "training_demo_open_loop_mae_gripper_unitless":float(np.abs(err[:,GRIPPERS]).mean()),
            "training_demo_first_action_abs_mae_joint_native_units":float(np.abs(err[0,joint_indices]).mean()),
            "training_demo_first_action_abs_mae_gripper_unitless":float(np.abs(err[0,GRIPPERS]).mean()),
            "audit":a.audit(physical),"fps":FPS,"chunk_steps":CHUNK,"nominal_chunk_s":CHUNK/FPS,
            "model_load_s":load_s,"predict_s":predict_s,"repeat_predict_s":repeat_s,
            "wall_s":time.perf_counter()-start,"rss_peak_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "packages":{k:importlib.metadata.version(k) for k in ("torch","torchvision","lerobot","numpy","pyarrow","safetensors","huggingface-hub")},
            "limitations":["training-set frame only; no simulator rollout, task success, generalization, contact-force or hardware evidence",
                           "joint values source-native, metadata lacks explicit angle units; grippers 0 closed/1 open as paper; no robot execution",
                           "source experiment_config.yaml enable_collision_trick true; no verified equivalence to published contact-only benchmark",
                           "ACT card says not formally evaluated; do not attribute leaderboard result to checkpoint"]}
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--download",type=Path,default=Path("download"))
    ap.add_argument("--output",type=Path,required=True);args=ap.parse_args()
    result=run(args.download.resolve())
    args.output.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k not in ("frames","source_metadata_hashes")},indent=2))
