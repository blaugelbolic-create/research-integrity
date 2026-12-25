"""Frozen four-arm test through local capture, preserving genuine raw receipts."""
import json,sys,pathlib,subprocess,os,hashlib
from rie.local_model import sha,validate
p=pathlib.Path('experiments/evidence-change')
fixture_bytes=(p/'fixtures.json').read_bytes()
assert hashlib.sha256(fixture_bytes).hexdigest()==(p/'fixtures.sha256').read_text().strip()
f=json.loads(fixture_bytes);backend,engine_sha,engine_version,model_sha,model_key,shard=sys.argv[1:7]
out=pathlib.Path('out');out.mkdir(exist_ok=True)
rows=[r for r in f['rows'] if r['shard']==int(shard)]
assert len(rows)==32
spec={'schema':1,'consent':'explicit-local-capture','backend':backend,'port':8081,'model':'rie-model',
 'provenance':{'engine_version':engine_version,'engine_sha256':engine_sha,'model_sha256':model_sha,'cache_condition':'fresh engine per shard; per-request cache telemetry where returned','template_id':'native GGUF chat renderer; not token-matched'},
 'settings':{'max_tokens':64,'temperature':0,'seed':20261225,'stream':True,'top_logprobs':0,'thinking':False},'cases':[r['case'] for r in rows]}
validate(spec)
(out/'frozen-fixtures.json').write_bytes(fixture_bytes)
(out/'plan.json').write_text(json.dumps(spec,indent=2))
# Single capture receipt through existing CLI, raw SSE visible deltas on stderr. Bounded execution.
r=subprocess.run([sys.executable,'-m','rie.cli','capture-local','-','--events'],input=json.dumps(spec),capture_output=True,text=True,env={**os.environ,'PYTHONPATH':'rie/src'},timeout=1300)
(out/'events.jsonl').write_text(r.stderr);(out/'receipt.json').write_text(r.stdout)
if r.returncode:raise SystemExit(r.returncode)
batch=json.loads(r.stdout);assert batch['plan_sha256']==sha(spec)
assert len(batch['responses'])==len(rows)
for item in batch['responses']:
 print(item['id'],item['status'],repr(item['text'][:250]),flush=True)
print('COMPLETE',batch['completed'],'/',batch['planned'],flush=True)
