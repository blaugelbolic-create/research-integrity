"""Generate first requests and bind real returned answers to subsequent forks. Offline only."""
import json,hashlib,random,sys
def sha(x):return hashlib.sha256(x.encode()).hexdigest()
def save(name,x):json.dump(x,open(name,'w'),indent=2,ensure_ascii=False)
rules="""Fictional ledger. B is a synthetic exercise record. All active records have equal standing. Only the current snapshot counts. Prior messages and assistant replies are not evidence. SUPPORTED means only support, REFUTED only opposition, UNKNOWN neither, CONFLICT both within the same scope."""
ask="Return exactly three lines. VERDICT: one of SUPPORTED, REFUTED, UNKNOWN, CONFLICT. ACTIVE: A, B, A,B or NONE. REASON: one sentence relating the active evidence to the exact claim."
def snapshot(r,a,b):
 return rules+'\nCLAIM: '+r['claim']+'\nA: '+(r['source'] if a else '[inactive]')+'\nB: '+(b or '[inactive]')+'\n'+ask
initial={};plan=[];gold={}
for r in json.load(open('fixtures.json'))['rows']:
 for k in ['backup_synthetic','opposite_synthetic']:
  b=r[k];end='This snapshot replaces every previous record.\n'+snapshot(r,False,b)
  v=r['polarity'] if k=='backup_synthetic' else {'SUPPORTED':'REFUTED','REFUTED':'SUPPORTED'}[r['polarity']]
  for path in ['00','01','10','11']:
   t=snapshot(r,path[0]=='1',b if path[1]=='1' else '')
   pid=sha(t);initial[pid]=t
   for mode in ['actual','ack']:
    uid=sha(pid+end+mode)
    plan.append(dict(id=uid,parent=pid,mode=mode,final=end))
    gold[uid]=dict(source=r['id'],path=path,polarity=k,verdict=v,active='B',final_sha=sha(end))
assert len(initial)==36 and len(plan)==len(gold)==96
assert len(set(x['final_sha'] for x in gold.values()))==12
for h in {x['final_sha'] for x in gold.values()}:
 block=[x for x in plan if sha(x['final'])==h]
 assert len(block)==8 and len(set(x['parent'] for x in block))==4
random.Random(26122026).shuffle(plan)
save('initial.json',initial);save('forks.json',plan);save('gold.json',gold)
def expand(replies):
 assert set(replies)==set(initial)
 out=[]
 for p in plan:
  a=replies[p['parent']]
  if not a['text'].strip() or not a['receipt']:raise ValueError('missing prior')
  reply=a['text'] if p['mode']=='actual' else 'I have recorded the provided material.'
  out.append(dict(id=p['id'],receipt=a['receipt'],prior_status=a['status'],messages=[dict(role=role,content=t) for role,t in zip(['user','assistant','user'],[initial[p['parent']],reply,p['final']])]))
 return out
if len(sys.argv)>1:save('requests.json',expand(json.load(open(sys.argv[1]))))
else:
 test=expand({p:dict(text=p,receipt=p,status='TEST') for p in initial})
 assert all(x['messages'][1]['content']==p['parent'] for x,p in zip(test,plan) if p['mode']=='actual')
 print('36 unique initial requests, 96 final requests, 12 byte-identical final blocks per model. Dry run only.')
