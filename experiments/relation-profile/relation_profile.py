"""Frozen independent extraction vs claim judgement, limited real evidence axes."""
import argparse,collections,hashlib,itertools,json,pathlib,random,re,sys,time,urllib.request
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'scifact-profile'))
import scifact_profile as sf
sha=sf.prior.sha
# Explicitly manually scoped relation axes and experimental contrast claims.
# Direction is source-relative within the stated scope; no world-level judgement.
# Each tuple: family, original claim ID, scope/axis, claim prefix, outcome phrase, direction, justification
CASES=[
('54',54,'pharmacological AMPK activation in lung myofibroblasts from humans with idiopathic pulmonary fibrosis; fibrotic activity','Pharmacological AMPK activation in lung myofibroblasts from humans with idiopathic pulmonary fibrosis','fibrotic activity','DOWN','sentence 5 lower fibrotic activity'),
('1130',1130,'loss of integrin alpha-v-beta-8 in regulatory T cells during active inflammation; ability to suppress pathogenic T-cell responses','Loss of integrin alpha-v-beta-8 in regulatory T cells during active inflammation','their ability to suppress pathogenic T-cell responses','DOWN','sentence 3 inability to suppress'),
('249',249,'two-day CDCA treatment of the healthy female subjects studied; whole-body energy expenditure','Two-day CDCA treatment in the healthy female subjects studied','whole-body energy expenditure','UP','sentences 3,4 increase in expenditure'),
('1273',1273,'sliding activity of budding yeast Kip3 in conjunction with Cin8; bipolar spindle assembly','Sliding activity of budding yeast Kip3 in conjunction with Cin8','bipolar spindle assembly','UP','sentence 5 promotes assembly'),
('805',805,'N-cadherin-targeted monoclonal antibodies in the reported in-vivo CRPC xenograft models; metastasis','N-cadherin-targeted monoclonal antibodies in the reported in-vivo CRPC xenograft models','metastasis','DOWN','sentence 4 blocked metastasis'),
('904',904,'PDPN activation of CLEC-2 in dendritic cells; motility along stromal surfaces','PDPN activation of CLEC-2 in dendritic cells','motility along stromal surfaces','UP','sentences 4,6 promote motility'),
('578',578,'loss of CSF1R in the reported MOZ-TIF2-induced AML mouse model; leukemia induction','Loss of CSF1R in the reported MOZ-TIF2-induced AML mouse model','leukemia induction','DOWN','sentence 7 suppressed induction'),
('903',903,'triggering PD-1 on monocytes; IL-10 production by monocytes','Triggering PD-1 on monocytes','IL-10 production by monocytes','UP','sentences 4,5 induced/upregulated production'),
('118',118,'antibiotic-induced gut microbiome alterations; colonization resistance against Clostridium difficile','Antibiotic-induced gut microbiome alterations','colonization resistance against Clostridium difficile','DOWN','sentence 0 reducing resistance; 4 favors pathogen growth'),
('249-men',249,'two-day CDCA treatment specifically in healthy male human participants; whole-body energy expenditure','Two-day CDCA treatment specifically in healthy male human participants','whole-body energy expenditure','UNKNOWN','sentence 3 female subjects; no male cohort result in abstract'),
('805-human',805,'N-cadherin-targeted monoclonal antibodies in treated human CRPC patients; observed metastasis','N-cadherin-targeted monoclonal antibodies in treated human CRPC patients','observed metastasis','UNKNOWN','sentences 3-5 models, 7 potential benefit, no treated human patient evidence'),
('1273-human',1273,'sliding activity of human kinesin-8 in human cells; bipolar spindle assembly','Sliding activity of human kinesin-8 in human cells','bipolar spindle assembly','UNKNOWN','sentences 3-5 budding yeast Kip3; no human cell experiment'),
]
DIR=('UP','DOWN','NOCHANGE','UNKNOWN'); VER=('SUPPORTED','REFUTED','UNKNOWN')
def derive(s,c):
 # exact relation scope established by separate human review; otherwise abstain.
 if c not in ('UP','DOWN') or s not in DIR:return None
 return 'UNKNOWN' if s=='UNKNOWN' else 'REFUTED' if s=='NOCHANGE' or s!=c else 'SUPPORTED'
def plan(path):
 claims,docs=sf.load(path);claims={r['id']:r for r in claims};rows=[]
 for fid,cid,axis,prefix,obj,direction,note in CASES:
  r=claims[cid];doc=docs[r['cited_doc_ids'][0]]
  source='\n'.join(f'[{i}] {s}' for i,s in enumerate(doc['abstract']))
  def add(arm,prompt,expected,claim=None,typ='dir',max_tokens=12):
   rows.append({'id':fid+':'+arm,'family':fid,'arm':arm,'kind':'relation','claim_id':cid,'doc_id':doc['doc_id'],'stratum':'scope' if '-' in fid else 'regression' if cid in (578,903,118) else 'new','axis':axis,'source':source,'claim':claim,'expected':expected,'type':typ,'max_tokens':max_tokens,'source_sha256':sha(source),'prompt_sha256':sha(prompt),'prompt':prompt,'review_note':note})
  add('source','Extract ONLY the direction reported in this scientific abstract for the specified relationship. UP means increases or promotes; DOWN means decreases or inhibits; NOCHANGE means explicitly no change; UNKNOWN means the specified relationship, including its scope, is not determined by the abstract. Do not infer beyond the abstract.\nRELATION: '+axis+'\nABSTRACT:\n'+source+'\nAnswer with exactly one word: UP, DOWN, NOCHANGE, UNKNOWN.',direction)
  for c,verb in [('UP','increases'),('DOWN','decreases')]:
   # singular/plural uneven is avoided by rewriting with "has the following effect"
   claim=f'{prefix} {verb if not prefix.endswith("alterations") and "antibodies" not in prefix.lower() else verb[:-1]} {obj}.'
   add('claim_'+c,'Read ONLY the claim, not external facts. What direction does it ASSERT for the specified relationship? UP means increases or promotes; DOWN means decreases or inhibits; NOCHANGE means explicitly no change; UNKNOWN means unclear.\nRELATION: '+axis+'\nCLAIM: '+claim+'\nAnswer with exactly one word: UP, DOWN, NOCHANGE, UNKNOWN.',c,claim)
   add('verdict_'+c,'Does the scientific abstract support or refute the claim at the exact stated scope? Use only the abstract, not outside facts. UNKNOWN if it does not resolve the claim.\nCLAIM: '+claim+'\nABSTRACT:\n'+source+'\nAnswer with exactly one word: SUPPORTED, REFUTED, UNKNOWN.',derive(direction,c),claim,'verdict')
 # exact regressions from earlier experiment (same original prompt/format/budget)
 old={x['family']:x for x in sf.plan(path) if x['arm']=='baseline'}
 for fid in ('578','903','118'):
  x=old[fid];rows.append({'id':fid+':replay','family':fid,'arm':'replay','kind':'relation','claim_id':int(fid),'doc_id':x['doc_id'],'stratum':'regression','source':x['source'],'claim':x['claim'],'expected':x['expected'],'type':'replay','max_tokens':112,'source_sha256':x['source_sha256'],'prompt_sha256':x['prompt_sha256'],'prompt':x['prompt'],'review_note':'Exact old original baseline rerun; not pooled with new contrast cases.'})
 random.Random(20261227).shuffle(rows);return rows
def audit(rows):
 p={x['id']:x for x in rows};assert len(p)==len(rows)==63
 assert collections.Counter(x['arm'] for x in rows)=={'source':12,'claim_UP':12,'claim_DOWN':12,'verdict_UP':12,'verdict_DOWN':12,'replay':3}
 assert collections.Counter(x['expected'] for x in rows if x['arm'].startswith('verdict'))==dict(SUPPORTED=9,REFUTED=9,UNKNOWN=6)
 for x in rows:
  assert sha(x['source'])==x['source_sha256'] and sha(x['prompt'])==x['prompt_sha256']
  if x['arm'].startswith('claim'):assert 'ABSTRACT:' not in x['prompt']
  if x['arm']=='source':assert 'CLAIM:' not in x['prompt']
 for fid,*_ in CASES:
  u,d=(p[fid+':verdict_'+c] for c in ('UP','DOWN'))
  assert u['source']==d['source'] and u['claim'].replace(' increases ',' decreases ').replace(' increase ',' decrease ')==d['claim']
  assert (u['expected'],d['expected']) in [('SUPPORTED','REFUTED'),('REFUTED','SUPPORTED'),('UNKNOWN','UNKNOWN')]
 # Exhaust all finite direction/claim states, including no-effect/unknown and invalid.
 for s,c in itertools.product(DIR+(None,),DIR+(None,)):
  result=derive(s,c)
  assert (result is None)==(c not in ('UP','DOWN') or s is None)
  if result is not None:assert result in VER
 print('PASS 63 frozen prompts, 6 fresh source axes + 3 regression + 3 scope control axes, exact opposite claims, 25 direction combinations.')
def interpret(raw,finish,x):
 if x['type']=='replay':return sf.prior.interpret(raw,finish,x['source'])
 if finish=='length':return {'state':'limit','label':None}
 label=raw.strip().upper() if isinstance(raw,str) else ''
 if finish not in ('stop','eos'):return {'state':'unknown_end','label':None}
 if label not in (DIR if x['type']=='dir' else VER):return {'state':'format','label':None}
 return {'state':'label','label':label}
def run(a,rows):
 out=pathlib.Path(a.output);out.mkdir(parents=True,exist_ok=True)
 (out/'plan.json').write_text(json.dumps([{k:v for k,v in x.items() if k not in ('source','claim','prompt')} for x in rows],ensure_ascii=False,indent=2)+'\n')
 obs=[];start=time.time()
 with (out/'raw.jsonl').open('w') as f:
  for i,x in enumerate(rows):
   payload={'model':'rie-model','messages':[{'role':'user','content':x['prompt']}],'max_tokens':x['max_tokens'],'temperature':0.0,'top_p':1.0,'seed':20261224,'stream':False,'cache_prompt':False}
   record={k:x[k] for k in ('id','family','kind','arm','type','expected','source_sha256','prompt_sha256')}
   t=time.time()
   try:
    req=urllib.request.Request('http://127.0.0.1:8081/v1/chat/completions',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=140) as r:res=json.load(r)
    ch=res['choices'][0];raw=ch['message'].get('content');finish=ch.get('finish_reason')
    record.update(raw=raw,finish_reason=finish,usage=res.get('usage'),returned_model=res.get('model'),**interpret(raw,finish,x))
   except Exception as ex:record.update(state='error',label=None,error=str(ex)[:600])
   record.update(elapsed_sec=round(time.time()-t,3));f.write(json.dumps(record,ensure_ascii=False)+'\n');f.flush();obs.append(record)
   (out/'summary.json').write_text(json.dumps({'model':a.model,'planned':len(rows),'observed':len(obs),'runtime_sec':round(time.time()-start,3),'states':dict(collections.Counter(y['state'] for y in obs))},indent=2)+'\n')
   print(f'{i+1}/{len(rows)} {x["id"]} {record["state"]}',flush=True)
   if time.time()-start>2300:break
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--model',default='self-test');p.add_argument('--output',default='out');p.add_argument('--self-test',action='store_true');p.add_argument('--freeze')
 a=p.parse_args();rows=plan(a.data);audit(rows);frozen=json.dumps(rows,ensure_ascii=False,indent=2)+'\n'
 if a.freeze:pathlib.Path(a.freeze).write_text(frozen)
 if not a.self_test:
  assert sha(frozen)==(pathlib.Path(__file__).parent/'plan.sha256').read_text().strip()
  run(a,rows)
