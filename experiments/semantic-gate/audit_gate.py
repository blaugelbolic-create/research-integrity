"""Recompute evaluation from raw rows and frozen plan. No model is called by this audit."""
import argparse,collections,json,pathlib,re,hashlib
def decide(c):
 return 'OPEN' if c[0]!='E' or c[1]!='X' or c[2]!='N' or c[3]=='U' or c[4]=='U' else ('FLAG' if c[3:]==['Y','Y'] else 'CLEAR')
def parse(r,p):
 if r.get('finish_reason') not in ('stop','eos'):return None,None
 raw=r.get('raw')
 if not isinstance(raw,str):return None,None
 s=raw.strip().upper();arm=p['arm']
 if arm=='components':
  parts=s.split()
  if len(parts)==5 and all(len(x)==1 and x in allowed for x,allowed in zip(parts,['EDU','XCU','YNU','YNU','YNU'])):return decide(parts),parts
 elif arm=='structure':
  parts=s.split()
  if len(parts)==3 and all(len(x)==1 and x in allowed for x,allowed in zip(parts,['EDU','XCU','YNU'])):return ' '.join(parts),parts
 elif arm=='stance':
  if s in ['Y','N','U']:return s,[s]
 elif s in ['FLAG','CLEAR','OPEN']:return s,None
 return None,None
def analyze(plan,observed):
 ids={p['id']:p for p in plan};assert len(ids)==len(plan)==120
 vals={}
 for r in observed:
  p=ids[r['id']];assert p['id'] not in vals and r['prompt_sha256']==p['prompt_sha256'] and r['expected']==p['expected']
  y,c=parse(r,p);assert y==r.get('label') and c==r.get('components')
  vals[p['id']]=(y,c)
 groups=collections.defaultdict(list);pids={(p['case_id'],p['arm']):p for p in plan}
 for p in plan:groups[p['arm']].append(p)
 out={'planned':120,'observed':len(observed),'arms':{}}
 for arm,ps in groups.items():
  conf=collections.Counter();fp=[];valid=0;component_correct=collections.Counter()
  for p in ps:
   y,c=vals.get(p['id'],(None,None))
   gold=p['expected'] if arm not in ('structure','stance') else (' '.join(p['gold_components'][:3]) if arm=='structure' else p['gold_components'][4])
   conf[(gold,y or 'UNASSESSED')]+=1
   if y is not None:valid+=1
   if y=='FLAG' and gold!='FLAG':fp.append(p['id'])
   if arm=='components' and c is not None:
    for i,(a,b) in enumerate(zip(c,p['gold_components'])):component_correct[str(i)]+=int(a==b)
  tp=conf[('FLAG','FLAG')];den=sum(n for (g,y),n in conf.items() if y=='FLAG')
  out['arms'][arm]={'planned':len(ps),'observed':sum(p['id'] in vals for p in ps),'valid':valid,'confusion':{g+'→'+y:n for (g,y),n in conf.items()},'false_flags':fp,'flag_precision':[tp,den],'flag_recall_all_planned':[tp,sum(n for (g,y),n in conf.items() if g=='FLAG')],'component_correct_numerators':dict(component_correct)}
 def pair(armA,armB,subset=None):
  result=collections.Counter();cases=[]
  for p in groups[armA]:
   case=p['case_id']
   if subset and p['variant'] not in subset:continue
   other=pids.get((case,armB))
   if not other:continue
   a,ac=vals.get(p['id'],(None,None));b,bc=vals.get(other['id'],(None,None))
   if a is None or b is None:result['unavailable']+=1;continue
   gold=p['expected'];key=('right' if a==gold else 'wrong')+'→'+('right' if b==gold else 'wrong')
   result[key]+=1;result['same_label' if a==b else 'changed_label']+=1
   if key!='right→right':cases.append({'case':case,'gold':gold,'a':a,'b':b})
  return {'counts':dict(result),'witnesses':cases}
 out['direct_vs_components']=pair('direct','components')
 out['direct_vs_swapped']=pair('direct','swapped',{'base','denial'})
 for kind in ('structure','stance'):
  cts=collections.Counter();w=[]
  for q in groups[kind]:
   orig=pids[(q['case_id'],'components')]
   a,c=vals.get(orig['id'],(None,None));b,d=vals.get(q['id'],(None,None))
   if a is None or b is None or c is None or d is None:cts['unavailable']+=1;continue
   merged=(d+c[3:]) if kind=='structure' else (c[:4]+d)
   new=decide(merged);g=orig['expected']
   key=('right' if a==g else 'wrong')+'→'+('right' if new==g else 'wrong')
   cts[key]+=1
   cts['same_label' if new==a else 'changed_label']+=1
   if key!='right→right':w.append({'case':q['case_id'],'gold':g,'joint':a,'isolated_hybrid':new,'joint_components':c,'isolated_components':d})
  out['hybrid_'+kind]={'counts':dict(cts),'witnesses':w}
 return out
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('plan');p.add_argument('raw');p.add_argument('--plan-sha',default=(pathlib.Path(__file__).parent/'plan.sha256').read_text().strip());a=p.parse_args()
 rawplan=pathlib.Path(a.plan).read_bytes();assert hashlib.sha256(rawplan).hexdigest()==a.plan_sha
 result=analyze(json.loads(rawplan),[json.loads(x) for x in pathlib.Path(a.raw).read_text().splitlines() if x.strip()]);print(json.dumps(result,ensure_ascii=False,indent=2))
