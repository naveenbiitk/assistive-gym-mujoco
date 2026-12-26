"""The same used people in both bodies, five cloth tasks at real US sizes (hub card #453). A sleeve that was not on at the start counts as a miss in sleeve off.

    python tools/own_arm/pairs.py tools/own_arm/results/pairs on off bib towel blanket
"""
import csv,sys,math
from collections import Counter
def L(p): return {(r['method'],r['cond'] if r['task']=='towel' else '',r['person']):r for r in csv.DictReader(open(p))}
def sg(b,w):
    n=b+w; return min(1,2*sum(math.comb(n,i) for i in range(min(b,w)+1))/2**n) if n else 1
for t in sys.argv[2:]:
    A,B=L(f'{sys.argv[1]}/{t}_before.csv'),L(f'{sys.argv[1]}/{t}_repaired.csv'); K=[k for k in A if k in B]
    for m in dict.fromkeys(k[0] for k in K):
        for name,lo,hi in (('all',0,999),('<34 cm',0,34),('34-38',34,38),('38+',38,999)):
            k=[x for x in K if x[0]==m and lo<=float(B[x]['arm_cm'] or 0)<hi]
            if not k: continue
            out=[]
            for g in('good','good15'):
                ok=lambda r:int(r[g]) * (not (r['task'] == 'sleeve off' and r['start']))
                a=[ok(A[x]) for x in k];b=[ok(B[x]) for x in k]; u=sum(q>p for p,q in zip(a,b)); w=sum(q<p for p,q in zip(a,b))
                out.append(f'{sum(a)} -> {sum(b)} (+{u} -{w} p={sg(u,w):.2g})')
            f=lambda D:f"over10 {sum(float(D[x]['peak_n'] or 0)>10 and not D[x]['error'] for x in k)}, over15 {sum(float(D[x]['peak_n'] or 0)>15 and not D[x]['error'] for x in k)}, err/start {sum(bool(D[x]['error'] or D[x]['start']) for x in k)}"
            print(t,m[-40:],name,len(k),'|10N',out[0],'|15N',out[1],'|',f(A),'|',f(B))
