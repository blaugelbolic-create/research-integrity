import json,pathlib,copy
from profile import build
from rie.local_model import sha
paths=sorted(pathlib.Path('results').glob('rie-*/receipt.json'))
batches=[json.load(p.open()) for p in paths]
p=build(batches);a=p['profiles']
assert sum(len(v['signatures']) for v in a.values())==48
g=a['llama.cpp/8ccc5cd1f1b3602548715ae25a66ed73fd5dc68a210412eea643eb20eb75a135']
o=a['oxinfer/8ccc5cd1f1b3602548715ae25a66ed73fd5dc68a210412eea643eb20eb75a135']
q=a['llama.cpp/2fde00ce69dd4899c70d020845e2638353015bba0fdf161b3eb965f2bca4464e']
assert g['counts']['decisive_without_decisive_evidence']==o['counts']['decisive_without_decisive_evidence']==16
assert q['counts']['not_fully_observed']==10
assert g['counts']['actor_name_sensitivity']==4 and o['counts']['actor_name_sensitivity']==5
assert p['same_weights_cross_backend'][0]['different_labels']==2
# Change one actual neutral receipt's transport status but keep its raw text: candidate must disappear rather than infer a negative answer.
changed=copy.deepcopy(batches)
target=next(b for b in changed if b['plan']['backend']=='oxinfer' and any(r['id']=='n0-remove' for r in b['responses']))
r=next(r for r in target['responses'] if r['id']=='n0-remove');r['status']='TRUNCATED';r['receipt_sha256']=sha({k:v for k,v in r.items() if k!='receipt_sha256'});target['completed']-=1
new=build(changed)['profiles']['oxinfer/8ccc5cd1f1b3602548715ae25a66ed73fd5dc68a210412eea643eb20eb75a135'];assert new['counts']['decisive_without_decisive_evidence']==15 and new['counts']['not_fully_observed']==1
# Exact duplicate batches are rejected, not treated as replication.
try:build(batches+[batches[0]])
except AssertionError:pass
else:raise AssertionError('duplicate accepted')
# All markers have exact immutable receipts, none attached to incomplete responses.
for v in a.values():
 for s in v['signatures']:
  for m in s['candidate_markers']:
   assert m['status']=='candidate' and all(r['status']=='COMPLETE' and len(r['receipt_sha256'])==64 for r in m['receipts'])
print('profile: 48 families, 192 receipt-linked arms, missing/duplicate/marker gates passed')
