"""Success of a stored test with both corrections of hub card #317: the whole ring for the sleeve, the force at every physics step.

    python tools/ask_pose/score_again.py results/<test>_ring.csv results/<test>_force.csv

The rows were made with tools/ask_pose/{rescore,substeps}.py of the branch card-316-second-try: the same people and code, run again.
"""
import csv,math,sys
U={(r['person'],r['how']):r for r in csv.DictReader(open(sys.argv[1]))}
T={}
for f in sys.argv[2:]:
    for r in csv.DictReader(open(f)): T[r['person'],r['how']]=r
print('scored rows',len(U),'force rows',len(T),'missing',len(U.keys()-T.keys()),'errors',sum(bool(r['error']) for r in T.values()))
G={}
for k,u in U.items():
    t=T.get(k)
    if t is None: continue
    bad=bool(u['error'] or t['error']); F=float
    hard=lambda c:not bad and F(t[c])>F(t['limit_n'])
    G.setdefault(k[1].split(' | ')[0],{})[k[0]]=dict(stored=not bad and F(u['up_end'])>=.6 and not hard('peak_n'),ring=not bad and F(u['up_ring'])>=.6 and not hard('peak_n'),both=not bad and F(u['up_ring'])>=.6 and not hard('peak_every_n'),strict=not bad and F(u['up_cross'])>=.6 and not hard('peak_every_n'),hard=hard('peak_n'),hard_every=hard('peak_every_n'))
n=lambda g,c:'%.0f %% (%d)'%(100*sum(v[c] for v in g.values())/len(g),sum(v[c] for v in g.values()))
for h,g in G.items(): print('%-42s of %d | as published %s | ring %s | ring and every step %s | stricter place %s | too hard %s -> %s'%(h,len(g),*(n(g,c) for c in ('stored','ring','both','strict','hard','hard_every'))))
def p(a,b):
    m=a+b; return min(1.,2*sum(math.comb(m,i) for i in range(min(a,b)+1))/2**m) if m else 1.
new=next(h for h in G if h.startswith('realistic robot') and 'never' not in h)
for h,g in G.items():
    if h==new: continue
    for c in ('both','hard_every'):
        a=sum(G[new][k][c] and not g[k][c] for k in g if k in G[new]); b=sum(g[k][c] and not G[new][k][c] for k in g if k in G[new]); print('  new against %-36s %-10s more %d, fewer %d, p = %.2g'%(h,c,a,b,p(a,b)))
old=next(h for h in G if h.startswith('old robot, averages')); sl={k[0]:k[1].partition(' | ')[2] or 'usual' for k in U}
if len(set(sl.values()))>1:
    for s in sorted(set(sl.values())): print('  %-9s'%s,', '.join('%s %s'%(w,n({q:G[h][q] for q in G[h] if sl[q]==s},'both')) for w,h in [('old',old),('new',new)]+[(h,h) for h in G if h not in (old,new)]))
