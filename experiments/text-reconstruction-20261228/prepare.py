"""Pinned data; original text local only. Freeze independent holdout before evaluation."""
import argparse, collections, hashlib, json
from pathlib import Path
import pyarrow.parquet as pq
p=argparse.ArgumentParser()
p.add_argument('dataset',type=Path);p.add_argument('--split',choices=['dev','holdout'],required=True)
a=p.parse_args()
digest=hashlib.sha256(a.dataset.read_bytes()).hexdigest()
assert digest=='03305265ef072de219cb10718366d652734bcd0e5ca615c22d3f6d726246475c'
rows=pq.read_table(a.dataset).to_pylist(); g=collections.defaultdict(list)
for i,r in enumerate(rows):g[str(r['depth'])+'|'+r['family']].append((i,r))
sel=[];dev=[]
def ranked(xs,seed):
 return sorted(xs,key=lambda ir:hashlib.sha256((seed+str(ir[0])+":"+ir[1]["id"]).encode()).hexdigest())
for k,v in sorted(g.items()):
 d=ranked(v,'RIE-structured-PW-20261227:')[:8]
 dev.extend(i for i,_ in d)
 exclude=set(i for i,_ in d)
 use=d if a.split=='dev' else ranked([x for x in v if x[0] not in exclude],'RIE-text-20261228:')[:24]
 sel.extend({**r,'row':i} for i,r in use)
assert len({r['row'] for r in sel})==len(sel)
if a.split=='holdout':assert not set(dev).intersection(r['row'] for r in sel)
Path('/tmp/rie-pw-'+a.split+'.json').write_text(json.dumps({'split':a.split,'sha256':digest,'selected':sel}))
print(a.split,len(sel),sum(len(r['questions']) for r in sel))
