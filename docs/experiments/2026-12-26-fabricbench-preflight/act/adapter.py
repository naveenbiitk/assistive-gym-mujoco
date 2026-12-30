"""Offline-only adapter for the pinned FabricBench ACT flatten-T-shirt artifact.

This module does not control a simulator or robot. Joint values remain in the
source dataset's native convention; the dataset does not explicitly certify
joint angle units, so no geometry/unit conversion is performed.
"""
from pathlib import Path
import hashlib
import json
import struct
import numpy as np

MODEL_ID = "deformable-bench/act-flatten-tshirt"
MODEL_REV = "e7312e4f67f3ccfa3fda0c40e47967eed3daf19d"
DATA_ID = "deformable-bench/flatten-tshirt"
DATA_REV = "12bbfd8131a3a76efa991fc6080a91073db99a67"
CHECKPOINT_SHA256 = "4640b3d8c3fc3b1899da444ed29dcc7b34d3dc5710d099470d760634f5a5f839"
NORMALIZER_SHA256 = "7ba3acc3f5c05bcc4b137e6cd973775f8c66cb8b8c6d735ada078df38b756d11"
STATE = "observation.state"
ACTION = "action"
CAMERAS = tuple("observation.images."+x for x in ("static_cam", "right_hand_cam", "left_hand_cam"))
NAMES = tuple(n for side in ("left", "right") for n in (
    *(f"{side}_joint_{i}.pos" for i in range(1,7)), f"{side}_gripper.pos"))
H, W, FPS, CHUNK = 720, 1280, 25, 100
EPS = np.float32(1e-8)
GRIPPERS = [6,13]

def require(condition, message):
    if not condition:
        raise ValueError(message)

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1024*1024), b""):
            h.update(b)
    return h.hexdigest()

def load_json(path):
    return json.loads(Path(path).read_text())

def read_norm_safetensors(path):
    """Read only this tiny F32 normalizer state, without pickle or torch."""
    b = Path(path).read_bytes()
    require(len(b) < 1024*1024 and len(b) >= 8, "normalizer file size")
    n = struct.unpack("<Q", b[:8])[0]
    require(0 < n < len(b)-8, "invalid safetensors header")
    header = json.loads(b[8:8+n]); data = b[8+n:]
    result = {}
    for key in (STATE, ACTION, *CAMERAS):
        for statistic in ("mean", "std", "min", "max"):
            name = f"{key}.{statistic}"
            v = header[name]
            a, z = v["data_offsets"]
            expected = (3,1,1) if key in CAMERAS else (14,)
            require(v["dtype"] == "F32" and tuple(v["shape"]) == expected,
                    f"statistics shape/dtype mismatch {name}")
            require(0 <= a < z <= len(data) and z-a == 4*np.prod(expected),
                    f"statistics offset mismatch {name}")
            result[name] = np.frombuffer(data[a:z], dtype="<f4").reshape(expected).copy()
    return result

def verify_metadata(config, metadata, pre, post):
    require(config["type"] == "act" and config["n_obs_steps"] == 1, "wrong policy")
    require(config["chunk_size"] == CHUNK and config["n_action_steps"] == CHUNK,
            "unexpected action chunk")
    require(tuple(config["input_features"]) == (STATE, *CAMERAS), "camera/input order mismatch")
    require(tuple(config["output_features"]) == (ACTION,), "unexpected action features")
    require(config["normalization_mapping"] == {k:"MEAN_STD" for k in ("VISUAL","STATE","ACTION")},
            "unexpected normalization")
    require(metadata["codebase_version"] == "v3.0" and metadata["fps"] == FPS
            and metadata["robot_type"] == "sim_dual_piper_deformable", "wrong dataset embodiment/fps")
    for k in (STATE,ACTION):
        f = metadata["features"][k]
        require(f["dtype"] == "float32" and f["shape"] == [14] and tuple(f["names"]) == NAMES,
                f"{k} order/dtype/dimensions mismatch")
        model_feature = config["input_features"][k] if k == STATE else config["output_features"][k]
        require(model_feature["shape"] == [14], f"model {k} mismatch")
    for k in CAMERAS:
        f = metadata["features"][k]
        require(f["shape"] == [H,W,3] and f["dtype"] == "video" and f["info"]["video.fps"] == FPS,
                f"{k} source shape/fps mismatch")
        require(config["input_features"][k]["shape"] == [3,H,W], f"model {k} dimensions mismatch")
    require([x["registry_name"] for x in pre["steps"]] ==
            ["rename_observations_processor","to_batch_processor","device_processor","normalizer_processor"],
            "unsupported preprocessing")
    require(pre["steps"][0]["config"]["rename_map"] == {}, "unsupported rename map")
    require([x["registry_name"] for x in post["steps"]] ==
            ["unnormalizer_processor","device_processor"], "unsupported postprocessing")
    for step in (pre["steps"][-1],post["steps"][0]):
        require(step["config"]["eps"] == float(EPS) or step["config"]["eps"] == 1e-8, "unexpected eps")
        require(step["config"]["norm_map"] == config["normalization_mapping"], "processor norm mismatch")
    require(pre["steps"][-1]["state_file"] == "policy_preprocessor_step_3_normalizer_processor.safetensors"
            and post["steps"][0]["state_file"] == "policy_postprocessor_step_0_unnormalizer_processor.safetensors",
            "unexpected processor file names")

class Adapter:
    def __init__(self, stats, action_stats):
        self.stats = stats
        self.action_stats = action_stats
        for k in (STATE,ACTION,*CAMERAS):
            size = (3,1,1) if k in CAMERAS else (14,)
            src = action_stats if k == ACTION else stats
            for item in ("mean","std","min","max"):
                x=np.asarray(src[f"{k}.{item}"])
                require(x.shape == size and np.isfinite(x).all(), f"invalid {k}.{item}")
            require(np.all(src[f"{k}.std"]>0), f"nonpositive std {k}")
            require(np.all(src[f"{k}.min"]<=src[f"{k}.max"]), f"invalid interval {k}")
    @classmethod
    def from_files(cls, model_dir, dataset_dir, verify_weights=True):
        m=Path(model_dir); d=Path(dataset_dir)
        config,meta,pre,post = [load_json(p) for p in (
            m/"config.json",d/"meta/info.json",m/"policy_preprocessor.json",m/"policy_postprocessor.json")]
        verify_metadata(config,meta,pre,post)
        a=m/pre["steps"][-1]["state_file"]; b=m/post["steps"][0]["state_file"]
        for p in (a,b):
            require(sha256(p)==NORMALIZER_SHA256,"normalizer hash mismatch")
        if verify_weights:
            require(sha256(m/"model.safetensors")==CHECKPOINT_SHA256,"checkpoint hash mismatch")
        return cls(read_norm_safetensors(a),read_norm_safetensors(b))
    def encode(self, state, images, names):
        require(tuple(names)==NAMES,"state names/order must explicitly match Piper")
        require(set(images)==set(CAMERAS),"exact three named cameras required")
        q=np.asarray(state)
        require(q.dtype.kind in "fi" and q.shape==(14,) and np.isfinite(q).all(),
                "expected finite state vector of length 14")
        require(np.all((q[GRIPPERS]>=-1e-6)&(q[GRIPPERS]<=1+1e-6)), "state gripper outside [0,1]")
        q=q.astype(np.float32)
        require(np.isfinite(q).all(),"state overflow")
        out={STATE:((q-self.stats[STATE+".mean"])/(self.stats[STATE+".std"]+EPS))[None,:]}
        for k in CAMERAS:
            x=np.asarray(images[k])
            require(x.shape==(H,W,3) and x.dtype==np.uint8,
                    f"{k} requires RGB uint8 HWC 720x1280; no silent resizing")
            x=x.transpose(2,0,1).astype(np.float32)/np.float32(255)
            out[k]=((x-self.stats[k+".mean"])/(self.stats[k+".std"]+EPS))[None,:]
        require(all(np.isfinite(x).all() for x in out.values()),"normalization overflow")
        return out
    def decode(self, normalized_chunk):
        x=np.asarray(normalized_chunk)
        require(x.shape==(1,CHUNK,14) and x.dtype.kind=="f" and np.isfinite(x).all(),
                "expected finite (1,100,14) normalized ACT action chunk")
        out=x.astype(np.float32)*self.action_stats[ACTION+".std"]+self.action_stats[ACTION+".mean"]
        require(np.isfinite(out).all(),"action decoder overflow")
        return out[0]
    def audit(self, physical):
        a=np.asarray(physical)
        require(a.shape==(CHUNK,14) and np.isfinite(a).all(),"finite physical action chunk required")
        g=a[:,GRIPPERS]
        train_lo,train_hi=self.action_stats[ACTION+".min"],self.action_stats[ACTION+".max"]
        outside=(a<train_lo)|(a>train_hi)
        return {"decoded_shape":list(a.shape),"gripper_min":float(g.min()),"gripper_max":float(g.max()),
                "gripper_samples_outside_0_1":int(np.count_nonzero((g<0)|(g>1))),
                "coordinates_outside_training_minmax":int(np.count_nonzero(outside)),
                "execution_authorized":False,
                "reason":"offline audit; source-native commands are not mapped or certified for any robot"}
