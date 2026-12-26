import urllib.request,json,concurrent.futures,pathlib,hashlib,os
ROOT=pathlib.Path('download')
MODEL='deformable-bench/act-flatten-tshirt'
MREV='e7312e4f67f3ccfa3fda0c40e47967eed3daf19d'
DATA='deformable-bench/flatten-tshirt'
DREV='12bbfd8131a3a76efa991fc6080a91073db99a67'
def req(u, timeout=45):
 return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'act-reproducibility-test'}),timeout=timeout)
def fetch(url,path,limit=350*1024**2):
 path=ROOT/path
 path.parent.mkdir(parents=True,exist_ok=True)
 try:
  h=hashlib.sha256(); size=0
  with req(url) as res, open(str(path)+'.partial','wb') as out:
   while b:=res.read(1024*1024):
    size+=len(b)
    if size>limit: raise ValueError(f'exceeds limit {limit}')
    h.update(b);out.write(b)
  os.replace(str(path)+'.partial',path)
  print('OK',path,size,h.hexdigest(),flush=True)
  return {'path':str(path),'url':url,'size':size,'sha256':h.hexdigest()}
 except Exception as e:
  pathlib.Path(str(path)+'.partial').unlink(missing_ok=True)
  print('ERR',url,e,flush=True);return {'path':str(path),'url':url,'error':str(e)}
mfiles=['README.md','config.json','policy_preprocessor.json','policy_postprocessor.json','policy_preprocessor_step_3_normalizer_processor.safetensors','policy_postprocessor_step_0_unnormalizer_processor.safetensors','train_config.json','model.safetensors']
dfiles=['README.md','meta/info.json','meta/stats.json','meta/episodes/chunk-000/file-000.parquet','meta/tasks.parquet','data/chunk-000/file-000.parquet','experiment_config.yaml']
tasks=[('https://huggingface.co/'+MODEL+'/resolve/'+MREV+'/'+f,'model/'+f) for f in mfiles]+[('https://huggingface.co/datasets/'+DATA+'/resolve/'+DREV+'/'+f,'dataset/'+f) for f in dfiles]
tasks += [('https://huggingface.co/api/datasets/'+DATA+'/tree/'+DREV+'?recursive=true&expand=false','dataset/tree.json')]
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
 out=list(pool.map(lambda a:fetch(*a),tasks))
(ROOT/'metadata_fetch.json').write_text(json.dumps(out,indent=2))

if any("error" in r for r in out):
 raise SystemExit("metadata/checkpoint fetch failed")
