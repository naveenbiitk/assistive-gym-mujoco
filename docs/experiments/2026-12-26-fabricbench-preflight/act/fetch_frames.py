from pathlib import Path
import urllib.request,json,hashlib,concurrent.futures,subprocess,os
D=Path('download'); OUT=D/'frames'; OUT.mkdir(exist_ok=True)
REV='12bbfd8131a3a76efa991fc6080a91073db99a67'
VIDEO_PREFIX=f'https://huggingface.co/datasets/deformable-bench/flatten-tshirt/resolve/{REV}/'
def get_range(url,start,stop):
 req=urllib.request.Request(url,headers={'User-Agent':'act-reproducibility-test','Range':f'bytes={start}-{stop}'})
 with urllib.request.urlopen(req,timeout=50) as r:
  n=stop-start+1
  if r.status!=206 or not r.headers.get('Content-Range','').startswith(f'bytes {start}-{stop}/'):
   raise ValueError(f'expected range, got {r.status} {r.headers.get("Content-Range")}')
  b=r.read(n+1); assert len(b)==n,(len(b),n)
 return b
def run(item):
 path=item['path'];name=path.split('/')[1].split('.')[-1];size=item['size'];url=VIDEO_PREFIX+path
 p=OUT/(name+'.sparse.mp4');frame=OUT/(name+'.rgb')
 ranges=[]
 try:
  with p.open('wb') as f:
   f.truncate(size)
   for start,end in [(0,min(size-1,4*1024**2-1)),(max(0,size-2*1024**2),size-1)]:
    b=get_range(url,start,end);f.seek(start);f.write(b);ranges.append({'start':start,'end':end,'sha256':hashlib.sha256(b).hexdigest()});print(name,start,end,flush=True)
  r=subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-threads','1','-i',str(p),'-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','-y',str(frame)],capture_output=True,text=True,timeout=40)
  if r.returncode or frame.stat().st_size!=720*1280*3: raise ValueError(f'ffmpeg rc={r.returncode} stderr={r.stderr[:500]}')
  result={'camera':name,'source_path':path,'source_url':url,'source_lfs_sha256':item['lfs']['oid'],'source_size':size,'ranges':ranges,'decoded_frame_bytes':frame.stat().st_size,'decoded_rgb_sha256':hashlib.sha256(frame.read_bytes()).hexdigest(),'frame_index':0,'episode_index':0,'timestamp_s':0.0}
  print('OK',name,result['decoded_rgb_sha256'],flush=True);return result
 except Exception as e:print('ERR',name,e,flush=True);return {'camera':name,'error':str(e),'ranges':ranges}
 finally:p.unlink(missing_ok=True)
items=[x for x in json.loads((D/'dataset/tree.json').read_text()) if x.get('path','').endswith('file-000.mp4')]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool: result=list(pool.map(run,items))
(OUT/'provenance.json').write_text(json.dumps(result,indent=2))

if len(result)!=3 or any("error" in r for r in result):
 raise SystemExit("exact three video frame extracts required")
