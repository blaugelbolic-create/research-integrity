"""Claim-blind reconstruction pilot; raw RIE receipts."""
import json,sys,pathlib,subprocess,os,hashlib
from rie.local_model import sha,validate
from plan_contract import cases_for
p=pathlib.Path('experiments/large-transfer');raw=(p/'fixtures.json').read_bytes()
assert hashlib.sha256(raw).hexdigest()==(p/'fixtures.sha256').read_text().strip()
f=json.loads(raw);backend,engine_sha,engine_version,model_sha,model_key,mode,cohort=sys.argv[1:8]
out=pathlib.Path('out');out.mkdir(exist_ok=True)
rows=[r for r in f['rows'] if r['mode']==mode and r['cohort']==cohort];assert len(rows)==(30 if cohort=='replication' else 18)
spec={'schema':1,'consent':'explicit-local-capture','backend':backend,'port':8081,'model':'rie-model',
 'provenance':{'engine_version':engine_version,'engine_sha256':engine_sha,'model_sha256':model_sha,'cache_condition':'fresh engine per readout; matched case order; telemetry where returned','template_id':'native GGUF chat renderer; not token-matched'},
 'settings':{'max_tokens':128,'temperature':0,'seed':20261225,'stream':True,'top_logprobs':0,'thinking':False},'cases':cases_for(rows)}
validate(spec)
(out/'frozen-fixtures.json').write_bytes(raw)
(out/'plan.json').write_text(json.dumps(spec,indent=2))
r=subprocess.run([sys.executable,'-m','rie.cli','capture-local','-','--events'],input=json.dumps(spec),capture_output=True,text=True,env={**os.environ,'PYTHONPATH':'rie/src'},timeout=2700)
(out/'events.jsonl').write_text(r.stderr);(out/'receipt.json').write_text(r.stdout)
if r.returncode:raise SystemExit(r.returncode)
batch=json.loads(r.stdout);assert batch['plan_sha256']==sha(spec)
assert len(batch['responses'])==len(rows)
for item in batch['responses']:print(item['id'],item['status'],repr(item['text'][:250]),flush=True)
print('COMPLETE',batch['completed'],'/',batch['planned'],flush=True)
