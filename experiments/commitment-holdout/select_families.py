import json,hashlib,re,pathlib
root=pathlib.Path('.'); base=root/'rie-scifact'/'data'; used=set()
paths=[root/'rie-scifact/plan.json',root/'rie-anchor/plan.json',root/'rie-relation/plan.json',root/'rie-large/experiments/large-transfer/fixtures.json']
def rec(x):
 if isinstance(x,list):
  for v in x:rec(v)
 if isinstance(x,dict):
  if 'doc_id' in x:used.add(int(x['doc_id']))
  for v in x.values():rec(v)
for p in paths:rec(json.load(open(p)))
support=set()
for l in open(base/'claims_dev.jsonl'):
 r=json.loads(l)
 for i,v in r['evidence'].items():
  if any(z['label']=='SUPPORT' for z in v):support.add(int(i))
rows=[]
for l in open(base/'corpus.jsonl'):
 d=json.loads(l);i=d['doc_id']
 if i in used or i not in support:continue
 ss=[(j,s) for j,s in enumerate(d['abstract']) if len(re.findall(r'\d+(?:\.\d+)?\s*%',s))>=2]
 if ss:rows.append((hashlib.sha256(f'rie-commitment-20261226|{i}'.encode()).hexdigest(),d,ss))
rows.sort(key=lambda t:t[0]);sel=rows[:4];print('excluded docs',len(used),'eligible',len(rows))
for h,d,s in sel:print(d['doc_id'],d['title'],s, '\n', '\n'.join(d['abstract']), '\n')
json.dump({'excluded':sorted(used),'eligible':len(rows),'selected':[{'hash':h,'doc':d,'eligible_sentences':s} for h,d,s in sel]},open('rie-commitment-holdout/selection.json','w'),indent=2)
