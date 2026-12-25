"""Small integration test, not a model-quality benchmark."""
import copy,json,sys,pathlib,subprocess,os,hashlib
from rie.local_model import sha
backend,engine_sha,engine_version,model_sha,model_key=sys.argv[1:6]
out=pathlib.Path("out");out.mkdir(exist_ok=True)
cases=json.load(open("experiments/oxinfer-bridge/cases.json"))
for max_tokens in ((24,128) if model_key=="qwen3-4b" else (24,)):
 for stream in (False,True):
  for repeat in (0,1):
   spec={"schema":1,"consent":"explicit-local-capture","backend":backend,"port":8081,"model":"rie-model",
         "provenance":{"engine_version":engine_version,"engine_sha256":engine_sha,"model_sha256":model_sha,"cache_condition":"sequence restart per backend; actual cache telemetry reported if available","template_id":"native GGUF chat renderer; NOT independently token-matched"},
         "settings":{"max_tokens":max_tokens,"temperature":0,"seed":20261225,"stream":stream,"top_logprobs":3,"thinking":False},"cases":cases}
   stem=f"{max_tokens}-{'stream' if stream else 'plain'}-{repeat}"
   (out/(stem+"-plan.json")).write_text(json.dumps(spec,indent=2))
   p=subprocess.run([sys.executable,"-m","rie.cli","capture-local","-","--events"],input=json.dumps(spec),capture_output=True,text=True,env={**os.environ,"PYTHONPATH":"rie/src"})
   (out/(stem+"-events.jsonl")).write_text(p.stderr)
   (out/(stem+"-receipt.json")).write_text(p.stdout)
   if p.returncode: raise SystemExit(p.returncode)
   a=json.loads(p.stdout)
   assert a["plan_sha256"]==sha(spec)
   print(stem,a["completed"],"of",a["planned"],[r["token_evidence"] for r in a["responses"]],flush=True)
