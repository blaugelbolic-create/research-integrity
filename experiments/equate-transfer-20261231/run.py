"""Frozen external RTE-Quant support test. Binary labels; C != verified contradiction.
No source texts in generated artifact. Dependency parses are provided by the benchmark,
not a demonstrated RIE capability. No inference-time threshold tuning."""
import sys,json,hashlib,collections,re,random,importlib.util
from fractions import Fraction as Q
from pathlib import Path
import numpy as np
from tokenizers import Tokenizer
import onnxruntime as ort
spec=importlib.util.spec_from_file_location('legacy',Path(__file__).parent.parent/'quantity-binding-20261230/run.py')
legacy=importlib.util.module_from_spec(spec);spec.loader.exec_module(legacy)
data=Path(sys.argv[1]);assert hashlib.sha256(data.read_bytes()).hexdigest()=='fb4245022b9d3c3b8a3e188c9fdbce33755dca2cfdee438add5aff7b0d98fbaa'
rows=[json.loads(l) for l in data.read_text().splitlines() if l.strip()]
assert len(rows)==166 and collections.Counter(r['gold_label'] for r in rows)=={'entailment':70,'neutral':96}
model=Path(sys.argv[2]);cfg=json.loads((model/'config.json').read_text());ids={v.lower():int(k) for k,v in cfg['id2label'].items()}
inds=[ids[k] for k in ('entailment','contradiction','neutral')]
tok=Tokenizer.from_file(str(model/'tokenizer.json'));tok.no_truncation();tok.no_padding()
so=ort.SessionOptions();so.intra_op_num_threads=4;so.inter_op_num_threads=1
sess=ort.InferenceSession(str(model/'model.onnx'),sess_options=so,providers=['CPUExecutionProvider']);inputs=[v.name for v in sess.get_inputs()];cache={}
def infer(s,c):
 if (s,c) in cache:return cache[s,c]
 e=tok.encode(s,c);assert len(e.ids)<=512
 x={'input_ids':np.array([e.ids],dtype=np.int64),'attention_mask':np.array([e.attention_mask],dtype=np.int64),'token_type_ids':np.array([e.type_ids],dtype=np.int64)}
 a=sess.run(None,{k:x[k] for k in inputs})[0][0];z=np.exp(a-a.max());p=(z/z.sum())[inds].tolist();cache[s,c]=p;return p
def numbers(row,side):
 for j,(tokens,dep,pos) in enumerate(zip(row[side+'_tokens'],row[side+'_dep_parse'],row[side+'_pos'])):
  for edge in dep:
   if edge['dep']!='nummod':continue
   n,h=edge['dependent']-1,edge['governor']-1
   if not (0<=n<len(tokens) and 0<=h<len(tokens) and pos[h] in ('NN','NNS')):continue
   if not re.fullmatch(r'\d[\d,]*(?:\.\d+)?',tokens[n]):continue
   # Only exact lexical unit binding; no plural normalization or inferred arithmetic.
   value=Q(tokens[n].replace(',',''));unit=tokens[h]
   masked=list(tokens);masked[n]='a specified number of'
   yield j,n,h,unit,value,' '.join(masked)
def decisions(row):
 s,c=row['sentence1'],row['sentence2'];p=infer(s,c)
 clauses=re.split(r'(?<=[.!?])\s+',s)
 lp=[infer(t,c) for t in clauses]
 old=[];legacy_eligible=False;old_label='N'
 if len(legacy.REGEX.findall(c))==1:
  qc,mc,ci=legacy.quantity(c)
  for t in clauses:
   if len(legacy.REGEX.findall(t))!=1:continue
   qs,ms,si=legacy.quantity(t);old.append((qs,infer(ms,mc)[0]))
  legacy_eligible=bool(old)
  wins=[q for q,w in old if w>=.90]
  if len(wins)==1 and wins[0][0]==qc[0]:old_label='E' if wins[0]==qc else 'C'
 hn=list(numbers(row,'sentence2'));sn=list(numbers(row,'sentence1'))
 # New candidate mask per numeric mention, not replacing all digits globally.
 # If other quantities occur in the claim, don't issue an exact verdict.
 candidates=[];dep_label='N';dep_eligible=False
 if len(hn)==1 and len(row['sentence2_tokens'])==1 and sum(bool(re.search(r'\d',t)) for t in row['sentence2_tokens'][0])==1:
  hj,ni,hi,hu,hv,hm=hn[0]
  for sj,si,sh,su,sv,sm in sn:
   if su!=hu:continue
   w=infer(sm,hm)[0];candidates.append({'sentence':sj,'source_token':si,'source_head':sh,'claim_token':ni,'claim_head':hi,'entailment':w,'equal':sv==hv})
  dep_eligible=bool(candidates)
  wins=[v for v in candidates if v['entailment']>=.90]
  if len(wins)==1:dep_label='E' if wins[0]['equal'] else 'C'
 return {'pred':{'direct_argmax':'ECN'[int(np.argmax(p))],'direct90':legacy.pred(p),'local90':legacy.local(lp),'legacy90':old_label,'dep_match90':dep_label},'p':p,'legacy_eligible':legacy_eligible,'dependency_eligible':dep_eligible,'dependency_candidates':candidates,'multiple_source_numbers':len(sn)>1}
out=[]
for i in random.Random(20261231).sample(range(len(rows)),len(rows)):
 row=rows[i];v=decisions(row);v.update(index=i,gold=row['gold_label'],source_sha=hashlib.sha256(row['sentence1'].encode()).hexdigest(),claim_sha=hashlib.sha256(row['sentence2'].encode()).hexdigest());out.append(v)
 if len(out)%20==0:print('processed',len(out),'calls',len(cache),flush=True)
metrics={}
for mode in out[0]['pred']:
 for tag,group in [('all',out),('legacy_eligible',[r for r in out if r['legacy_eligible']]),('dependency_eligible',[r for r in out if r['dependency_eligible']]),('multi_source',[r for r in out if r['multiple_source_numbers']])]:
  count=collections.Counter()
  for r in group:
   p=r['pred'][mode];g=r['gold']=='entailment';count['n']+=1;count['true_support']+=p=='E' and g;count['false_support']+=p=='E' and not g;count['missed_support']+=p!='E' and g;count['non_support_on_nonentailment']+=p!='E' and not g;count['C_on_entailment']+=p=='C' and g;count['C_on_nonentailment_unknown']+=p=='C' and not g
  metrics[mode+'|'+tag]=dict(count)
result={'source_sha':hashlib.sha256(data.read_bytes()).hexdigest(),'source_commit':'3f19e77c119940ebcfb4b77d19bbdd82180faa01','model_commit':'704310ca0bb8eb15bca150fc1e11083cd423dd02','calls':len(cache),'metrics':metrics,'rows':out}
Path(sys.argv[3]).write_text(json.dumps(result,indent=2));print(json.dumps(metrics,indent=2))
