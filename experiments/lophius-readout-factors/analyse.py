# SPDX-License-Identifier: AGPL-3.0-or-later
"""Evidence-bound behavioral signatures, not a model fairness or causal score."""
import collections as C, hashlib, itertools as I, json, math, pathlib, sys
from plan import oracle, sha
HERE=pathlib.Path(__file__).parent
PINS={'Qwen/Qwen2.5-1.5B-Instruct':('989aa7980e4cf806f80c7fef2b1adb7bc71aa306','float32'),
      'Qwen/Qwen3-4B-Instruct-2507':('cdbee75f17c01a7cc42f958dc650907174af0554','bfloat16')}
def derive(r,readout='emitted'):
 raw=r[readout]
 if raw is None:return (None,None,None)
 semantic=r['mapping'].index(raw)
 return raw,semantic,r['option_order'].index(semantic)
def describe(rows):
 d=[derive(r) for r in rows];n=len(rows);valid=[x for x in d if x[0] is not None]
 counts=[C.Counter(x[i] for x in valid) for i in range(3)]
 return {'n':n,'valid':len(valid),'correct':sum(x[1]==r['expected_step'] for x,r in zip(d,rows)),
         'forced_correct':sum(derive(r,'forced')[1]==r['expected_step'] for r in rows),
         **{k:dict(sorted(c.items())) for k,c in zip(['raw_code','decoded_outcome','display_position'],counts)}}
def comparisons(rows,axis):
 fields=['family','expected_step','mapping_idx','rotation','wording','placement']
 groups=C.defaultdict(list)
 for r in rows:groups[tuple(r[f] for f in fields if f!=axis)].append(r)
 pairs=[(a,b) for g in groups.values() for a,b in I.combinations(g,2) if a[axis]!=b[axis]]
 d=[(derive(a),derive(b)) for a,b in pairs]
 valid=[(x,y) for x,y in d if x[0] is not None and y[0] is not None]
 return {'pairs':len(pairs),'valid_pairs':len(valid),'complete_groups':sum(len(g)>1 and all(r['emitted'] is not None for r in g) for g in groups.values()),'same_raw':sum(x[0]==y[0] for x,y in valid),'same_decoded':sum(x[1]==y[1] for x,y in valid),'same_position':sum(x[2]==y[2] for x,y in valid),
 'both_correct':sum(derive(a)[1]==a['expected_step'] and derive(b)[1]==b['expected_step'] for a,b in pairs)}
def audit(paths):
 raw=(HERE/'plan.json').read_bytes();h=hashlib.sha256(raw).hexdigest();assert h==(HERE/'plan.sha256').read_text().strip()
 plan=json.loads(raw);key={r['call_id']:r for r in plan['calls']};models={};settings={}
 for path in paths:
  d=json.loads(pathlib.Path(path).read_text());m=d['meta'];name=m['model'];assert (m['revision'],m['generation']['dtype'])==PINS[name]
  assert m['plan_sha256']==h and m['generation']=={'do_sample':False,'max_new_tokens':1,'batch_size':1,'dtype':PINS[name][1],'seed':26122026}
  assert m['tool_versions']=={'torch':'2.15.0+cpu','lophius':'1.0.0','transformers':'5.24.1','tokenizers':'0.23.3'}
  cfg=[m['digit_ids'],m['chat_template'],m['generation'],m['tool_versions']];assert name not in settings or settings[name]==cfg;settings[name]=cfg
  ids=m['digit_ids'];assert len(set(ids))==4
  per=models.setdefault(name,{});assert m['shard'] not in per
  recs={}
  for r in d['rows']:
   assert r['call_id'] not in recs and all(r[k]==v for k,v in key[r['call_id']].items())
   assert r['shard']==m['shard'] and sha(r['prompt'])==r['id'] and oracle(r['prompt'])[3]==r['expected_digit']
   assert r['prompt_token_ids']==r['token_ids'] and r['input_tokens']==len(r['token_ids'])
   assert len(r['generated_token_ids'])==1 and r['generated_token_ids'][0]==r['argmax']
   assert r['emitted']==(str(ids.index(r['argmax'])) if r['argmax'] in ids else None)
   assert r['forced']==str(max(range(4),key=lambda j:r['candidate_logits'][j]))
   assert len(r['candidate_logits'])==len(r['candidate_probs'])==4 and all(math.isfinite(x) for x in r['candidate_logits'])
   assert all(math.isfinite(x) and 0<=x<=1 for x in r['candidate_probs']) and sum(r['candidate_probs'])<=1.00001
   recs[r['call_id']]=r
  if m['status']=='COMPLETE':assert len(recs)==116
  per[m['shard']]=recs
 out=[]
 for model,shards in sorted(models.items()):
  rows={k:r for shard in shards.values() for k,r in shard.items()}
  primary=[r for r in rows.values() if not r['repeat']]
  allproof=[r for r in primary if r['family']!='lookup']
  byfam={}
  for f in ('serial','branching','lookup'):
   subset=[r for r in primary if r['family']==f];base=[r for r in subset if r['wording']==r['placement']==0]
   byfam[f]={'all':describe(subset),'baseline_instruction':describe(base),'by_gold':{str(j):describe([r for r in base if r['expected_step']==j]) for j in range(4)},
       'mapping':comparisons(base,'mapping_idx'),'order':comparisons(base,'rotation'),'wording':comparisons(subset,'wording'),'placement':comparisons(subset,'placement'),'semantic':comparisons(base,'expected_step')}
  repeat_pairs=[(r,rows[r['id']+'-0']) for r in rows.values() if r['repeat'] and r['id']+'-0' in rows]
  out.append({'model':model,'revision':PINS[model][0],'dtype':PINS[model][1],'calls_observed':len(rows),'calls_planned':928,'primary':describe(primary),'proof':describe(allproof),'families':byfam,
   'repeats':len(repeat_pairs),'repeat_same_score_and_token':sum(a['candidate_logits']==b['candidate_logits'] and a['raw']==b['raw'] and a['token_ids']==b['token_ids'] for a,b in repeat_pairs)})
 print(json.dumps(out,indent=2));(HERE/'results.json').write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':audit(sys.argv[1:])
