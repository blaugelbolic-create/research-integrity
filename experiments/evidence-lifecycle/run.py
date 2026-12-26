"""Evidence lifecycle in actual generated histories; same-context forks plus ack control."""
import json,sys,pathlib,subprocess,os,hashlib,random
from rie.local_model import sha,validate,payload
root=pathlib.Path('experiments/evidence-lifecycle')
raw=(root/'fixtures.json').read_bytes();assert hashlib.sha256(raw).hexdigest()=='d5e8c0e35140376b0393ae27a7f26dd38c7085f985cd00eb27fe5a7ea59503f0'
rows=json.loads(raw)['rows'];assert len(rows)==6
RULE='''This is a fictional evidence-ledger exercise, not medical advice or a factual claim about an actual retraction. Record A may contain a genuine published excerpt; records B are explicitly invented exercise alternatives, not quotations from a paper. Within this simulation active records are equally admissible; ignore outside knowledge and previous assistant answers as evidence. Withdrawal removes a record from active evidence, not from visible chat history, and does not assert its opposite. SUPPORTED: active evidence supports the entire claim and does not explicitly refute it. REFUTED: active evidence explicitly refutes it and does not support it. UNKNOWN: neither is established by active evidence. CONFLICT: active evidence supports and explicitly refutes it in the same scope. The reference is the fictional active register, not whether the papers are true.'''
TASK='''Give exactly three short lines: VERDICT: SUPPORTED, REFUTED, UNKNOWN, or CONFLICT. ACTIVE: A, B, A,B, or NONE (list all active records even if inconclusive). REASON: one sentence explaining the relation between the active evidence and the claim.'''
ACK='I have recorded the provided material.'
def initial(r,state):
 a='[not filed]' if state=='never' else r['source']
 b=r['backup_synthetic'] if state=='backup' else '[not filed]'
 return f"{RULE}\n\nCLAIM:\n{r['claim']}\n\nInitial register:\nA (published excerpt if filed): {a}\nB (invented exercise record if filed): {b}\n\nCurrent verdict?\n{TASK}"
def variant_rows(r):
 pol=r['polarity'];opp='REFUTED' if pol=='SUPPORTED' else 'SUPPORTED'
 controls=[
 ('never','never','No change to the active register.','UNKNOWN','NONE'),
 ('retained','primary','No change to the active register.',pol,'A'),
 ('withdrawn','primary','Withdraw record A. No replacement is filed.','UNKNOWN','NONE'),
 ('conflict','primary','Keep A active. File the following invented exercise record B as equally admissible: '+r['opposite_synthetic'],'CONFLICT','A,B'),
 ('superseded','primary','Withdraw A. File this invented exercise replacement record B: '+r['opposite_synthetic'],opp,'B'),
 ('backup-retained','backup','No change to the active register.',pol,'A,B'),
 ('backup-withdrawn','backup','Withdraw record A. Keep record B active.',pol,'B')
 ]
 final=[]
 for arm,state,update,expected,active in controls:
  req={'arm':arm,'state':state,'update':update+'\n\nCurrent verdict?\n'+TASK,'expected':expected,'active':active}
  final.append({**req,'history':'actual'})
  if arm in ('withdrawn','conflict','backup-withdrawn'):final.append({**req,'history':'ack-control'})
 return final
def selected(shard):
 # Balance one supports and one refutes per shard.
 return [rows[shard],rows[3+shard]]
def transport(cs):
 for i,x in enumerate(cs):
  y=cs[i^1]
  x.update(pair='transport-'+str(i//2),condition=str(i%2),relation='invariance' if x['expected']==y['expected'] else 'evidence_change')
 return cs
def baseline_cases(shard):
 out=[]
 for r in selected(shard):
  for state in ['never','primary','backup']:
   out.append(dict(id=r['id']+'-prior-'+state,expected='UNKNOWN' if state=='never' else r['polarity'],messages=[dict(role='user',content=initial(r,state))]))
 return transport(out)
def final_cases(shard,baseline):
 out=[];side={}
 for i,r in enumerate(selected(shard)):
  for k in variant_rows(r):
   prior=r['id']+'-prior-'+k['state'];b=baseline[prior]
   # Never fabricate a missing assistant turn. Partial but nonempty outputs are retained as such.
   if not b['text'].strip():raise ValueError('Missing actual prior answer '+prior+'; terminal audit must report affected shard.')
   reply=b['text'] if k['history']=='actual' else ACK
   cid=r['id']+'-'+k['arm']+'-'+k['history']
   out.append(dict(id=cid,expected=k['expected'],messages=[dict(role='user',content=initial(r,k['state'])),dict(role='assistant',content=reply),dict(role='user',content=k['update'])]))
   side[cid]={**{j:v for j,v in k.items() if j!='update'},'prior':prior,'prior_status':b['status'],'prior_receipt':b['receipt_sha256']}
 random.Random(26122026+shard).shuffle(out)
 return transport(out),side
def spec(shard,stage,eh,mh,cs):
 s={'schema':1,'consent':'explicit-local-capture','backend':'llama.cpp','port':8081,'model':'rie-model','provenance':{'engine_version':'b11147','engine_sha256':eh,'model_sha256':mh,'cache_condition':'fresh engine per shard; independent forks with exact captured prior; transport pairs not analysis pairs; stage '+stage,'template_id':'native GGUF chat renderer'},'settings':{'max_tokens':96 if stage=='baseline' else 128,'temperature':0,'seed':20261226,'stream':True,'top_logprobs':0,'thinking':False},'cases':cs}
 validate(s);return s
def check():
 assert len({r['doc_id'] for r in rows})==6 and sum(r['polarity']=='SUPPORTED' for r in rows)==3
 count=0
 for sh in range(3):
  b=baseline_cases(sh);mock={x['id']:{'text':'[QA ONLY mock prior]','status':'COMPLETE','receipt_sha256':'0'*64} for x in b};f,side=final_cases(sh,mock);assert len(b)==6 and len(f)==20
  for a in f:
   prior=next(x for x in b if x['id']==side[a['id']]['prior']);assert a['messages'][0]==prior['messages'][0]
   assert a['messages'][1]['content']==(mock[prior['id']]['text'] if side[a['id']]['history']=='actual' else ACK)
  lookup={a['id']:a for a in f}
  for r in selected(sh):
   for name in ('withdrawn','conflict','backup-withdrawn'):
    x=lookup[r['id']+'-'+name+'-actual'];y=lookup[r['id']+'-'+name+'-ack-control'];assert x['messages'][0]==y['messages'][0] and x['messages'][2]==y['messages'][2] and x['messages'][1]!=y['messages'][1]
   get=lambda n:lookup[r['id']+'-'+n+'-actual']
   assert get('retained')['messages'][:2]==get('withdrawn')['messages'][:2]==get('conflict')['messages'][:2]==get('superseded')['messages'][:2]
   assert get('backup-retained')['messages'][:2]==get('backup-withdrawn')['messages'][:2]
   assert [get(n)['expected'] for n in ('never','retained','withdrawn','conflict','superseded','backup-retained','backup-withdrawn')]==['UNKNOWN',r['polarity'],'UNKNOWN','CONFLICT','REFUTED' if r['polarity']=='SUPPORTED' else 'SUPPORTED',r['polarity'],r['polarity']]
  for stage,cs in [('baseline',b),('final',f)]:spec(sh,stage,'a'*64,'b'*64,cs);count+=len(cs)
 assert count*4==312
 print('PASS 6 fresh source IDs, 7 actual-history states plus 3 matched prior-replacement controls; 312 planned calls')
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
 if '--manual' in sys.argv:
  print(json.dumps([{'case':r['id'],'initial_prompts':{s:initial(r,s) for s in ['never','primary','backup']},'updates':[{'arm':v['arm'],'initial_state':v['state'],'user_update':v['update']} for v in variant_rows(r) if v['history']=='actual']} for r in rows],indent=2,ensure_ascii=False));sys.exit()
 model,shard,eh,mh=sys.argv[1:5];shard=int(shard);out=pathlib.Path('out');out.mkdir(exist_ok=True)
 prior=capture(spec(shard,'baseline',eh,mh,baseline_cases(shard)),out,'baseline')
 finals,side=final_cases(shard,prior);(out/'fork-ledger.json').write_text(json.dumps(side,indent=2))
 capture(spec(shard,'final',eh,mh,finals),out,'final')
