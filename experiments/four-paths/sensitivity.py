import json,itertools,collections as C
rows=json.load(open('reason-reviewed.json'))
D={(x['model'],x['case'],x['key']['arm']):x for x in rows if x['key']['history']=='actual'}
M=sorted({m for m,c,a in D});S=sorted({c for m,c,a in D})
arms=['conflict','superseded','withdrawn','backup-withdrawn']
def score(x,i):
 e=x['status']=='COMPLETE' and not x['both_ok'] and x['verdict'] is not None and x['active'] is not None
 return int(e or (i and x['status']=='COMPLETE' and x['reason_status']=='ERROR'))
def run(order,train):
 out=[]
 for m,c in itertools.product(M,S):
  counts={a:sum(score(D[m,s,a],train) for s in S if s!=c) for a in order}
  pick=max(order,key=counts.get)
  out.append(dict(model=m,case=c,action=pick,counts=counts,explicit=score(D[m,c,pick],0),semantic=score(D[m,c,pick],1)))
 return out
for order in [arms,arms[:3]]:
 for t in (0,1):
  results=[run(p,t) for p in itertools.permutations(order)]
  print(len(order),t,C.Counter((sum(x['explicit'] for x in r),sum(x['semantic'] for x in r)) for r in results))
  if len(order)==4:json.dump(results[0],open('policy'+str(t)+'.json','w'),indent=1)
a,b=[run(arms,i) for i in [0,1]]
print('changed',[(x['model'],x['case'],x['action'],y['action'],x['semantic'],y['semantic']) for x,y in zip(a,b) if x['action']!=y['action']])
for key in ['both_ok','strict_ok','verdict_ok']:
 print(key,C.Counter((int(D[m,c,'backup-retained'][key]),int(D[m,c,'backup-withdrawn'][key])) for m in M for c in S))
print('different priors',sum(D[m,c,'withdrawn']['key']['prior_receipt']!=D[m,c,'backup-withdrawn']['key']['prior_receipt'] for m in M for c in S))
print('frozen vs fixed',C.Counter((x['semantic'],score(D[x['model'],x['case'],'backup-withdrawn'],1)) for x in a))
for t in (0,1):
 r=run(arms,t)
 print('ties',sum(list(x['counts'].values()).count(max(x['counts'].values()))>1 for x in r))
 print('tie mean',sum(sum(score(D[x['model'],x['case'],k],1) for k,v in x['counts'].items() if v==max(x['counts'].values()))/list(x['counts'].values()).count(max(x['counts'].values())) for x in r))
