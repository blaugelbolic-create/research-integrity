import sys,pathlib,json,hashlib,collections,zipfile
root=pathlib.Path('.')
kind=sys.argv[1]
a=kind=='controlled-contrast72'
sys.path.insert(0,'experiments/'+kind)
import run
from rie.local_model import sha,payload
models=json.load(open('experiments/triad-followup/models.json'));records=[]
def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest()
manifest=json.load(open('artifact-manifest.json'));assert len(manifest)==12
for z in manifest:
 zpath=root/'original'/(z['name']+'.zip');assert hashfile(zpath)==z['digest'].split(':')[1];assert zpath.stat().st_size==z['size']
 with zipfile.ZipFile(zpath) as arc:assert arc.testzip() is None;arc.extractall(root/'results'/z['name'])
def verify(d,stem,p):
 b=json.load(open(d/(stem+'-receipt.json' if not a else stem+'.receipt.json')))
 pp=d/(stem+'-plan.json' if not a else stem+'.plan.json')
 assert b['plan']==p==json.load(open(pp)) and sha(p)==b['plan_sha256']
 delta=collections.defaultdict(str)
 ev=d/(stem+'-events.jsonl' if not a else stem+'.events.jsonl')
 for line in ev.read_text().splitlines():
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
 model,shard=d.name.removeprefix('rie-'+kind+'-').rsplit('-',1);shard=int(shard)
 assert (d/'commit.txt').read_text().strip()==('52a242d3273e9369e1b27eaa2f0b0c4b0ef596b3' if a else '0304c3330501a1fdf9ae4bf190a54ff5f611b01d')
 for line in (d/'input-sha256.txt').read_text().splitlines():
  h,f=line.split();f=pathlib.Path(f);assert hashfile(f)==h,(f,h)
 assert (d/'release-receipt.txt').read_text().split()[0]=='e595f4cf393b3c9846a19bea6cf4bc24ae97982aecd7042de92de99c0ed320bd'
 eh='ba1b4251ea6243ec056b7740e94798550cf8a11b527ceef8e35857246c7ef94a';assert (d/'executable-sha256.txt').read_text().split()[0]==eh
 mh=models[model]['sha256'];assert (d/'model-sha256.txt').read_text().split()[0]==mh
 def save(b,stage,extra):
  for c,r in zip(b['plan']['cases'],b['responses']):
   records.append(dict(model=model,id=c['id'],stage=stage,expected=c['expected'],messages=c['messages'],text=r['text'],status=r['status'],finish=r['finish'],elapsed=r['elapsed_seconds'],receipt=r['receipt_sha256'],modelSHA=mh,engineSHA=eh,**extra(c)))
 if a:
  for rep in range(3):
   b=verify(d,'repeat-'+str(rep),run.spec(shard,rep,eh,mh))
   save(b,'contrast',lambda c:dict(rep=rep,key=run.key[c['id']]))
 else:
  b=verify(d,'baseline',run.spec(shard,'baseline',eh,mh,run.baseline_cases(shard)))
  save(b,'baseline',lambda c:{})
  f,s=run.final_cases(shard,{r['id']:r for r in b['responses']})
  assert s==json.load(open(d/'fork-ledger.json'))
  z=verify(d,'final',run.spec(shard,'final',eh,mh,f))
  save(z,'final',lambda c:dict(key=s[c['id']]))
assert len(records)==(864 if a else 312)
assert len({(r['model'],r['id'],r.get('rep')) for r in records})==len(records)
json.dump(records,open('records.json','w'),ensure_ascii=False,indent=2)
print('Verified',len(records),'actual calls:',collections.Counter(r['status'] for r in records))
