# SPDX-License-Identifier: AGPL-3.0-or-later
"""Read only actual frozen receipts; retain incomplete jobs and format errors."""
import collections,difflib,hashlib,json,math,pathlib,statistics,sys
HERE=pathlib.Path(__file__).resolve().parent
def mean(xs):return statistics.mean(xs) if xs else None
def median(xs):return statistics.median(xs) if xs else None
def token_edit(a,b):
 return [{'op':op,'a':[i,j],'b':[k,l],'a_ids':a[i:j],'b_ids':b[k:l]} for op,i,j,k,l in difflib.SequenceMatcher(a=a,b=b,autojunk=False).get_opcodes() if op!='equal']
def margin(row,j,shift):
 return row['candidate_logits'][(j+shift)%4]-row['candidate_logits'][shift%4]
def main(paths):
 plan_raw=(HERE/'plan.json').read_bytes();plan_hash=hashlib.sha256(plan_raw).hexdigest();assert plan_hash==(HERE/'plan.sha256').read_text().strip()
 plan=json.loads(plan_raw);key={r['call_id']:r for r in plan['calls']}
 models={}
 for p in paths:
    f=json.loads(pathlib.Path(p).read_text());m=f['meta'];assert m['plan_sha256']==plan_hash
    shards=models.setdefault((m['model'],m['revision']),{})
    assert m['shard'] not in shards
    ids=m['digit_ids'];assert len(set(ids))==4
    seen={}
    for r in f['rows']:
      c=key[r['call_id']];assert all(r[k]==v for k,v in c.items()) and r['shard']==m['shard']
      assert r['call_id'] not in seen and r['token_ids']==r['prompt_token_ids']
      assert len(r['generated_token_ids'])==1 and r['generated_token_ids'][0]==r['argmax']
      assert len(r['candidate_logits'])==len(r['candidate_probs'])==4 and all(math.isfinite(x) for x in r['candidate_logits'])
      assert r['emitted']==(str(ids.index(r['argmax'])) if r['argmax'] in ids else None)
      seen[r['call_id']]=r
    if m['status']=='COMPLETE':assert len(seen)==166
    shards[m['shard']]=seen
 out=[]
 for (model,rev),shards in sorted(models.items()):
    rows={k:v for r in shards.values() for k,v in r.items()};obs=[];repeats=[]
    for r in plan['calls']:
      if r['repeat']!=1:continue
      a,b=rows.get(r['id']+'-0'),rows.get(r['call_id'])
      if a and b:repeats.append({'id':r['id'],'same_tokens':a['token_ids']==b['token_ids'],'same_emitted':a['emitted']==b['emitted'],'max_margin_difference':max(abs(margin(a,j,r['mapping_shift'])-margin(b,j,r['mapping_shift'])) for j in [1,2,3])})
    for g in plan['contrasts']:
      z={k:rows.get(v+'-0') for k,v in g['prompts'].items()}
      if any(x is None for x in z.values()):continue
      s=g['mapping_shift'];j=g['step']
      def delta(a,b):return [margin(z[b],k,s)-margin(z[a],k,s) for k in [1,2,3]]
      x=delta('base','invalid');y=delta('alias_base','alias_edit');c=[u-v for u,v in zip(x,y)]
      ts={a:z[a]['token_ids'] for a in z};e1=token_edit(ts['base'],ts['invalid']);e2=token_edit(ts['alias_base'],ts['alias_edit'])
      obs.append({**g,'invalid_delta':x,'alias_delta':y,'semantic_contrast':c,'target_contrast':c[j-1],
       'delta_rank':x.index(max(x))+1,'contrast_rank':c.index(max(c))+1,
       'invalid_token_edits':e1,'alias_token_edits':e2,'identical_token_edit':e1==e2,
       'equal_token_lengths':len({len(t) for t in ts.values()})==1,
       'visible':{a:z[a]['emitted'] for a in z},'visible_correct':{a:z[a]['emitted']==z[a]['expected_digit'] for a in z},
       'all_correct':all(r['emitted']==r['expected_digit'] for r in z.values())})
    def summarize(rr):return {'n':len(rr),'positive_contrast':sum(o['target_contrast']>0 for o in rr),'median_contrast':median([o['target_contrast'] for o in rr]),'mean_contrast':mean([o['target_contrast'] for o in rr]),'invalid_delta_rank_hit':sum(o['delta_rank']==o['step'] for o in rr),'contrast_rank_hit':sum(o['contrast_rank']==o['step'] for o in rr),'fixed_step1_hits':sum(o['step']==1 for o in rr),'all_visible_correct':sum(o['all_correct'] for o in rr),'visible_correct_by_arm':{arm:sum(o['visible_correct'][arm] for o in rr) for arm in ['base','invalid','alias_base','alias_edit']},'equal_token_lengths':sum(o['equal_token_lengths'] for o in rr),'identical_token_edit':sum(o['identical_token_edit'] for o in rr)}
    # Identity and shifted mapping compared at nominally identical semantic condition.
    by=collections.defaultdict(dict)
    for o in obs:by[(o['topic'],o['actor'],o['rename'],o['reverse'],o['step'])][o['mapping_shift']]=o
    paired=[v for v in by.values() if set(v)=={0,2}]
    summary={'all':summarize(obs),'identical_token_edit':summarize([o for o in obs if o['identical_token_edit']]),'by_step':{str(j):summarize([o for o in obs if o['step']==j]) for j in [1,2,3]},'by_mapping':{str(s):summarize([o for o in obs if o['mapping_shift']==s]) for s in [0,2]},'by_topic':{t:summarize([o for o in obs if o['topic']==t]) for t in plan['subject_codes']},'mapping_pairs':len(paired),'positive_both_mappings':sum(x[0]['target_contrast']>0 and x[2]['target_contrast']>0 for x in paired)}
    out.append({'model':model,'revision':rev,'calls_observed':len(rows),'calls_planned':498,'primary_observed':sum(r['repeat']==0 for r in rows.values()),'shards':sorted(shards),'repeats':repeats,'summary':summary,'observations':obs})
 print(json.dumps([{k:v for k,v in d.items() if k!='observations'} for d in out],indent=2))
 (HERE/'analysis-results.json').write_text(json.dumps(out,indent=2))
if __name__=='__main__':main(sys.argv[1:])
