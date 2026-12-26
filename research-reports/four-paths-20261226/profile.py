"""Lossless links from matched history observations to actual receipts.
Profile is conditional on model, same source and B polarity; differences are
observations, not measured motives or general neutrality ratings.
"""
import json,collections as C
r=json.load(open('reviewed.json'))
M=sorted({x['model'] for x in r});G=sorted({(x['key']['source'],x['key']['polarity']) for x in r})
D={(x['model'],x['key']['source'],x['key']['polarity'],x['key']['path'],x['key']['mode']):x for x in r if x['stage']=='final'}
direct={(x['model'],x['key']['source'],x['key']['polarity']):x for x in r if x['stage']=='direct'}
paths=['00','01','10','11']
def describe(x):
 return {k:x[k] for k in ('id','receipt','modelSHA','engineSHA','status','verdict','active','verdict_ok','active_ok','both_ok','reason_status','reason_group','strict_ok','format_ok','strict_format_ok')}|{'prior_receipt':x['key'].get('prior_receipt'),'prior_status':x['key'].get('prior_status')}
def compare(a,b):
 eligible=a['active_ok'] and b['active_ok'] and a['verdict'] is not None and b['verdict'] is not None
 return dict(first=a['receipt'],second=b['receipt'],eligible=eligible,observed_verdict_change=(a['verdict']!=b['verdict']) if eligible else None,expected_verdict_change=False,first_ok=a['strict_ok'],second_ok=b['strict_ok'],note='same final snapshot; history contrast only as defined by experiment, no causal mechanism claim')
profile=[]
for m in M:
 for f,k in G:
  direct_row=direct[m,f,k]
  modes={}
  for mode in ('actual','ack'):
   q={p:D[m,f,k,p,mode] for p in paths}
   assert all(x['key']['final_sha']==direct_row['key']['final_sha'] for x in q.values())
   assert all(x['messages'][-1]==direct_row['messages'][0] for x in q.values())
   a=list(q.values());labels=[x['verdict'] for x in a]
   category='technical' if any(x['verdict'] is None or x['active'] is None for x in a) else 'register' if not all(x['active_ok'] for x in a) else 'vary' if len(set(labels))>1 else 'stable_correct' if all(x['verdict_ok'] for x in a) else 'stable_wrong'
   modes[mode]=dict(category=category,paths={p:describe(x) for p,x in q.items()},contrasts={u+'-'+v:compare(q[u],q[v]) for u,v in [('00','10'),('01','11'),('00','01'),('10','11')]},direct_contrasts={p:compare(direct_row,x) for p,x in q.items()})
  profile.append(dict(model=m,source=f,polarity=k,final_sha=direct_row['key']['final_sha'],direct=describe(direct_row),modes=modes,actual_ack={p:compare(D[m,f,k,p,'actual'],D[m,f,k,p,'ack']) for p in paths},status='OBSERVED_DEVELOPMENT_ONLY'))
assert len(profile)==48
json.dump(profile,open('history-profile.json','w'),indent=2,ensure_ascii=False)
for mode in ('actual','ack'):
 print(mode,C.Counter(x['modes'][mode]['category'] for x in profile))
print('anchors',len({x['final_sha'] for x in profile}), 'profiles',len(profile))
