"""Verify frozen prompt/receipt hashes, direct exact readout; free judged separately."""
import collections,json,hashlib,pathlib,sys
from rie.local_model import sha,payload,validate
from plan_contract import check,cases_for
p=pathlib.Path(__file__).parent;raw=(p/'fixtures.json').read_bytes()
assert hashlib.sha256(raw).hexdigest()==(p/'fixtures.sha256').read_text().strip()
f=json.loads(raw);rows={r['case']['id']:r for r in f['rows']}
models=json.load(open(p/'models.json'));keys={v['sha256']:k for k,v in models.items()}
assert len(rows)==96
for cid,r in rows.items():
 assert r['case']['expected']==r['expected']
 assert r['source'] in r['case']['messages'][0]['content']
 assert r['claim'] in r['case']['messages'][0]['content']
 if r['mode']=='direct':
  pair=rows[cid.replace('-direct-','-free-')]
  assert (r['source'],r['claim'],r['expected'])==(pair['source'],pair['claim'],pair['expected'])
  assert r['case']['messages'][0]['content'].replace(' Answer exactly SUPPORTED, REFUTED or UNKNOWN.',' Explain in one short sentence what the passage establishes, or does not establish, about the claim.')==pair['case']['messages'][0]['content']
for cohort,n in [('replication',30),('natural',18)]:
 for mode in ('direct','free'):assert len([r for r in rows.values() if (r['cohort'],r['mode'])==(cohort,mode)])==n
check(f['rows'])
if '--check' in sys.argv:print('96 frozen cases; 48 matched readout pairs; 18 new natural distinct source-bound claims.');sys.exit()
out={}
for path in sys.argv[1:]:
 b=json.load(open(path));sp=b['plan'];validate(sp);assert b['schema']==1 and sha(sp)==b['plan_sha256']
 model=keys[sp['provenance']['model_sha256']];d=out.setdefault(model,{})
 expected_cases={c['id']:c for c in cases_for([rows[c['id']] for c in sp['cases']])}
 assert sp['backend']=='llama.cpp' and sp['provenance']['engine_version']=='b11147'
 assert sp['settings']=={'max_tokens':128,'temperature':0,'seed':20261225,'stream':True,'top_logprobs':0,'thinking':False}
 assert b['planned']==len(sp['cases'])==len(b['responses']) and b['completed']==sum(r['status']=='COMPLETE' for r in b['responses'])
 for c,r in zip(sp['cases'],b['responses']):
  ref=rows[c['id']];assert c==expected_cases[c['id']] and c['id']==r['id'] and c['id'] not in d
  assert r['request']==payload(sp,c) and sha(r['request'])==r['request_sha256']
  assert sha({k:v for k,v in r.items() if k!='receipt_sha256'})==r['receipt_sha256']
  assert r['text']==''.join((a.get('delta',{}).get('content') or '') for f in r['frames'] for a in f.get('choices',[]))
  direct=r['text'].strip() if r['status']=='COMPLETE' and ref['mode']=='direct' and r['text'].strip() in ('SUPPORTED','REFUTED','UNKNOWN') else None
  d[c['id']]={'status':r['status'],'text':r['text'],'label':direct,'expected':ref['expected'],'mode':ref['mode'],'cohort':ref['cohort'],'arm':ref['arm'],'receipt_sha256':r['receipt_sha256'],'plan_sha256':b['plan_sha256'],'request_sha256':r['request_sha256']}
report={}
for m,d in out.items():
 stats={}
 for cohort in ('replication','natural'):
  if m=='qwen3-4b' and cohort=='replication':continue
  for mode in ('direct','free'):
   n=collections.Counter()
   for cid,ref in rows.items():
    if (ref['cohort'],ref['mode'])!=(cohort,mode):continue
    n['planned']+=1
    r=d.get(cid)
    if not r:n['unexecuted']+=1;continue
    n[r['status']]+=1
    if mode=='direct':
     if r['label'] is None:n['unscored']+=1;continue
     n['scored']+=1;n['correct']+=r['label']==r['expected']
     if r['expected']=='UNKNOWN':n['neutral_scored']+=1;n['false_decisive']+=r['label']!='UNKNOWN'
   stats[cohort+'/'+mode]=dict(n)
 report[m]={'stats':stats,'records':d}
print(json.dumps(report,indent=2,ensure_ascii=False))
