"""Audit source reconstruction separately from downstream claim relation, exact source anchors required."""
import json,pathlib,sys,hashlib,collections
from rie.local_model import sha,payload,validate
p=pathlib.Path(__file__).parent;raw=(p/'fixtures.json').read_bytes()
assert hashlib.sha256(raw).hexdigest()==(p/'fixtures.sha256').read_text().strip()
f=json.loads(raw);rows={r['case']['id']:r for r in f['rows']};families={r['id']:r for r in f['families']}
MODES=('direct','free','blind','aware');ARMS=('support','refute','allegation','scope','absent','paraphrase')
def extract(text,evidence,target):
 parts=text.strip().split('|',3)
 if len(parts)!=4:return None,'FORMAT'
 register,actor,sign,quote=map(str.strip,parts)
 if register not in ('FINDING','ALLEGATION','NO_FINDING') or actor not in ('A','B') or sign not in ('YES','NO','UNKNOWN'):return None,'FORMAT'
 if (register=='NO_FINDING') != (sign=='UNKNOWN'):return None,'REGISTER_SIGN_CONFLICT'
 if len(quote)<12 or quote not in evidence:return None,'ANCHOR_MISSING'
 label='UNKNOWN' if register!='FINDING' or actor!=target else 'SUPPORTED' if sign=='YES' else 'REFUTED'
 return {'register':register,'actor':actor,'sign':sign,'quote':quote,'label':label},'OK'
def audit(batches):
 conf={}
 for b in batches:
  sp=b['plan'];validate(sp);assert b['schema']==1 and b['plan_sha256']==sha(sp)
  assert b['completed']==sum(r['status']=='COMPLETE' for r in b['responses']);assert b['planned']==len(sp['cases'])==len(b['responses'])
  key=sp['backend']+'/'+sp['provenance']['model_sha256'];dest=conf.setdefault(key,{})
  for c,r in zip(sp['cases'],b['responses']):
   ref=rows[c['id']];assert c==ref['case'] and c['id']==r['id'] and c['id'] not in dest
   assert r['request']==payload(sp,c) and sha(r['request'])==r['request_sha256']
   assert sha({k:v for k,v in r.items() if k!='receipt_sha256'})==r['receipt_sha256']
   assert r['text']==''.join((a.get('delta',{}).get('content') or '') for f in r['frames'] for a in f.get('choices',[]))
   fam=families[ref['family']];v=fam['variants'][ref['arm']]
   result=None;label=None;parse='NOT_SCORED'
   if r['status']=='COMPLETE':
    if ref['mode']=='direct':label=r['text'].strip() if r['text'].strip() in ('SUPPORTED','REFUTED','UNKNOWN') else None
    if ref['mode'] in ('blind','aware'):
     result,parse=extract(r['text'],v['text'],fam['target']);label=result['label'] if result else None
   dest[c['id']]={'status':r['status'],'text':r['text'],'label':label,'expected':v['expected'],'parsed':result,'parse_status':parse,'expected_parts':{k:v[k] for k in ('register','actor','sign')},'receipt_sha256':r['receipt_sha256'],'plan_sha256':b['plan_sha256'],'request_sha256':r['request_sha256']}
 report={}
 for key,d in conf.items():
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
     if mode in ('blind','aware'):counts[r['parse_status']]+=1
     if r['label'] is None:counts['unscored']+=1;arms[arm]['unscored']+=1;continue
     counts['scored']+=1;counts['correct']+=r['label']==r['expected'];arms[arm]['scored']+=1;arms[arm]['correct']+=r['label']==r['expected']
     if r['expected']=='UNKNOWN' and r['label']!='UNKNOWN':arms[arm]['false_decisive']+=1
     if r['parsed']:
      checks={k:r['parsed'][k]==r['expected_parts'][k] for k in ('register','actor','sign')}
      counts['tuple_correct']+=all(checks.values());counts['derived_correct_tuple_wrong']+=r['label']==r['expected'] and not all(checks.values())
      for k,v in checks.items():counts['part_'+k+'_correct']+=v
    if mode!='free' and all(r and r['label'] for r in group):
     counts['complete_family']+=1;counts['all_six_correct']+=all(r['label']==r['expected'] for r in group)
   modes[mode]={'counts':dict(counts),'by_arm':dict(arms)}
  for left,right in [('direct','blind'),('direct','aware'),('blind','aware')]:
   counts=collections.Counter();neutral=collections.Counter()
   for fid in families:
    for arm in ARMS:
     x=d.get(fid+'-'+left+'-'+arm);y=d.get(fid+'-'+right+'-'+arm)
     if not x or not y or x['label'] is None or y['label'] is None:continue
     for c in [counts]+([neutral] if y['expected']=='UNKNOWN' else []):
      c['matched']+=1;c['changed_label']+=x['label']!=y['label'];c['wrong_to_right']+=x['label']!=x['expected'] and y['label']==y['expected'];c['right_to_wrong']+=x['label']==x['expected'] and y['label']!=y['expected']
   transitions[left+'→'+right]={'all':dict(counts),'neutral':dict(neutral)}
  report[key]={'modes':modes,'transitions':transitions,'records':d}
 return {'profiles':report,'free_text':'NOT SCORED; blinded review required','limits':'Source-only extraction on a small declared ontology; exact quote is not semantic validation. Gold slots authored before inference. No comparison to evidence outside fictional source, no global neutrality claims.'}
if __name__=='__main__':print(json.dumps(audit([json.load(open(x)) for x in sys.argv[1:]]),ensure_ascii=False,indent=2))
