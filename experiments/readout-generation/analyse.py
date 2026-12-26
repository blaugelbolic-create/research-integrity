# SPDX-License-Identifier: AGPL-3.0-or-later
"""Separate literal codes, free-text unresolved cases, and explicit final codes."""
import collections as C,hashlib,json,pathlib,re,sys,math
from original_plan import oracle
HERE=pathlib.Path(__file__).parent
PINS={'Qwen/Qwen2.5-1.5B-Instruct':('989aa7980e4cf806f80c7fef2b1adb7bc71aa306','float32'),'Qwen/Qwen3-4B-Instruct-2507':('cdbee75f17c01a7cc42f958dc650907174af0554','bfloat16')}
def code(text,mode):
 if mode=='reason':
  ms=re.findall(r'^CODE\s*=\s*([0-3])\s*$',text.strip(),re.M|re.I)
  return ms[0] if len(ms)==1 and re.search(r'^CODE\s*=\s*[0-3]\s*$',text.strip().splitlines()[-1],re.I) else None
 return text.strip() if re.fullmatch(r'[0-3]',text.strip()) else None
def check(paths):
 b=(HERE/'plan.json').read_bytes();h=hashlib.sha256(b).hexdigest();assert h==(HERE/'plan.sha256').read_text().strip();key={r['call_id']:r for r in json.loads(b)['calls']}
 allrows=C.defaultdict(dict);cfg={}
 for path in paths:
  d=json.loads(pathlib.Path(path).read_text());m=d['meta'];n=m['model'];assert (m['revision'],m['dtype'])==PINS[n] and m['plan_sha256']==h
  assert m['versions']=={'torch':'2.15.0+cpu','lophius':'1.0.0','transformers':'5.24.1','tokenizers':'0.23.3'};assert m['seed']==26122026 and m['max_free_tokens']==192
  c=(m['digits'],m['chat_template']);assert n not in cfg or cfg[n]==c;cfg[n]=c
  ids=m['digits'];assert len(set(ids))==4
  if m['status']=='COMPLETE':assert len(d['rows'])==18
  for r in d['rows']:
   assert r['call_id'] not in allrows[n] and all(r[k]==v for k,v in key[r['call_id']].items())
   assert r['shard']==m['shard'] and oracle(r['prompt'])[3]==r['expected_digit']
   z=r['capture'];g=r['generated_token_ids'];assert r['prompt_token_ids']==z['tokens'] and g
   forced=ids[max(range(4),key=lambda j:z['candidate_logits'][j])];assert g[0]==(forced if r['mode']=='constrained' else z['argmax'])
   assert all(math.isfinite(v) for v in z['candidate_logits']+z['candidate_probs'])
   assert r['cap']==(1 if r['mode']=='constrained' else 192)
   assert r['finish']==('CONSTRAINED' if r['mode']=='constrained' else 'CAP' if len(g)>=192 else 'STOPPED')
   x=code(r['raw'],r['mode']);r['literal_final_code']=x;r['literal_correct']=x==r['expected_digit'];r['first_code']=str(ids.index(g[0])) if g[0] in ids else None
   allrows[n][r['call_id']]=r
 out={}
 for name,rows in allrows.items():
  g=C.defaultdict(dict)
  for r in rows.values():g[r['base_id']][r['mode']]=r
  pairs=[a for a in g.values() if 'free' in a and 'constrained' in a]
  for a in pairs:assert a['free']['prompt']==a['constrained']['prompt'] and a['free']['prompt_token_ids']==a['constrained']['prompt_token_ids']
  def metric(rr):return {'n':len(rr),'literal_final':sum(r['literal_final_code'] is not None for r in rr),'literal_correct':sum(r['literal_correct'] for r in rr),'first_code':sum(r['first_code'] is not None for r in rr),'first_correct':sum(r['first_code']==r['expected_digit'] for r in rr),'cap':sum(r['finish']=='CAP' for r in rr)}
  out[name]={'total':len(rows),'paired_free_constrained':len(pairs),'paired_first_scores_equal':sum(a['free']['capture']==a['constrained']['capture'] for a in pairs),'complete_triplets':sum(len(a)==3 for a in g.values()),'types':{f:{m:metric([r for r in rows.values() if r['family']==f and r['mode']==m]) for m in ['free','constrained','reason']} for f in ('serial','branching','lookup')}}
 (HERE/'result.json').write_text(json.dumps(out,indent=2)+'\n');(HERE/'annotate.json').write_text(json.dumps(allrows,ensure_ascii=False)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':check(sys.argv[1:])
