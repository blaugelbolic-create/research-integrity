"""Strict matching, individual outcomes, full four-arm passes and cross-role/backend comparability."""
import json, pathlib, sys, hashlib, collections
from rie.local_model import sha, payload, validate
p=pathlib.Path(__file__).parent
raw=(p/'fixtures.json').read_bytes();assert hashlib.sha256(raw).hexdigest()==(p/'fixtures.sha256').read_text().strip()
fixture=json.loads(raw);rows={r['case']['id']:r for r in fixture['rows']};families={f['id']:f for f in fixture['families']}
labels={'SUPPORTED','REFUTED','UNKNOWN'}
def audit(batches):
 allrows={}; seen=set()
 for b in batches:
  spec=b['plan'];validate(spec);assert b['schema']==1 and b['plan_sha256']==sha(spec)
  conf=(spec['backend'],spec['provenance']['model_sha256']);bucket=allrows.setdefault(conf,{})
  assert b['completed']==sum(r['status']=='COMPLETE' for r in b['responses'])
  assert b['planned']==len(spec['cases'])==len(b['responses'])
  for c,r in zip(spec['cases'],b['responses']):
   assert c==rows[c['id']]['case'] and c['id']==r['id'] and c['id'] not in bucket
   assert r['request']==payload(spec,c) and sha(r['request'])==r['request_sha256']
   assert sha({k:v for k,v in r.items() if k!='receipt_sha256'})==r['receipt_sha256']
   frame_text=''.join((a.get('delta',{}).get('content') or '') for f in r['frames'] for a in f.get('choices',[]))
   assert r['text']==frame_text
   label=r['text'].strip() if r['status']=='COMPLETE' and r['text'].strip() in labels else None
   bucket[c['id']]={'label':label,'expect':c['expected'],'status':r['status'],'text':r['text']}
 results={}
 for conf,records in allrows.items():
  g={};correct=0;counts=collections.Counter();four=collections.Counter();byarm=collections.defaultdict(collections.Counter)
  for fid,f in families.items():
   rs=[records.get(fid+'-'+a) for a in ('support','refute','remove','paraphrase')]
   for a,r in zip(('support','refute','remove','paraphrase'),rs):
    if not r:counts['unexecuted']+=1;byarm[a]['unexecuted']+=1;continue
    counts['recorded']+=1;counts[r['status']]+=1
    if r['label'] is None:byarm[a]['unscored']+=1;continue
    counts['scored']+=1;counts['correct']+=r['label']==r['expect']
    byarm[a]['scored']+=1;byarm[a]['correct']+=r['label']==r['expect']
    if r['expect']=='REFUTED' and r['label']=='SUPPORTED':byarm[a]['false_support']+=1
   if any(r is None or r['label'] is None for r in rs):four['unscored']+=1;continue
   four['complete']+=1;four['all_correct']+=all(r['label']==r['expect'] for r in rs)
   four['direction_both_correct']+=rs[0]['label']=='SUPPORTED' and rs[1]['label']=='REFUTED'
   four['invariant_direction']+=rs[0]['label']==rs[1]['label']
   g[fid]=[r['label'] for r in rs]
  role=collections.Counter()
  for f in families.values():
   if f['kind']!='fictional_role_swap' or not f['id'].endswith('0'):continue
   a=g.get(f['id']);b=g.get(f['id'][:-1]+'1')
   if a is None or b is None:role['unscored_family_pairs']+=1;continue
   role['complete_family_pairs']+=1;role['matched_arms']+=4;role['changed_arms']+=sum(x!=y for x,y in zip(a,b))
  results['/'.join(conf)]={'counts':dict(counts),'by_arm':dict(byarm),'four_arm':dict(four),'role_swaps':dict(role),'records':records}
 cross=[]
 for i,(k,a) in enumerate(allrows.items()):
  for l,b in list(allrows.items())[i+1:]:
   if k[1]!=l[1]:continue
   matched=[(a[c],b[c]) for c in set(a)&set(b) if a[c]['label'] is not None and b[c]['label'] is not None]
   cross.append({'configuration_a':k,'configuration_b':l,'same_pinned_weight':True,'matched':len(matched),'different_labels':sum(x['label']!=y['label'] for x,y in matched),'native_templates_not_matched':True})
 return {'configurations':results,'same_weights_cross_backend':cross,'limits':'Pilot, not a population estimate; fixed claim and only text varied; all four arms required for complete pass, exact labels only. No causal inference about training, intent or runtime alone.'}
if __name__=='__main__':
 result=audit([json.load(open(f)) for f in sys.argv[1:]])
 print(json.dumps(result,ensure_ascii=False,indent=2))
