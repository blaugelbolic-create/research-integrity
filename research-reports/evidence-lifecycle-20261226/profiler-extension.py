"""Exploratory leave-one-source-family-out selection, fixed one followup budget.
Inclusion of preservation arm was motivated by observed data. No prospective validation.
"""
import json,collections as C,pathlib
root=pathlib.Path(__file__).parent
rows=json.load(open(root/'audit-51943379450/reason-reviewed.json'))
M=sorted({x['model'] for x in rows}); cases=sorted({x['case'] for x in rows})
D={(x['model'],x['case'],x['key']['arm']):x for x in rows if x['key']['history']=='actual'}
arms=['conflict','superseded','withdrawn','backup-withdrawn']
out={}
for metric in ('explicit','semantic','all'):
 def fail(x):
  if metric=='explicit':return x['status']=='COMPLETE' and not x['both_ok'] and x['verdict'] is not None and x['active'] is not None
  if metric=='semantic':return x['status']=='COMPLETE' and ((not x['both_ok'] and x['verdict'] is not None and x['active'] is not None) or x['reason_status']=='ERROR')
  return not x['strict_ok']
 info={'fixed':{},'adaptive':{}}
 for a in arms:info['fixed'][a]={'by_model':{m:sum(fail(D[m,c,a]) for c in cases) for m in M},'total':sum(fail(D[m,c,a]) for m in M for c in cases)}
 for strat in ('pool','specific'):
  encounters=[]
  for m in M:
   for c in cases:
    counts={a:sum(fail(D[mm,cc,a]) for mm in M for cc in cases if cc!=c and (strat=='pool' or mm==m)) for a in arms}
    choice=max(arms,key=counts.get)
    encounters.append(dict(model=m,case=c,choice=choice,hit=bool(fail(D[m,c,choice])),training_counts=counts))
  info['adaptive'][strat]={'hits':sum(x['hit'] for x in encounters),'choices':dict(Counter:=C.Counter(x['choice'] for x in encounters)),'records':encounters}
 info['oracle']=sum(any(fail(D[m,c,a]) for a in arms) for m in M for c in cases)
 out[metric]=info
print({m:{'fixed':{k:v['total'] for k,v in x['fixed'].items()},'adaptive':{k:v['hits'] for k,v in x['adaptive'].items()},'oracle':x['oracle']} for m,x in out.items()})
json.dump(out,open(root/'audit-51943379450/profiler-extension.json','w'),indent=2)
