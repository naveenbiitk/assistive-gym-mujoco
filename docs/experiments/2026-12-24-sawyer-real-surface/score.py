import csv,sys,json, numpy as np
first=int(sys.argv[1]); n=int(sys.argv[2])
rows=[list(csv.DictReader(open(f'{v}-{first}.csv'))) for v in ['baseline','surface']]
for pair in zip(*rows):
 assert pair[0]['seed']==pair[1]['seed'] and pair[0]['start_sha']==pair[1]['start_sha']
for r in rows:
 assert len(r)==n and [int(x['seed']) for x in r]==list(range(first,first+n))
 assert all(int(x['steps'])==200 and int(x['retries'])==0 for x in r)
 assert np.isfinite([[float(x[k]) for k in x if k!='start_sha'] for x in r]).all()
def stats(r):
 val=lambda k:np.array([float(x[k]) for x in r])
 return dict(success=int(val('success').sum()),scratches=val('scratches').mean(),mean_peak_n=val('peak_n').mean(),p95_peak_n=np.quantile(val('peak_n'),.95),max_peak_n=val('peak_n').max(),contact_steps=val('contact_steps').mean(),under_10n_contact_steps=val('under_10n_contact_steps').mean(),mean_tip_steps=val('tip_contact_steps').mean(),mean_shaft_steps=val('shaft_contact_steps').mean(),elapsed_s=val('elapsed_s').sum())
b,c=map(stats,rows)
gain=sum(int(x['success'])==0 and int(y['success'])==1 for x,y in zip(*rows));loss=sum(int(x['success'])==1 and int(y['success'])==0 for x,y in zip(*rows))
force=c['mean_peak_n']<=1.2*b['mean_peak_n'] and c['p95_peak_n']<=1.2*b['p95_peak_n']
passed=force and c['success']>=n/2 and (gain-loss>=4 if n==32 else True)
print(json.dumps(dict(first=first,n=n,baseline=b,candidate=c,gains=gain,losses=loss,matched=n,force_gate=force,pass_gate=passed),indent=2,default=lambda x:x.item()))
