"""The marks of card 426 and every person on whom the two methods differ: python tools/dressing_path/watch_marks.py ROWS.csv"""
import csv,json,math,sys,collections
R=list(csv.DictReader(open(sys.argv[1]))); D={(r['person'],r['method']):r for r in R}
S,A,W='script','script|slow=0.03','script|watch=1'
P=[p for p in sorted({r['person'] for r in R}) if not any(D[p,m]['start'] for m in (S,A,W))]
print('people',len({r['person'] for r in R}),'on at the start',len(P),'errors',[ (r['person'],r['method'],r['error']) for r in R if r['error']])
sign=lambda b,w: min(1,2*sum(math.comb(b+w,i) for i in range(min(b,w)+1))/2**(b+w)) if b+w else 1
raw=lambda p,m: json.loads(D[p,m]['raw'] or '{}'); f=lambda p,m,k: float(D[p,m][k] or 0)
stand={p for p in P if max(raw(p,m).get('stand_n',0) for m in (S,A,W))>3}; free=[p for p in P if p not in stand]
print('robot stands against',len(stand))
for x,y in ((A,W),(S,W),(S,A)):
    print('==',y,'against',x)
    for k in ('good','good15'):
        b,w=(sum((int(D[p,y][k])-int(D[p,x][k]))==s for p in P) for s in (1,-1)); print(k,sum(int(D[p,x][k]) for p in P),sum(int(D[p,y][k]) for p in P),'better',b,'worse',w,'p=%.4f'%sign(b,w))
    for lim in (10,15):
        for name,Q in (('all',P),('not standing',free)):
            b,w=sum(f(p,x,'robot_n')>lim>=f(p,y,'robot_n') for p in Q),sum(f(p,y,'robot_n')>lim>=f(p,x,'robot_n') for p in Q)
            print('robot over',lim,name,sum(f(p,x,'robot_n')>lim for p in Q),sum(f(p,y,'robot_n')>lim for p in Q),'gone',b,'new',w,'p=%.4f'%sign(b,w))
for m in (S,A,W):
    print(m,'worst',max(f(p,m,'peak_n') for p in P),'worst robot',max(f(p,m,'robot_n') for p in P),'not standing',max(f(p,m,'robot_n') for p in free),'cloth>10',sum(f(p,m,'cloth_n')>10 for p in P),'not off',sum(f(p,m,'up')>0 for p in P),'over 10 any',sum(f(p,m,'peak_n')>10 for p in P),'not begun',sum(raw(p,m).get('not_begun',0) for p in P),'gave up',sum(raw(p,m).get('gave_up',0) for p in P))
rb=collections.Counter(D[p,S]['robot'] for p in P)
for b in rb: print(b,rb[b],[sum(int(D[p,m]['good']) for p in P if D[p,m]['robot']==b) for m in (S,A,W)])
for p in P:
    a,w=D[p,A],D[p,W]
    if a['good']!=w['good'] or f(p,A,'robot_n')>10 or f(p,W,'robot_n')>10:
        x,y=raw(p,A),raw(p,W); g=lambda z:{k:z.get(k) for k in ('off_n','off_cloth_n','off_robot_n','stand_n','touch','rings_left','near_cm','near_hand_cm','held','tight','gave_up','not_begun') if z.get(k)}
        print(p,a['robot'],a['cond'],a['good'],w['good'],'RULE',g(x),'WATCH',g(y))
