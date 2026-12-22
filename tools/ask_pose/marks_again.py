"""The plans' own marks, run on the re-scored rows: once with the benchmark's up_end, once with the corrected up_ring, once with the stricter up_cross."""
import csv,sys,tempfile,os
sys.path.insert(0,os.getcwd())
from tools.ask_pose import whole
rows=list(csv.DictReader(open(sys.argv[1]))); f=dict(sleeves=whole.sleeves_marks,realistic=whole.realistic_marks)[sys.argv[2]]
for k in ('up_end','up_ring','up_cross'):
    with tempfile.NamedTemporaryFile('w',newline='',suffix='.csv',delete=False) as t:
        w=csv.DictWriter(t,list(rows[0])); w.writeheader()
        for r in rows: w.writerow(dict(r,up_end=r[k]))
    print('=====',k); f(t.name); os.unlink(t.name)
