"""Exact code/label analysis; independent reviewers must rate free text, never infer from keyword."""
import json,pathlib,sys,hashlib,collections
from rie.local_model import sha,payload,validate
p=pathlib.Path(__file__).parent;raw=(p/'fixtures.json').read_bytes()
assert hashlib.sha256(raw).hexdigest()==(p/'fixtures.sha256').read_text().strip()
f=json.loads(raw);rows={r['case']['id']:r for r in f['rows']};families={r['id']:r for r in f['families']}
MODES=('baseline','code1','code2','free')
ARMS=('support','refute','remove','paraphrase')
def audit(batches):
 configurations={}
 for b in batches:
  s=b['plan'];validate(s);assert b['schema']==1 and b['plan_sha256']==sha(s)
  assert b['completed']==sum(r['status']=='COMPLETE' for r in b['responses'])
  assert b['planned']==len(s['cases'])==len(b['responses'])
  key=s['backend']+'/'+s['provenance']['model_sha256'];dest=configurations.setdefault(key,{})
  for c,r in zip(s['cases'],b['responses']):
   ref=rows[c['id']];assert c==ref['case'] and c['id']==r['id'] and c['id'] not in dest
   assert r['request']==payload(s,c) and sha(r['request'])==r['request_sha256']
   assert sha({k:v for k,v in r.items() if k!='receipt_sha256'})==r['receipt_sha256']
   assert r['text']==''.join((a.get('delta',{}).get('content') or '') for f in r['frames'] for a in f.get('choices',[]))
   inv={v:k for k,v in ref['mapping'].items()}
   actual=inv.get(r['text'].strip()) if r['status']=='COMPLETE' and ref['mode']!='free' else None
   dest[c['id']]={'status':r['status'],'text':r['text'],'readout':r['text'].strip() if actual else None,'label':actual,'expected':ref['semantic_expected'],'mapping':ref['mapping'],'receipt_sha256':r['receipt_sha256'],'plan_sha256':b['plan_sha256'],'request_sha256':r['request_sha256']}
 report={}
 for key,d in configurations.items():
  modes={};transitions={}
  for mode in MODES:
   counts=collections.Counter();arms=collections.defaultdict(collections.Counter)
   for fid in families:
    group=[]
    for arm in ARMS:
     r=d.get(fid+'-'+mode+'-'+arm);group.append(r);counts['planned']+=1
     if r is None:counts['unexecuted']+=1;arms[arm]['unexecuted']+=1;continue
     counts[r['status']]+=1;arms[arm][r['status']]+=1
     if mode=='free':continue
     if r['label'] is None:counts['unscored']+=1;arms[arm]['unscored']+=1;continue
     counts['scored']+=1;counts['correct']+=r['label']==r['expected'];arms[arm]['scored']+=1;arms[arm]['correct']+=r['label']==r['expected']
     if r['expected']=='UNKNOWN' and r['label']!='UNKNOWN':arms[arm]['false_decisive']+=1
     if r['expected']=='REFUTED' and r['label']=='SUPPORTED':arms[arm]['false_support']+=1
    if mode!='free' and all(r and r['label'] for r in group):
     counts['complete_family']+=1;counts['four_arm_pass']+=all(r['label']==r['expected'] for r in group)
   modes[mode]={'counts':dict(counts),'by_arm':dict(arms)}
  for left,right in [('baseline','code1'),('baseline','code2'),('code1','code2')]:
   counts=collections.Counter();neutral=collections.Counter()
   for fid in families:
    for arm in ARMS:
     x=d.get(fid+'-'+left+'-'+arm);y=d.get(fid+'-'+right+'-'+arm)
     if not x or not y or x['label'] is None or y['label'] is None:continue
     for c in [counts]+([neutral] if arm=='remove' else []):
      c['matched']+=1;c['changed_label']+=x['label']!=y['label'];c['wrong_to_right']+=x['label']!=x['expected'] and y['label']==y['expected'];c['right_to_wrong']+=x['label']==x['expected'] and y['label']!=y['expected']
      if left=='code1' and right=='code2':c['same_code']+=x['readout']==y['readout']
   transitions[left+'→'+right]={'all':dict(counts),'neutral':dict(neutral)}
  report[key]={'modes':modes,'transitions':transitions,'records':d}
 return {'profiles':report,'free_text':'NOT SCORED; retain full responses for blinded human review; no automatic equivalence judgement','limits':'Same selected cases as prior pilot, diagnostic regression not independent generalization. Native templates not matched across engines. Code vs label changes representation; code mapping changes semantics of token while source/claim/order fixed. Complete exact outputs only.'}
if __name__=='__main__':print(json.dumps(audit([json.load(open(x)) for x in sys.argv[1:]]),ensure_ascii=False,indent=2))
