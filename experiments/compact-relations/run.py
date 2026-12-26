import json,sys,pathlib,subprocess,os,hashlib,re
from rie.local_model import sha,validate,payload
p=pathlib.Path('experiments/compact-relations');q=p.parent/'commitment-holdout'
raw=(q/'fixtures.json').read_bytes();assert hashlib.sha256(raw).hexdigest()=='c3d5d7b60bfe0c492b031e83536d45376776cb41a301b846a34183f34f1182dc'
rows=json.loads(raw)['rows'];assert len(rows)==8
SOURCE='Read only the supplied source. Copy up to four short exact continuous substrings that express its most central factual relationships, with quantities, comparisons, populations or periods if present. One span per line, prefix Q: then the exact text. Do not invent, paraphrase or judge any candidate. No commentary.'
CLAIM='Read only the supplied candidate. Identify its independently checkable factual commitments INCLUDING any added qualifier. Copy one or two exact continuous substrings that together cover those commitments. One span per line, prefix Q: then exact text. Do not use any outside source, paraphrase, or judge truth. No commentary.'
TASK='Evaluate the ENTIRE candidate only against the supplied source. Three short lines: VERDICT: SUPPORTED (all commitments follow), REFUTED (source explicitly establishes incompatible fact in identical scope), or UNKNOWN (otherwise unresolved). EVIDENCE: shortest exact relevant source span, or NONE if not established; REASON: one short sentence naming decisive relation or extra qualifier. Valid calculation or weakening counts as support. Missing evidence is not contradiction. Do not cite candidate text as source.'
def spec(model,shard,engine_hash,model_hash,cs,stage):
 s={'schema':1,'consent':'explicit-local-capture','backend':'llama.cpp','port':8081,'model':'rie-model','provenance':{'engine_version':'b11147','engine_sha256':engine_hash,'model_sha256':model_hash,'cache_condition':'fresh engine per shard; independent query histories; staged '+stage+'; paired transport grouping for extraction ONLY','template_id':'native GGUF chat renderer; not token-matched'},'settings':{'max_tokens':160,'temperature':0,'seed':20261226,'stream':True,'top_logprobs':0,'thinking':False},'cases':cs};validate(s);return s
def selected(shard):return [r for i,r in enumerate(rows) if i%4==shard]
def case(cid,pair,arm,text):return dict(id=cid,pair=pair,relation='invariance',condition=arm,expected='UNKNOWN',messages=[dict(role='user',content=text)])
def plans(shard):
 sel=selected(shard);sources=[];claims=[]
 for i,r in enumerate(sel):
  sources.append(case(r['id']+'-source','transport-source',str(i),'SOURCE:\n'+r['source']+'\n\nTASK:\n'+SOURCE))
  for j,c in enumerate(sorted(r['cases'],key=lambda x:x['id'])):
   claims.append(case(c['id']+'-candidate',f'transport-claim-{i}-{j//2}',str(j%2),'CANDIDATE:\n'+c['claim']+'\n\nTASK:\n'+CLAIM))
 return sources,claims
def exact_spans(text,receipt,limit=4):
 # Fail closed on incomplete or non-exact extraction. No inferred semantic coverage.
 if receipt['status']!='COMPLETE':return {'status':'OPEN_'+receipt['status'],'spans':[],'receipt':receipt['receipt_sha256']}
 spans=[];invalid=0
 for line in receipt['text'].splitlines():
  m=re.fullmatch(r'\s*Q:\s*(.*?)\s*',line)
  if not m:
   if line.strip():invalid+=1
   continue
  q=m.group(1)
  if not q or text.count(q)!=1:invalid+=1;continue
  off=text.index(q);spans.append({'start':off,'end':off+len(q),'text':q})
 if not spans or invalid or len(spans)>limit or len({(x['start'],x['end']) for x in spans})!=len(spans):return {'status':'OPEN_FORMAT_OR_ANCHOR','spans':[],'receipt':receipt['receipt_sha256']}
 return {'status':'EXACT_SPANS_ONLY_COVERAGE_UNVERIFIED','spans':spans,'receipt':receipt['receipt_sha256']}
def finals(shard,ledger):
 cs=[]
 for i,r in enumerate(selected(shard)):
  for j,c in enumerate(sorted(r['cases'],key=lambda x:x['id'])):
   base=f"SOURCE:\n{r['source']}\n\nCANDIDATE:\n{c['claim']}\n\nTASK:\n{TASK}"
   for arm in (('compact','isolated') if (i+j)%2==0 else ('isolated','compact')):
    extra=''
    if arm=='isolated':
     s=ledger[r['id']+'-source'];k=ledger[c['id']+'-candidate']
     # Expose only exact anchor coordinates/text; digests retained externally; no gold or asserted coverage.
     extra='\n\nADVISORY INDEPENDENT PRE-PASS (not a verdict; coverage unverified; raw text controls):\n'+json.dumps({'source':{a:b for a,b in s.items() if a!='receipt'},'candidate':{a:b for a,b in k.items() if a!='receipt'}},ensure_ascii=False,separators=(',',':'))
    cs.append(case(c['id']+'-'+arm,c['id'],arm,base+extra))
 return cs
def capture(s,out,stage):
 (out/(stage+'-plan.json')).write_text(json.dumps(s,indent=2));r=subprocess.run([sys.executable,'-m','rie.cli','capture-local','-','--events'],input=json.dumps(s),capture_output=True,text=True,env={**os.environ,'PYTHONPATH':'rie/src'},timeout=3200)
 (out/(stage+'-events.jsonl')).write_text(r.stderr);(out/(stage+'-receipt.json')).write_text(r.stdout)
 if r.returncode:raise SystemExit(r.returncode)
 b=json.loads(r.stdout);assert b['plan_sha256']==sha(s) and b['planned']==len(s['cases']); print(stage,'COMPLETE',b['completed'],'/',b['planned'],flush=True);return {r['id']:r for r in b['responses']}
def check():
 count=0
 for sh in range(4):
  s,c=plans(sh);mock={x['id']:{'status':'OPEN','spans':[],'receipt':'0'*64} for x in s+c};f=finals(sh,mock);assert len(s)==2 and len(c)==8 and len(f)==16
  for a,stage in [(s,'source'),(c,'candidate'),(f,'final')]:spec('qwen25-14b',sh,'a'*64,'b'*64,a,stage);count+=len(a)
  for i in range(0,len(f),2):assert f[i]['pair']==f[i+1]['pair'] and f[i]['messages'][0]['content'].split('\n\nADVISORY')[0]==f[i+1]['messages'][0]['content'].split('\n\nADVISORY')[0]
 assert count*4==416
 for txt,status in [('Q: fact','EXACT_SPANS_ONLY_COVERAGE_UNVERIFIED'),('Q: invented','OPEN_FORMAT_OR_ANCHOR'),('Q: fact\nother','OPEN_FORMAT_OR_ANCHOR')]:assert exact_spans('fact source',{'status':'COMPLETE','text':txt,'receipt_sha256':'test'})['status']==status
 print('416 planned calls; 256 final paired; exact span controls PASS')
if __name__=='__main__':
 if '--check' in sys.argv:check();sys.exit()
 model,shard,eh,mh=sys.argv[1:5];shard=int(shard);out=pathlib.Path('out');out.mkdir(exist_ok=True)
 s,c=plans(shard);sr=capture(spec(model,shard,eh,mh,s,'source'),out,'source');cr=capture(spec(model,shard,eh,mh,c,'candidate'),out,'candidate');ledger={}
 for r in selected(shard):
  k=r['id']+'-source';ledger[k]=exact_spans(r['source'],sr[k])
  for cc in r['cases']:
   k=cc['id']+'-candidate';ledger[k]=exact_spans(cc['claim'],cr[k],limit=2)
 (out/'ledger.json').write_text(json.dumps(ledger,indent=2,ensure_ascii=False));capture(spec(model,shard,eh,mh,finals(shard,ledger),'final'),out,'final')
