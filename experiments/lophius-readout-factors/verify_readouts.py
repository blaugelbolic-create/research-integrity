# SPDX-License-Identifier: AGPL-3.0-or-later
"""Independent audit of actual score receipts and conditional response signatures."""
import collections as C, itertools as I, json, math, sys, pathlib
from analyse import audit, derive, describe, comparisons
def run(paths):
 audit(paths)
 groups=C.defaultdict(list); configs={}
 for p in paths:
  d=json.loads(pathlib.Path(p).read_text());m=d['meta'];name=m['model'];configs[name]=m
  groups[name].extend(d['rows'])
 out={}
 for name,rows in groups.items():
  ids=configs[name]['digit_ids']; seen=set()
  for r in rows:
   assert r['call_id'] not in seen;seen.add(r['call_id'])
   t=r['top_token_ids'][0]; z=r['top_logits'][0]; l=r['candidate_logits']; p=r['candidate_probs']
   assert len(t)==len(z)==32 and len(set(t))==32
   assert all(math.isfinite(x) for x in z+[r['argmax_logit'],r['entropy'],r['first_token_hidden_norm']])
   assert all(a>=b for a,b in zip(z,z[1:]))
   assert r['argmax'] in t and abs(z[t.index(r['argmax'])]-r['argmax_logit'])<=max(.02,abs(r['argmax_logit'])*.0041)
   for i in range(4):
    assert l[i]<=r['argmax_logit']+1e-6
    if ids[i] in t:assert abs(z[t.index(ids[i])]-l[i])<=max(.02,abs(l[i])*.0041)
    for j in range(i):
     if p[i]>1e-35 and p[j]>1e-35:assert abs(math.log(p[i]/p[j])-(l[i]-l[j]))<.001
   if r['emitted'] is not None:assert r['raw']==r['emitted']
  main=[r for r in rows if not r['repeat']]
  stats={}
  for family in ['serial','branching','lookup']:
   f=[r for r in main if r['family']==family];base=[r for r in f if r['wording']==r['placement']==0]
   stats[family]={'all':describe(f),'base':describe(base),'not_code':dict(C.Counter(r['raw'] for r in f if r['emitted'] is None)),
     'forced_gold':{str(k):sum(derive(r,'forced')[1]==k for r in base if r['expected_step']==k) for k in range(4)},
     'actual_gold':{str(k):[sum(r['expected_step']==k for r in base),sum(derive(r)[1]==k for r in base if r['expected_step']==k)] for k in range(4)},
     'forced_base':describe([{**r,'emitted':r['forced']} for r in base]),
     'forced_comparisons':{a:comparisons([{**r,'emitted':r['forced']} for r in (f if a in ('wording','placement') else base)],a) for a in ('mapping_idx','rotation','expected_step','wording','placement')},
     'instruction_variants':{str((w,p)):describe([r for r in f if r['wording']==w and r['placement']==p]) for w,p in I.product(range(2),repeat=2)}}
  reps=[r for r in rows if r['repeat']]
  idx={r['call_id']:r for r in rows}
  out[name]={'rows':len(rows),'unique':len(main),'repeated':len(reps),'repeat_all_match':sum(all(r[k]==idx[r['id']+'-0'][k] for k in ('token_ids','raw','candidate_logits','candidate_probs','argmax','top_token_ids','top_logits','entropy','first_token_hidden_norm')) for r in reps if r['id']+'-0' in idx),'families':stats}
 pathlib.Path(__file__).with_name('independent-checks.json').write_text(json.dumps(out,indent=2)+'\n')
 print('verified native scores, token correspondence and softmax ratios:',sum(len(v) for v in groups.values()),'actual receipts')
if __name__=='__main__':run(sys.argv[1:])
