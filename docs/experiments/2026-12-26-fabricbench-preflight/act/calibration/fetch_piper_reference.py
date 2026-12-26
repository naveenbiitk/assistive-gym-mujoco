"""Fetch small manufacturer text files at exactly the inspected revisions."""
import concurrent.futures, hashlib, json, urllib.request
from pathlib import Path
ROOT=Path("download/piper-reference");ROOT.mkdir(parents=True,exist_ok=True)
SOURCES=[
 ("agilexrobotics/piper_ros","ac41fcbcdda598f01b51cf6175ed9a24d0dacadc",[
  ("src/piper_description/mujoco_model/piper_description.xml","mujoco.xml","964896663baf7542380b38d7e542457e8bc1de051563b59756a3e0959d8efd8f"),
  ("src/piper_description/urdf/piper_description.urdf","piper.urdf","c1a5c29ae9b91160557ed02bddd47365a71f0eb1653abb4997eb34f124021486"),
  ("src/piper_moveit/README(EN).md","moveit.md","ef37ca453b589ccd95cf9ce7f9462afa0c0b883d71f3cd816324c19c546e0164"),
  ("src/piper_moveit/piper_with_gripper_moveit/config/joint_limits.yaml","limits.yaml","12c2bee76e644f388865b9fdd741209184099c07f6b5f4293ffd79fdb16e0254")]),
 ("agilexrobotics/piper_sdk","b847e5393a7ce6ff8508d713eca7bdd3a42421b4",[
  ("assets/double_piper.MD","double_piper.MD","763f3dcbc686d071209f563d512b5bb571e19e9a3515ffd8375d3d8ec1999462"),
  ("piper_sdk/demo/V2/piper_ctrl_joint.py","sdk_joint.py","ffbd5ff79d672787999cda2881a932ac8b75dfa6279d733a44a446c9ed021a78")])]
def fetch(item):
 repo,rev,paths=item
 for name,target,expected in paths:
  url=f"https://raw.githubusercontent.com/{repo}/{rev}/{name}"
  with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"ACT-calibration-preflight"}),timeout=45) as r:b=r.read(100_001)
  if len(b)>100_000 or hashlib.sha256(b).hexdigest()!=expected:raise ValueError(f"unexpected source {url}")
  (ROOT/target).write_bytes(b)
 return {"repo":repo,"revision":rev,"paths":[{"path":n,"local_name":t,"sha256":s} for n,t,s in paths]}
if __name__=="__main__":
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as p:rows=list(p.map(fetch,SOURCES))
 (ROOT/"provenance.json").write_text(json.dumps(rows,indent=2)+"\n")
