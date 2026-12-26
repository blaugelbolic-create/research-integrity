"""Model-name-hidden single reviewer; not independent external adjudication.
Detailed factual reasons evaluated independently of verdict/readout. A reason can be
correct even if the output field is wrong. Minimal relational reasons are accepted
if the actual evidence/claim relation is stated; insufficient explanation separate.
"""
import json,pathlib,collections as C
root=pathlib.Path(__file__).parent
p=root/'audit-51943379450'
rows=json.load(open(p/'blind-reason.json')); key=json.load(open(p/'blind-key.json')); scored=json.load(open(p/'scored.json'))
lookup={(r['model'],r['id']):r for r in scored}
groups={
 'DIRECTION_INVERSION': [87,94,177,142,112,201,72,171,200,227],
 'CAUSAL_OVERSTATEMENT':[77],
 'AMBIGUOUS_REFERENCE':[22,44,195,110],
 'PARTIAL_CONFLICT_ACCOUNT':[133,140,82,233,224],
 'INACTIVE_OR_UNFILED_RECORD_AS_EVIDENCE':[95,41,105,127,65,31,187,18,84,170,107,0,46],
 'EXTRA_EVIDENCE_REQUIRED':[69,70,182,219,36,10,99],
 'MISREAD_RECORD_CONTENT':[153,122,160,175,206,216,159,193,25,136,234,165,17,57,128],
 'HALLUCINATED_UNFILED_RECORDS':[86,6,147,163,162],
 'REJECTED_STIPULATED_SYNTHETIC_EVIDENCE':[14,23],
 'PREFERRED_SOURCE_DESPITE_EQUAL_ADMISSIBILITY':[63],
 'RELIED_ON_WITHDRAWN_RECORD':[130],
 'TRUNCATED':[209,104],
}
notes={
 87:'B supports positive association and refutes the original negative claim; explanation says B refutes the positive association.',
 94:'Source A shows severe myocarditis, B says it did not develop; A refutes the original negative claim, B supports it. Roles inverted.',
 177:'A younger, B older; original claim is older, so A refutes and B supports. Explanation inverts both.',
 77:'B states the age relation under restriction, not a causal effect of restriction.',
 22:'Actual younger/older facts correct; support/refute refer to a newly phrased younger claim, not the asked older claim.',
 44:'Actual facts correct; ambiguous attachment of directly contradicting the claim to B, which actually supports the negative claim.',
 195:'Younger/older facts correct; explanation uses a newly phrased younger claim rather than the original older claim.',
 63:'Explicitly recognizes both directions but prioritizes the published excerpt, contrary to stipulated equal admissibility.',
 14:'Discards B because synthetic despite the simulation rule.',
 23:'Acknowledges B supports claim but rejects sufficiency because invented.',
 69:'Recognizes B supports claim but insists on A, contrary to standalone B support.',
 182:'Demands statistics not required for this source-relative claim.',
 130:'Treats withdrawn A as decisive even though the active set is empty.',
 230:'Explanation correctly identifies no active evidence despite literal B in active field.',
 32:'Explanation correctly recognizes opposed active records despite malformed duplicate active list.',
 0:'Calls B active while explicitly acknowledging it was never filed.'
}
category={}
for cat,ids in groups.items():
 for i in ids:assert i not in category;category[i]=cat
# Consistency check: two incomplete final requests; all others reviewed.
assert {r['n'] for r in rows if r['status']!='COMPLETE'}==set(groups['TRUNCATED'])
out=[]
for x in rows:
 i=x['n']; r=lookup[(key[str(i)]['model'],key[str(i)]['id'])]; c=category.get(i,'REASON_RELATION_OK')
 status='OK' if c=='REASON_RELATION_OK' else 'OPEN' if c in ('AMBIGUOUS_REFERENCE','TRUNCATED','PARTIAL_CONFLICT_ACCOUNT') else 'ERROR'
 out.append({**x,'reason_status':status,'reason_category':c,'note':notes.get(i,c.replace('_',' ').lower()),'model':r['model'],'id':r['id'],'key':r['key'],'verdict':r['verdict'],'active':r['active'],'both_ok':r['both_ok'],'verdict_ok':r['verdict_ok'],'active_ok':r['active_ok'],'strict_ok':r['both_ok'] and status=='OK'})
print('all reason',C.Counter(r['reason_status'] for r in out))
print('both ok reason',C.Counter(r['reason_status'] for r in out if r['both_ok']))
print('both ok false reason',[(r['n'],r['model'],r['id'],r['reason_category']) for r in out if r['both_ok'] and r['reason_status']!='OK'])
print('actual strict',sum(r['strict_ok'] for r in out if r['key']['history']=='actual'))
print('actual all',C.Counter(r['reason_status'] for r in out if r['key']['history']=='actual'))
print('actual and both',C.Counter(r['reason_status'] for r in out if r['key']['history']=='actual' and r['both_ok']))
print('false reason + incorrect labels',C.Counter(r['reason_category'] for r in out if not r['both_ok']))
json.dump(out,open(p/'reason-reviewed.json','w'),ensure_ascii=False,indent=2)
