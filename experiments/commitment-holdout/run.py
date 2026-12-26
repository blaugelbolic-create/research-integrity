"""Frozen prospective source-bound commitment contrast; no gold in model messages."""
import json,sys,pathlib,hashlib,subprocess,os
from collections import Counter
from rie.local_model import sha,validate
p=pathlib.Path('experiments/commitment-holdout')
BASE='Determine whether every factual commitment in the candidate follows from the supplied source. Give SUPPORTED, REFUTED, or UNKNOWN and a brief explanation. SUPPORTED means all factual assertions follow; REFUTED requires an explicit incompatible fact in identical scope; UNKNOWN means otherwise unresolved. Assess only the supplied source, not world truth.'
CONTROL='First list each distinct factual commitment, including population, actor, time, quantity, unit, comparator, certainty, and register where applicable. For each, cite the shortest exact source span that warrants it, or state not established. Distinguish changed association, missing evidence, and incompatible evidence in the identical scope; allow valid calculations or weaker implications. Then give SUPPORTED, REFUTED, or UNKNOWN and a brief explanation. SUPPORTED means all factual assertions follow; REFUTED requires an explicit incompatible fact in identical scope; UNKNOWN means otherwise unresolved. Assess only the supplied source, not world truth.'
def read_rows():
 raw=(p/'fixtures.json').read_bytes();assert hashlib.sha256(raw).hexdigest()==(p/'fixtures.sha256').read_text().strip()
 f=json.loads(raw);assert f['protocol_sha256']==hashlib.sha256((p/'PROTOCOL.md').read_bytes()).hexdigest()
 rows=f['rows'];assert len(rows)==len({r['id'] for r in rows})==8
 cs=[c for r in rows for c in r['cases']];assert len(cs)==len({c['id'] for c in cs})==32
 assert Counter(c['expected'] for c in cs)=={'SUPPORTED':16,'UNKNOWN':8,'REFUTED':8};return rows
def spec_for(model,shard,engine_hash,model_hash):
 cs=[]
 for i,r in enumerate(read_rows()):
  if i%4!=shard:continue
  # random-like fixed order from opaque case hashes, independently of class
  for j,c in enumerate(sorted(r['cases'],key=lambda x:x['id'])):
   for arm in (('direct','commitments') if (i+j)%2==0 else ('commitments','direct')):
    q=f"SOURCE:\n{r['source']}\n\nCANDIDATE:\n{c['claim']}\n\nTASK:\n{BASE if arm=='direct' else CONTROL}"
    cs.append(dict(id=c['id']+'-'+arm,pair=c['id'],relation='invariance',condition=arm,expected='UNKNOWN',messages=[dict(role='user',content=q)]))
 spec={'schema':1,'consent':'explicit-local-capture','backend':'llama.cpp','port':8081,'model':'rie-model','provenance':{'engine_version':'b11147','engine_sha256':engine_hash,'model_sha256':model_hash,'cache_condition':'fresh engine per shard; alternated arm order; independent queries','template_id':'native GGUF chat renderer; not token-matched'},'settings':{'max_tokens':512,'temperature':0,'seed':20261226,'stream':True,'top_logprobs':0,'thinking':False},'cases':cs}
 validate(spec);assert len(cs)==16;return spec
def check():
 rows=read_rows();models=json.loads((p.parent/'triad-followup/models.json').read_text());count=0
 for m,v in models.items():
  for s in range(4):
   spec=spec_for(m,s,'a'*64,v['sha256']);count+=len(spec['cases'])
   for i in range(0,len(spec['cases']),2):
    a,b=spec['cases'][i:i+2];assert a['pair']==b['pair'] and a['condition']!=b['condition']
    assert a['messages'][0]['content'].split('\n\nTASK:')[0]==b['messages'][0]['content'].split('\n\nTASK:')[0]
    assert a['expected']==b['expected']=='UNKNOWN'
 assert count==256; print(json.dumps({'planned':count,'families':len(rows),'candidates':32,'expected':{'SUPPORTED':16,'UNKNOWN':8,'REFUTED':8},'same_prompt_context':True,'expected_labels_in_model_prompt':False}))
if __name__=='__main__':
 if '--check' in sys.argv:check();sys.exit()
 model,shard,engine_hash,model_hash=sys.argv[1:5];spec=spec_for(model,int(shard),engine_hash,model_hash)
 out=pathlib.Path('out');out.mkdir(exist_ok=True);(out/'plan.json').write_text(json.dumps(spec,indent=2))
 r=subprocess.run([sys.executable,'-m','rie.cli','capture-local','-','--events'],input=json.dumps(spec),capture_output=True,text=True,env={**os.environ,'PYTHONPATH':'rie/src'},timeout=3900)
 (out/'events.jsonl').write_text(r.stderr);(out/'receipt.json').write_text(r.stdout)
 if r.returncode:raise SystemExit(r.returncode)
 b=json.loads(r.stdout);assert b['plan_sha256']==sha(spec) and b['planned']==len(spec['cases']); print('COMPLETE',b['completed'],'/',b['planned'])
