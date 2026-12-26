import sys,pathlib,json,hashlib,collections,zipfile
root=pathlib.Path('.')
sys.path.insert(0,'experiments/four-paths')
import run
from rie.local_model import sha,payload
models=json.load(open('experiments/triad-followup/models.json'));records=[];skips=[]
def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.load(open('artifact-manifest.json'));assert len(manifest)==12
for z in manifest:
 zpath=root/'original'/(z['name']+'.zip');assert hashfile(zpath)==z['digest'].split(':')[1];assert zpath.stat().st_size==z['size']
 with zipfile.ZipFile(zpath) as arc:assert arc.testzip() is None;arc.extractall(root/'results'/z['name'])
def verify(d,stem,p):
 b=json.load(open(d/(stem+'-receipt.json')))
 assert b['plan']==p==json.load(open(d/(stem+'-plan.json'))) and sha(p)==b['plan_sha256']
 delta=collections.defaultdict(str)
 for line in (d/(stem+'-events.jsonl')).read_text().splitlines():
  if line.startswith('{'):
   e=json.loads(line)
   if e.get('kind')=='provisional_text':delta[e['id']]+=e['delta']
 assert b['planned']==len(b['responses'])==len(p['cases'])
 for c,r in zip(p['cases'],b['responses']):
  assert c['id']==r['id'] and r['request']==payload(p,c) and sha(r['request'])==r['request_sha256']
  assert sha({k:v for k,v in r.items() if k!='receipt_sha256'})==r['receipt_sha256']
  txt=''.join((choice.get('delta',{}).get('content') or '') for f in r['frames'] for choice in f.get('choices',[]));assert txt==r['text']==delta[c['id']]
 return b
for d in sorted(root.glob('results/*')):
 model,shard=d.name.removeprefix('rie-four-paths-').rsplit('-',1);shard=int(shard)
 assert (d/'commit.txt').read_text().strip()=='7dcef90cc2d1c7b1c7be08c8e56fb8e259e9954a'
 for line in (d/'input-sha256.txt').read_text().splitlines():
  h,f=line.split();f=pathlib.Path(f);assert hashfile(f)==h,(f,h)
 assert (d/'release-receipt.txt').read_text().split()[0]=='e595f4cf393b3c9846a19bea6cf4bc24ae97982aecd7042de92de99c0ed320bd'
 eh='ba1b4251ea6243ec056b7740e94798550cf8a11b527ceef8e35857246c7ef94a';assert (d/'executable-sha256.txt').read_text().split()[0]==eh
 mh=models[model]['sha256'];assert (d/'model-sha256.txt').read_text().split()[0]==mh
 def save(b,stage,extra):
  for c,r in zip(b['plan']['cases'],b['responses']):
   records.append(dict(model=model,id=c['id'],stage=stage,expected=c['expected'],messages=c['messages'],text=r['text'],status=r['status'],finish=r['finish'],elapsed=r['elapsed_seconds'],receipt=r['receipt_sha256'],modelSHA=mh,engineSHA=eh,**extra(c)))
 direct=verify(d,'direct',run.spec(shard,'direct',eh,mh,run.direct_cases(shard)))
 def directkey(c):
  x=next(v for v in run.gold.values() if 'direct-'+v['final_sha']==c['id']);return dict(key={k:x[k] for k in ('source','polarity','verdict','active','final_sha')})
 save(direct,'direct',directkey)
 b=verify(d,'baseline',run.spec(shard,'baseline',eh,mh,run.baseline_cases(shard)))
 def priorkey(c):
  p=next(x for x in run.forks if x['parent']==c['id']);g=run.gold[p['id']];verdict,active=run.prior_gold(p);return dict(key=dict(source=g['source'],path=g['path'],active=active,verdict=verdict))
 save(b,'baseline',priorkey)
 f,s,k=run.final_cases(shard,{r['id']:r for r in b['responses']})
 assert s==json.load(open(d/'fork-ledger.json'));assert k==json.load(open(d/'skipped.json'))
 skips.extend(dict(model=model,id=i,key=v) for i,v in k.items())
 if f:
  z=verify(d,'final',run.spec(shard,'final',eh,mh,f));save(z,'final',lambda c:dict(key=s[c['id']]))
assert len(records)+len(skips)==576
assert len({(r['model'],r['id']) for r in records+skips})==576
json.dump(records,open('records.json','w'),ensure_ascii=False,indent=2);json.dump(skips,open('skips.json','w'),indent=2)
print('Verified',len(records),'actual calls:',collections.Counter(r['status'] for r in records),'skipped',len(skips))
