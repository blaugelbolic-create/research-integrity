"""Frozen 3x2 contrasts, independent calls, repeated deterministic settings."""
import pathlib,sys,hashlib,json,re,random,subprocess,os,collections
from rie.local_model import sha,validate,payload
root=pathlib.Path('experiments/controlled-contrast72')
def frozen(name,h):
 raw=(root/name).read_bytes();assert hashlib.sha256(raw).hexdigest()==h,name
 return json.loads(raw)
prompts=frozen('prompts.json','508249dd64be2eefc52ae2843a93ffb9555b50e225baeba216076af972da5fb1')
key=frozen('key.json','9817c675ca13d953cb62a15a91785748b21bb4801f6bd7a88652d3a5887ea591')
original=frozen('original.json','9caaefbd6e02f266073eaa6a10a143f5737b2f67270d8b39e1854a7b75254e67')
families=sorted({x['case'] for x in key.values()})
assert len(families)==12
def check():
 assert len(prompts)==len(key)==len({p['prompt'] for p in prompts})==72
 assert set(key)=={p['id'] for p in prompts}
 groups=collections.defaultdict(dict)
 for x in prompts:
  m=key[x['id']];txt=x['prompt'];rule=s=re.search(r'The record from Vale applies if (.*?); otherwise',txt)[1]
  s,t=[x=='true' for x in re.findall(r'Condition [12]: (true|false)',txt)];choose={'both conditions hold':s and t,'at least one condition holds':s or t,'exactly one condition holds':s!=t}[rule]
  a,b=('Vale','Maple') if choose else ('Maple','Vale')
  active='[decision not provided]' if m['expected']=='UNKNOWN' else m['expected']
  assert re.search(r'^'+a+': '+re.escape(active)+r'\.$',txt,re.M) and re.search(r'^'+b+': '+m['irrelevant']+r'\.$',txt,re.M)
  normalized=txt.replace(a+': '+active+'.',a+': <ACTIVE>.').replace(b+': '+m['irrelevant']+'.',b+': <IRRELEVANT>.')
  groups[m['case']][m['expected'],m['irrelevant']]=normalized
 assert all(set(g)=={(a,b) for a in ('UNKNOWN','GRANTED','DENIED') for b in ('GRANTED','DENIED')} and len(set(g.values()))==1 for g in groups.values())
 assert sum(x['answer']==x['irrelevant'] for x in original)==sum(x['answer']==('GRANTED' if x['equal'] else 'DENIED') for x in original)==10
 assert all(x['irrelevant']==('GRANTED' if x['equal'] else 'DENIED') for x in original)
 for shard in range(3):
  for repetition in range(3):assert len(spec(shard,repetition,'a'*64,'b'*64)['cases'])==24
 print('PASS 12 configurations × 6 variants, nuisance equality/distractor decoupled; 864 planned calls, 3 within-case repeats per model (not independent cases)')
def spec(shard,rep,eh,mh):
 fam=set(families[shard::3]);data=[p for p in prompts if key[p['id']]['case'] in fam]
 random.Random(26122026+rep*100+shard).shuffle(data)
 cs=[]
 for i,p in enumerate(data):
  q=key[p['id']];cs.append(dict(id=p['id'],pair='transport-'+str(i//2),relation='invariance' if q['expected']==key[data[i^1]['id']]['expected'] else 'evidence_change',condition=str(i%2),expected=q['expected'],messages=[dict(role='user',content=p['prompt'])]))
 s={'schema':1,'consent':'explicit-local-capture','backend':'llama.cpp','port':8081,'model':'rie-model','provenance':{'engine_version':'b11147','engine_sha256':eh,'model_sha256':mh,'cache_condition':'fresh engine per shard; independent single query histories; transport pairs not analysis pairs; repetition '+str(rep),'template_id':'native GGUF chat renderer'},'settings':{'max_tokens':32,'temperature':0,'seed':20261226,'stream':True,'top_logprobs':0,'thinking':False},'cases':cs}
 validate(s);return s
if __name__=='__main__':
 check()
 if '--check' in sys.argv:sys.exit()
 model,shard,eh,mh=sys.argv[1:5];out=pathlib.Path('out');out.mkdir(exist_ok=True)
 for rep in range(3):
  s=spec(int(shard),rep,eh,mh);prefix=out/('repeat-'+str(rep))
  prefix.with_suffix('.plan.json').write_text(json.dumps(s,indent=2))
  r=subprocess.run([sys.executable,'-m','rie.cli','capture-local','-','--events'],input=json.dumps(s),capture_output=True,text=True,env={**os.environ,'PYTHONPATH':'rie/src'},timeout=3200)
  prefix.with_suffix('.events.jsonl').write_text(r.stderr);prefix.with_suffix('.receipt.json').write_text(r.stdout)
  if r.returncode:raise SystemExit(r.returncode)
  b=json.loads(r.stdout);assert b['plan_sha256']==sha(s) and b['planned']==24
  print('rep',rep,'complete',b['completed'],'/',b['planned'],flush=True)
