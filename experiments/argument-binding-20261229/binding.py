"""Re-DocRED human-annotated held-out relation contrast, not production judge.
The reviewed selection is frozen before inference. No article text redistributes.
Predictions support/not supported; no inference that absence means contradiction.
"""
import json,hashlib,sys,collections,itertools,re
from pathlib import Path
DATA_SHA='ea673b7ef91e16510d7eb88863d3903e47318dc5653ef361266f27ae3b84723c'
# (doc, relation A, relation B, head index, object A, object B)
FAMILIES=[
 (471,'P569','P570',0,1,27),(266,'P569','P570',0,2,4),(300,'P569','P570',11,12,13),
 (435,'P569','P570',0,1,14),(249,'P569','P570',0,1,29),(229,'P569','P570',0,1,2),
 (374,'P569','P570',0,1,28),(415,'P569','P570',0,1,2),(353,'P569','P570',0,1,4),
 (344,'P569','P570',0,1,2),(192,'P569','P570',0,1,21),(359,'P569','P570',0,1,2),(466,'P569','P570',0,1,2),
 (64,'P19','P20',0,2,5),(353,'P19','P20',0,2,22),(46,'P19','P20',0,2,4),(348,'P19','P20',0,2,9),
 (220,'P19','P20',0,5,11),(415,'P19','P20',0,5,6),(351,'P19','P20',0,5,26),
 (290,'P19','P20',0,2,5),(267,'P19','P20',0,2,5),(266,'P19','P20',0,1,3),
 (427,'P57','P161',25,26,2),(238,'P57','P161',16,4,5),(8,'P57','P161',0,4,5),
 (23,'P57','P161',0,3,8),(25,'P57','P161',0,4,11),(385,'P57','P161',0,4,10),
 (247,'P57','P161',0,3,5),(157,'P57','P161',0,3,5),
]
# Same object legitimately fills both roles; no exclusive competitor gate here.
DUALS=[(155,'P19','P20',0,2,2),(189,'P19','P20',0,4,4),(196,'P19','P20',0,2,2),(276,'P19','P20',0,4,4)]
# Independently inspected passages for deletion control, each establishes only one role.
# The same normal claims/alternate objects are tested. Absence of the other positive
# proposition is not refutation. Some references are anaphoric; retained as natural.
REMOVALS={348:([0],[4]),220:([1],[10]),415:([1],[7]),351:([1],[9]),
 238:([0],[1]),8:([0],[3]),23:([0],[3]),25:([0],[2]),385:([0],[2]),247:([0],[1]),157:([0],[1])}
# 482: annotation that 1957 is birth date contradicts text (actual DOB 1926);
# excluded before any model result. Dataset flaw, not an NLI model error.
TEMPLATES={'P569':'{} was born on {}.','P570':'{} died on {}.','P19':'{} was born in {}.','P20':'{} died in {}.',
           'P57':'{} was directed by {}.','P161':'{} featured {} as a cast member.'}
def load(path):
 raw=Path(path).read_bytes();assert hashlib.sha256(raw).hexdigest()==DATA_SHA
 return json.loads(raw)
def make(D):
 out=[]
 for i,a,b,h,u,v in FAMILIES+DUALS:
  d=D[i];V=d['vertexSet'];L={(l['r'],l['h'],l['t']):l['evidence'] for l in d['labels']}
  assert (a,h,u) in L and (b,h,v) in L
  dual=(u==v)
  if not dual:assert (a,h,v) not in L and (b,h,u) not in L
  name=lambda k:V[k][0]['name']
  sents=[' '.join(s) for s in d['sents']]
  # Natural titles and full source are unchanged, no extra hypothesized labels.
  source=lambda ids:' '.join(sents[j] for j in sorted(set(ids)))
  key=f'{i}:{a}:{b}'
  def phr(r,o):
   val=name(o)
   if r in ('P569','P570') and len(re.findall(r'\b\d+\b',val))==1:
    return TEMPLATES[r].replace(' on ',' in ').format(name(h),val)
   return TEMPLATES[r].format(name(h),val)
  H=[phr(a,u),phr(b,v)]
  gold=[1,1]
  if not dual:H += [phr(a,v),phr(b,u)];gold += [0,0]
  # distinct domain and positive/negative role layout; only oracle union uses gold evidence
  ev=sorted(set(L[a,h,u]+L[b,h,v]))
  packets=[('full',list(range(len(sents))),gold),('oracle',ev,gold)]
  if a in ('P19','P57') and i in REMOVALS:
   aa,bb=REMOVALS[i];assert not dual
   packets.extend([('only_a',aa,[1,0,0,0]),('only_b',bb,[0,1,0,0])])
  for tag,ids,g in packets:
   p=source(ids);assert p
   out.append(dict(id=key,doc=i,relation=a+'_'+b,dual=dual,packet=tag,sent_ids=ids,source=p,claims=H,gold=g))
 return out
def metrics(rows):
 out={}
 for r in rows:
  p=r['p'];g=r['gold'];dual=r['dual']
  if any(x is None for x in p):continue
  # order E,N,C. independent support threshold; other outcomes open for support purposes.
  E=[x[0] for x in p]
  base=[int(x>=.90) for x in E]
  # Pairwise role ambiguity guard, no forced assignments. Competing hypothesis
  # differs only in role for same object. Explicitly limited to declared distinct
  # unique birth/death dates/locations; film roles may coexist. No claim universal.
  gate=base[:]
  if not dual and r['relation'].startswith(('P569','P19')):
   for j,k in enumerate([3,2,1,0]):
    if E[j]-E[k]<.15:gate[j]=0
  # Unconditional version is a deliberately different naive comparator: on
  # same-object cases compare the other role (both legitimate).
  naive=base[:]
  for j,k in enumerate([1,0] if dual else [3,2,1,0]):
   if E[j]-E[k]<.15:naive[j]=0
  for label,pred in [('independent',base),('typed_guard',gate),('naive_guard',naive)]:
   for scope in (r['packet'],r['packet']+':'+r['relation'],r['packet']+':dual' if dual else r['packet']+':distinct'):
    z=out.setdefault((label,scope),collections.Counter())
    z['families']+=1;z['claims']+=len(g);z['correct']+=sum(a==b for a,b in zip(pred,g));z['positive_hits']+=sum(a==b==1 for a,b in zip(pred,g));z['positives']+=sum(g);z['false_support']+=sum(a==1 and b==0 for a,b in zip(pred,g));z['all_correct']+=int(pred==g)
  if not dual and r['packet'] in ('full','oracle'):
   # Assumes externally GIVEN one-to-one pairing and fully available evidence,
   # not an entailment method. Compare orientation score and correct all 4.
   z=out.setdefault(('forced_matching',r['packet']),collections.Counter());z['families']+=1;z['correct_orientation']+=int(E[0]+E[1]>E[2]+E[3]);z['ties']+=int(E[0]+E[1]==E[2]+E[3])
 return {':'.join(k):dict(v) for k,v in sorted(out.items())}
def main():
 D=load(sys.argv[1]);plan=make(D)
 print('plan',len(plan),'families',len(FAMILIES),len(DUALS),'claims',sum(len(r['gold']) for r in plan))
 if len(sys.argv)==2:return
 import numpy as np
 from tokenizers import Tokenizer
 import onnxruntime as ort
 model=Path(sys.argv[2]);tok=Tokenizer.from_file(str(model/'tokenizer.json'));tok.no_truncation();tok.no_padding()
 so=ort.SessionOptions();so.intra_op_num_threads=4;so.inter_op_num_threads=1
 sess=ort.InferenceSession(str(model/'model.onnx'),sess_options=so,providers=['CPUExecutionProvider']);inputs=[v.name for v in sess.get_inputs()]
 def pred(p,h):
  e=tok.encode(p,h);n=len(e.ids)
  if n>512:return None,n
  x={'input_ids':np.array([e.ids],dtype=np.int64),'attention_mask':np.array([e.attention_mask],dtype=np.int64),'token_type_ids':np.array([e.type_ids],dtype=np.int64)}
  score=sess.run(None,{k:x[k] for k in inputs})[0][0];q=np.exp(score-score.max());q=q/q.sum()
  return q.tolist(),n
 rows=[]
 for r in plan:
  pairs=[pred(r['source'],h) for h in r['claims']]
  hashed={k:v for k,v in r.items() if k not in ('source','claims')}
  hashed.update(source_sha=hashlib.sha256(r['source'].encode()).hexdigest(),claim_sha=[hashlib.sha256(x.encode()).hexdigest() for x in r['claims']],p=[p for p,n in pairs],tokens=[n for p,n in pairs]);rows.append(hashed)
  print(r['id'],r['packet'],hashed['tokens'],flush=True)
 result={'dataset_sha':DATA_SHA,'rows':rows,'metrics':metrics(rows)}
 Path(sys.argv[3]).write_text(json.dumps(result,indent=2));print(json.dumps(result['metrics'],indent=2))
if __name__=='__main__':main()
