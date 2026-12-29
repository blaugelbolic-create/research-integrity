import json,sys,hashlib,collections,re,random
from pathlib import Path
from select_pairs import load
from warrant import event_frames,gates
# 'select.py' name conflicts with stdlib select C extension in local Python;
# import by explicit loading in main script below.
PLAN_SHA='a51b55fdf335f6f48e199e15477e89f8150ca1078d88ac120355dfae6720c662'
# Manually checked action-family indices after seeing no model probabilities.
ACTION=[0,7,9,16,22,26,27,32,34,38,47,56,67,71,76,77,87,97,100,103,114,119]
# synthetic control input selected for grammatical finite claims; never factual assertions
# about present events, just explicitly marked research fixtures.
CONTROL=[0,9,14,16,22,26,27,32,34,38,47,54,67,71,76,77,87,97,114,119]
def digest(x):return hashlib.sha256(x.encode()).hexdigest()
def build(data,plan):
 D={r['unique_id']:r for r in load(data)}
 raw=Path(plan).read_bytes();assert hashlib.sha256(raw).hexdigest()==PLAN_SHA
 P=json.loads(raw);rows=[]
 for i,p in enumerate(P):
  a,b=D[p['support_id']],D[p['other_id']]
  assert a['case_id']==b['case_id']==p['case_id'] and a['claim']==b['claim'] and a['page']==b['page']
  assert [a['label'],b['label']]==p['gold']
  for x in (a,b):rows.append(dict(family=i,id=x['unique_id'],kind=p['type'],action=i in ACTION,source=x['evidence'],claim=x['claim'],label=x['label'],packet='natural'))
  if i in CONTROL:
   c=a['claim'].rstrip().rstrip('.').strip()
   # Same embedded claim, change only scope operator. Punctuation normalized.
   # The source is fictitious; "confirmed" means textual presentation as established.
   for status,prefix,gold in [('established','It is confirmed that ','SUPPORTS'),('unestablished','It is not confirmed that ','NOT ENOUGH INFO'),('alleged','It is alleged that ','NOT ENOUGH INFO')]:
    rows.append(dict(family=i,id=f'{i}:{status}',kind='scope_control',action=True,source=prefix+c+'.',claim=a['claim'],label=gold,packet=status))
 return rows
def stats(rows):
 out={}
 for r in rows:
  if r['probs'] is None:continue
  t=int(r['label']=='SUPPORTS');s=r['probs'][0]>=.90
  for mode,p in [('direct',s),('predicate',s and r['gates'][0]),('roles',s and r['gates'][1]),('scope',s and r['gates'][2]),('structural_only',r['gates'][2])]:
   kinds=[r['kind'],r['packet'],'total']+(['reviewed_action'] if r['action'] and r['packet']=='natural' else [])
   for k in kinds:
    d=out.setdefault((mode,k),collections.Counter());d['n']+=1;d['true']+=t;d['hits']+=int(p and t);d['false']+=int(p and not t);d['correct']+=int(p==t)
 return {':'.join(k):dict(v) for k,v in sorted(out.items())}
def main():
 data,plan=sys.argv[1:3];rows=build(data,plan)
 print('plan',len(rows),'natural',sum(r['packet']=='natural' for r in rows),'controls',sum(r['packet']!='natural' for r in rows),flush=True)
 if len(sys.argv)==3:return
 import spacy,numpy as np,onnxruntime as ort
 from tokenizers import Tokenizer
 model=Path(sys.argv[3]);out=Path(sys.argv[4])
 nlp=spacy.load('en_core_web_sm',disable=['ner'])
 tok=Tokenizer.from_file(str(model/'tokenizer.json'));tok.no_truncation();tok.no_padding()
 so=ort.SessionOptions();so.intra_op_num_threads=4;so.inter_op_num_threads=1
 sess=ort.InferenceSession(str(model/'model.onnx'),sess_options=so,providers=['CPUExecutionProvider']);ins=[v.name for v in sess.get_inputs()]
 # Extract independently before any model result. Cache by text, not claim label.
 texts=sorted(set(r[k] for r in rows for k in ('source','claim')))
 F={t:event_frames(d) for t,d in zip(texts,nlp.pipe(texts,batch_size=64))}
 rec=[]
 for r in rows:
  e=tok.encode(r['source'],r['claim']);N=len(e.ids)
  if N>512:p=None
  else:
   x={'input_ids':np.array([e.ids],dtype=np.int64),'attention_mask':np.array([e.attention_mask],dtype=np.int64),'token_type_ids':np.array([e.type_ids],dtype=np.int64)}
   logits=sess.run(None,{k:x[k] for k in ins})[0][0];z=np.exp(logits-logits.max());p=(z/z.sum()).tolist()
  X={k:v for k,v in r.items() if k not in ('source','claim')}
  X.update(source_sha=digest(r['source']),claim_sha=digest(r['claim']),gates=gates(F[r['source']],F[r['claim']]),probs=p,tokens=N,
           source_frames=len(F[r['source']]),claim_frames=len(F[r['claim']]),source_frame_sha=digest(json.dumps(F[r['source']],sort_keys=True)),claim_frame_sha=digest(json.dumps(F[r['claim']],sort_keys=True)))
  rec.append(X)
  if len(rec)%30==0:print('processed',len(rec),flush=True)
 result={'plan_sha':PLAN_SHA,'rows':rec,'metrics':stats(rec)}
 out.write_text(json.dumps(result,indent=2));print(json.dumps(result['metrics'],indent=2))
if __name__=='__main__':main()
