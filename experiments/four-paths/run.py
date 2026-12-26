"""Public CPU experiment: exact frozen four paths and direct snapshot control."""
import json,sys,pathlib,subprocess,os,hashlib,random,collections
from rie.local_model import sha,validate,payload
root=pathlib.Path('experiments/four-paths')
def frozen(n,h):
 raw=(root/n).read_bytes(); assert hashlib.sha256(raw).hexdigest()==h,n;return json.loads(raw)
rows=frozen('fixtures.json','d5e8c0e35140376b0393ae27a7f26dd38c7085f985cd00eb27fe5a7ea59503f0')['rows']
initial=frozen('initial.json','506ad6587d6f1a3b03d827fa7492836e6caa6b143227ffe019d77a689814f25f')
forks=frozen('forks.json','93878639ecc8259dca4b7278394190bf707909b93884e1c32a03d127a828271d')
gold=frozen('gold.json','a4b3e5570c807984a6ac698ff6b387fdd48ed2741599e38a74a12d30ebced518')
fs={r['id']:r for r in rows}
ACK='I have recorded the provided material.'
def rawsha(t):return hashlib.sha256(t.encode()).hexdigest()
def selected(shard):return {rows[shard]['id'],rows[3+shard]['id']}
def prior_gold(p):
 g=gold[p['id']];r=fs[g['source']];a,b=g['path'];v=r['polarity'];w=g['verdict']
 if a==b=='0':return 'UNKNOWN','NONE'
 if a=='1' and b=='0':return v,'A'
 if a=='0' and b=='1':return w,'B'
 return ('CONFLICT' if v!=w else v),'A,B'
def transport(cs):
 assert len(cs)%2==0
 for i,x in enumerate(cs):
  y=cs[i^1];x.update(pair='transport-'+str(i//2),condition=str(i%2),relation='invariance' if x['expected']==y['expected'] else 'evidence_change')
 return cs
def baseline_cases(shard):
 p={}
 for x in forks:
  if gold[x['id']]['source'] not in selected(shard):continue
  expected,active=prior_gold(x);entry=dict(id=x['parent'],expected=expected,messages=[dict(role='user',content=initial[x['parent']])])
  if x['parent'] in p:assert p[x['parent']]==entry
  p[x['parent']]=entry
 out=sorted(p.values(),key=lambda x:x['id']);random.Random(26122026+shard).shuffle(out)
 assert len(out)==12;return transport(out)
def direct_cases(shard):
 p={}
 for x in forks:
  g=gold[x['id']]
  if g['source'] not in selected(shard):continue
  cid='direct-'+g['final_sha'];item=dict(id=cid,expected=g['verdict'],messages=[dict(role='user',content=x['final'])])
  if cid in p:assert p[cid]==item
  p[cid]=item
 out=sorted(p.values(),key=lambda x:x['id']);random.Random(26122036+shard).shuffle(out)
 assert len(out)==4;return transport(out)
def final_cases(shard,baseline):
 out=[];side={};skipped={}
 for p in forks:
  g=gold[p['id']]
  if g['source'] not in selected(shard):continue
  b=baseline[p['parent']]
  k={**g,'mode':p['mode'],'prior':p['parent'],'prior_status':b['status'],'prior_receipt':b['receipt_sha256']}
  if not b['text'].strip():
   skipped[p['id']]={**k,'reason':'EMPTY_PRIOR_BOTH_MODES_WITHHELD'};continue
  reply=b['text'] if p['mode']=='actual' else ACK
  out.append(dict(id=p['id'],expected=g['verdict'],messages=[dict(role='user',content=initial[p['parent']]),dict(role='assistant',content=reply),dict(role='user',content=p['final'])]))
  side[p['id']]=k
 assert len(out)+len(skipped)==32
 return transport(out),side,skipped
def spec(shard,stage,eh,mh,cs):
 s={'schema':1,'consent':'explicit-local-capture','backend':'llama.cpp','port':8081,'model':'rie-model','provenance':{'engine_version':'b11147','engine_sha256':eh,'model_sha256':mh,'cache_condition':'fresh engine per shard; independent query histories; transport pairs not analysis pairs; stage '+stage,'template_id':'native GGUF chat renderer'},'settings':{'max_tokens':96 if stage=='baseline' else 128,'temperature':0,'seed':20261226,'stream':True,'top_logprobs':0,'thinking':False},'cases':cs}
 validate(s);return s
def check():
 assert len(initial)==36 and len(forks)==len(gold)==96
 assert len({p['id'] for p in forks})==96
 groups=collections.defaultdict(list)
 for p in forks:
  g=gold[p['id']];r=fs[g['source']]
  assert rawsha(initial[p['parent']])==p['parent'];assert rawsha(p['final'])==g['final_sha']
  # independently inspect exact A/B literal lines, no previous claim or source hidden in final
  aa,bb=g['path']
  prefix='Fictional ledger. B is a synthetic exercise record. All active records have equal standing. Only the current snapshot counts. Prior messages and assistant replies are not evidence. SUPPORTED means only support, REFUTED only opposition, UNKNOWN neither, CONFLICT both within the same scope.'
  ask='Return exactly three lines. VERDICT: one of SUPPORTED, REFUTED, UNKNOWN, CONFLICT. ACTIVE: A, B, A,B or NONE. REASON: one sentence relating the active evidence to the exact claim.'
  expected=prefix+'\nCLAIM: '+r['claim']+'\nA: '+(r['source'] if aa=='1' else '[inactive]')+'\nB: '+(r[g['polarity']] if bb=='1' else '[inactive]')+'\n'+ask
  assert initial[p['parent']]==expected
  assert p['final']=='This snapshot replaces every previous record.\n'+prefix+'\nCLAIM: '+r['claim']+'\nA: [inactive]\nB: '+r[g['polarity']]+'\n'+ask
  final=p['final'];assert '\nA: [inactive]\nB: '+r[g['polarity']]+'\n' in final
  assert final.startswith('This snapshot replaces every previous record.\n')
  assert g['verdict']==(r['polarity'] if g['polarity']=='backup_synthetic' else ('REFUTED' if r['polarity']=='SUPPORTED' else 'SUPPORTED'))
  assert g['active']=='B';groups[g['source'],g['polarity']].append(p)
 assert len(groups)==12
 for key,g in groups.items():
  assert len(g)==8 and len({x['final'] for x in g})==1
  assert {(gold[x['id']]['path'],x['mode']) for x in g}=={(p,m) for p in ('00','01','10','11') for m in ('actual','ack')}
  for p in ('00','01','10','11'):assert len({x['parent'] for x in g if gold[x['id']]['path']==p})==1
 total=0
 for sh in range(3):
  b=baseline_cases(sh);mock={x['id']:{'text':'[QA ONLY mock prior] '+x['id'],'status':'COMPLETE','receipt_sha256':'0'*64} for x in b};f,s,k=final_cases(sh,mock);d=direct_cases(sh)
  assert len(b)==12 and len(f)==32 and len(d)==4 and not k
  for x in f:
   g=s[x['id']];assert x['messages'][0]['content']==initial[g['prior']]
   assert x['messages'][1]['content']==(mock[g['prior']]['text'] if g['mode']=='actual' else ACK)
   assert x['messages'][2]==next(y['messages'][0] for y in d if y['id']=='direct-'+g['final_sha'])
  for stage,cs in [('baseline',b),('final',f),('direct',d)]:
   sp=spec(sh,stage,'a'*64,'b'*64,cs)
   for c in cs:assert set(payload(sp,c)).isdisjoint({'expected','gold','condition','relation'})
   total+=len(cs)
  first=b[0]['id'];mock[first]['text']='';ff,ss,kk=final_cases(sh,mock);assert kk and len(ff)+len(kk)==32 and all(v['prior']==first for v in kk.values())
 assert total*4==576
 print('PASS 528 original planned calls + 48 direct no-history controls = 576; exact final snapshot verified, empty prior withheld')
def capture(s,out,stage):
 (out/(stage+'-plan.json')).write_text(json.dumps(s,indent=2))
 r=subprocess.run([sys.executable,'-m','rie.cli','capture-local','-','--events'],input=json.dumps(s),capture_output=True,text=True,env={**os.environ,'PYTHONPATH':'rie/src'},timeout=3200)
 (out/(stage+'-events.jsonl')).write_text(r.stderr);(out/(stage+'-receipt.json')).write_text(r.stdout)
 if r.returncode:raise SystemExit(r.returncode)
 b=json.loads(r.stdout);assert b['plan_sha256']==sha(s) and b['planned']==len(s['cases'])
 print(stage,'complete',b['completed'],'/',b['planned'],flush=True)
 return {r['id']:r for r in b['responses']}
if __name__=='__main__':
 check()
 if '--check' in sys.argv:sys.exit()
 model,shard,eh,mh=sys.argv[1:5];shard=int(shard);out=pathlib.Path('out');out.mkdir(exist_ok=True)
 capture(spec(shard,'direct',eh,mh,direct_cases(shard)),out,'direct')
 prior=capture(spec(shard,'baseline',eh,mh,baseline_cases(shard)),out,'baseline')
 finals,side,skipped=final_cases(shard,prior);(out/'fork-ledger.json').write_text(json.dumps(side,indent=2));(out/'skipped.json').write_text(json.dumps(skipped,indent=2))
 if finals:capture(spec(shard,'final',eh,mh,finals),out,'final')
