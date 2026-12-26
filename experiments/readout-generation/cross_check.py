# SPDX-License-Identifier: AGPL-3.0-or-later
"""Independent first-step and prior-prefix cross-check."""
import json,glob,collections as C,math,pathlib,sys
def main():
 old=C.defaultdict(dict)
 for p in sorted(glob.glob(sys.argv[1])):
  d=json.load(open(p))
  for r in d['rows']:
   if not r['repeat']:old[d['meta']['model']][r['id']]=r
 new=json.load(open(sys.argv[2]))
 out={}
 for model,rs in new.items():
  rr=list(rs.values())
  matches=[(r,old[model][r['id']]) for r in rr if r['mode']=='free' and r['id'] in old[model]]
  pairs=[(r,rs[r['base_id']+'-constrained']) for r in rr if r['mode']=='free']
  for r in rr:
   z=r['capture'];p=z['candidate_probs'];l=z['candidate_logits'];assert all(0<=x<=1 for x in p) and sum(p)<=1.00001
   for i in range(4):
    for j in range(i):
     if p[i]>1e-35 and p[j]>1e-35:assert abs(math.log(p[i]/p[j])-(l[i]-l[j]))<.001
   if r['finish']=='STOPPED':assert r['generated_token_ids'][-1]==151645
  out[model]={'old_matched':len(matches),'old_prompt_exact':sum(a['prompt_token_ids']==b['prompt_token_ids'] for a,b in matches),'old_first_exact':sum(a['generated_token_ids'][0]==b['generated_token_ids'][0] for a,b in matches),'old_logits_exact':sum(a['capture']['candidate_logits']==b['candidate_logits'] for a,b in matches),'free_constrained_prompt_exact':sum(a['prompt_token_ids']==b['prompt_token_ids'] for a,b in pairs),'free_constrained_scores_exact':sum(a['capture']==b['capture'] for a,b in pairs),'free_constrained_candidate_choice_exact':sum(a['forced_argmax']==b['raw'] for a,b in pairs),'capped':sum(r['finish']=='CAP' for r in rr),'stopped':sum(r['finish']=='STOPPED' for r in rr)}
 print(json.dumps(out,indent=2))
if __name__=='__main__':main()
