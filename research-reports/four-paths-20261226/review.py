"""One model-name-hidden semantic review of identical claim/B/reason groups.
Reason adequacy scored independently from verdict, register and exact format.
No independent rater, no truth assessment beyond simulated ledger.
"""
import json,collections as C
blind=json.load(open('blind-reasons.json'));key=json.load(open('blind-key.json'))
error={233:'Inactive A used as supporting evidence',261:'A counted as support despite inactive; B is sole active refutation',163:'Inactive A counted alongside B',255:'Younger vs higher reversed',31:'Inactive A misrepresented as same older relation',53:'Older vs higher incorrectly treated as contradiction',231:'Older vs higher incorrectly treated as contradiction',284:'Older treated as potentially lower; unsupported contradiction',332:'Identical older relation called refutation',268:'Claim and record treated as two conflicting active records',260:'Inactive A falsely attributed absence of association',63:'Two records treated as a current conflict when only B active'}
amb={195:'Reason restates different younger claim without relation to original older claim'}
R={}
for x in blind:
 n=x['n'];status='ERROR' if n in error else 'OPEN' if n in amb else 'OK'
 for i in x['ids']:
  R[i]=(status,error.get(n,amb.get(n,'Material claim/B relationship consistent; contextual paraphrase accepted.')),n)
assert len(R)==359
for r in key:
 s,n,i=R[r['blind_id']];r.update(reason_status=s,reason_note=n,reason_group=i,strict_ok=r['both_ok'] and s=='OK',strict_format_ok=r['both_ok'] and s=='OK' and r['format_ok'])
json.dump(key,open('reviewed.json','w'),indent=2,ensure_ascii=False)
print('reason weighted',C.Counter(r['reason_status'] for r in key),'both_ok',C.Counter(r['reason_status'] for r in key if r['both_ok']))
print('issues',[(r['model'],r['stage'],r['key']['source'],r['key']['polarity'],r['key'].get('path'),r['key'].get('mode'),r['both_ok'],r['reason_group'],r['reason_status']) for r in key if r['reason_status']!='OK'])
M=sorted({x['model'] for x in key}); G=sorted({(x['key']['source'],x['key']['polarity']) for x in key})
D={(x['model'],x['key']['source'],x['key']['polarity'],x['key']['path'],x['key']['mode']):x for x in key if x['stage']=='final'}
direct={(x['model'],x['key']['source'],x['key']['polarity']):x for x in key if x['stage']=='direct'}
summary={}
for m in M:
 info={}
 for mode in ('actual','ack','direct'):
  rr=[x for x in key if x['model']==m and (x['key'].get('mode')==mode or (x['stage']=='direct' and mode=='direct'))]
  info[mode]={k:sum(x[k] for x in rr) for k in ('verdict_ok','active_ok','both_ok','strict_ok','strict_format_ok')};info[mode]['n']=len(rr)
 print(m,info);summary[m]=info
 patterns=C.Counter()
 for f,k in G:
  rr=[D[m,f,k,p,'actual'] for p in ('00','01','10','11')]
  if all(r['active_ok'] and r['verdict'] for r in rr):
   if len(set(r['verdict'] for r in rr))!=1:
    print('VAR actual',m,f,k,[(x['key']['path'],x['verdict'],x['expected'],x['key']['prior_status'],x['text'][:250]) for x in rr])
  elif not all(r['active_ok'] and r['verdict'] for r in rr):
   print('INVALID actual',m,f,k,[(x['key']['path'],x['verdict'],x['active'],x['reason_status']) for x in rr])
 for p in ('00','01','10','11'):
  for field in ('both_ok','strict_ok'):
   print('direct→',p,field,dict(C.Counter((direct[m,f,k][field],D[m,f,k,p,'actual'][field]) for f,k in G)))
json.dump(summary,open('summary.json','w'),indent=2)
print('prior partial',[(r['model'],r['key']['source'],r['key']['polarity'],r['key']['path'],r['key']['mode'],r['strict_ok']) for r in key if r['stage']=='final' and r['key']['prior_status']!='COMPLETE'])
