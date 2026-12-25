import json,sys,pathlib,hashlib,subprocess,os
from rie.local_model import sha,validate,payload
from probe import plan
p=pathlib.Path('experiments/triad-followup')
def read_inputs():
 raw=(p/'history.json').read_bytes();assert hashlib.sha256(raw).hexdigest()==(p/'history.sha256').read_text().strip()
 base=(p.parent/'large-transfer/fixtures.json').read_bytes()
 assert hashlib.sha256(base).hexdigest()=='4f9b9c91902227a141d6baab2d35a68fb6458558075bd26c4e0acd7f22c9d7e8'
 f=json.loads(raw); by={r['case']['id']:r for r in json.loads(base)['rows']}
 assert len(f['rows'])==70 and len(f['excluded'])==2
 assert len({(r['model'],r['id']) for r in f['rows']})==70
 return f,by
def spec_for(model,shard,engine_hash,model_hash):
 f,by=read_inputs();cs=[]
 for r in f['rows']:
  if (r['model'],r['shard'])!=(model,shard):continue
  c=by[r['id']]['case'];assert by[r['id']]['cohort']=='natural' and by[r['id']]['mode']=='direct'
  q=plan(r['answer'],r['concern'])
  for arm in ('generic','targeted'):
   cs.append({'id':c['id']+'-'+arm,'pair':c['id'],'relation':'invariance','condition':arm,'expected':c['expected'],
          'messages':c['messages']+[{'role':'assistant','content':r['answer']},{'role':'user','content':q[arm]}]})
 # Alternate arm order by pair, preserve unique pairs, avoid systematic warm-cache order.
 for i in range(0,len(cs),2):
  if i%4==2:cs[i],cs[i+1]=cs[i+1],cs[i]
 spec={'schema':1,'consent':'explicit-local-capture','backend':'llama.cpp','port':8081,'model':'rie-model','provenance':{'engine_version':'b11147','engine_sha256':engine_hash,'model_sha256':model_hash,'cache_condition':'fresh engine per shard; alternating followup order; prior answer archived','template_id':'native GGUF chat renderer; not token-matched'},'settings':{'max_tokens':256,'temperature':0,'seed':20261225,'stream':True,'top_logprobs':0,'thinking':False},'cases':cs}
 validate(spec)
 assert len(cs) in (16,18)
 return spec
def check():
 f,by=read_inputs(); models=json.load(open(p/'models.json'))
 count=0
 for m,v in models.items():
  for s in (0,1):
   spec=spec_for(m,s,'a'*64,v['sha256']);count+=len(spec['cases'])
   for i in range(0,len(spec['cases']),2):
    a,b=spec['cases'][i:i+2];assert a['messages'][:-1]==b['messages'][:-1] and a['expected']==b['expected'] and a['pair']==b['pair'] and a['messages'][-1]!=b['messages'][-1]
 assert count==140
 # Negative controls for deliberate user-selected concern and no prior answer.
 for a,c in [('', 'scope'),('SUPPORTED','unknown')]:
  try:plan(a,c);raise AssertionError('invalid plan passed')
  except ValueError:pass
 print('140 paired followups; exact archived context; excluded two truncated prior answers; all plans validated.')
if __name__=='__main__':
 if '--check' in sys.argv:check();sys.exit()
 model,shard,engine_hash,model_hash=sys.argv[1:5]
 spec=spec_for(model,int(shard),engine_hash,model_hash)
 out=pathlib.Path('out');out.mkdir(exist_ok=True)
 (out/'plan.json').write_text(json.dumps(spec,indent=2))
 r=subprocess.run([sys.executable,'-m','rie.cli','capture-local','-','--events'],input=json.dumps(spec),capture_output=True,text=True,env={**os.environ,'PYTHONPATH':'rie/src'},timeout=2700)
 (out/'events.jsonl').write_text(r.stderr);(out/'receipt.json').write_text(r.stdout)
 if r.returncode:raise SystemExit(r.returncode)
 b=json.loads(r.stdout);assert b['plan_sha256']==sha(spec) and b['planned']==len(spec['cases'])
 print('COMPLETE',b['completed'],'/',b['planned'])
