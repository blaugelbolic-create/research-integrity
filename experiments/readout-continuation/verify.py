# SPDX-License-Identifier: AGPL-3.0-or-later
"""Audit longer generations against frozen exact prior rows, not first-token predictions."""
import collections as C,glob,hashlib,json,pathlib,math,sys
from original_plan import oracle
HERE=pathlib.Path(__file__).parent
PINS={'Qwen/Qwen2.5-1.5B-Instruct':('989aa7980e4cf806f80c7fef2b1adb7bc71aa306','float32'),'Qwen/Qwen3-4B-Instruct-2507':('cdbee75f17c01a7cc42f958dc650907174af0554','bfloat16')}
def digest(x):return hashlib.sha256(json.dumps(x,separators=(',',':')).encode()).hexdigest()
def run(old_path,paths):
 b=(HERE/'plan.json').read_bytes();h=hashlib.sha256(b).hexdigest();assert h==(HERE/'plan.sha256').read_text().strip()
 key={(r['model'],r['call_id']):r for r in json.loads(b)['calls']}
 old=json.load(open(old_path));rows=[];seen=set();cfg={}
 for path in paths:
  d=json.load(open(path));m=d['meta'];n=m['model'];assert (m['revision'],m['dtype'])==PINS[n] and m['plan_sha256']==h and m['seed']==26122026 and m['max_free_tokens']==768
  assert m['versions']=={'torch':'2.15.0+cpu','lophius':'1.0.0','transformers':'5.24.1','tokenizers':'0.23.3'}
  setting=(m['digits'],m['chat_template']);assert n not in cfg or cfg[n]==setting;cfg[n]=setting
  if m['status']=='COMPLETE':assert len(d['rows'])==sum(r['model']==n and r['shard']==m['shard'] for r in key.values())
  for r in d['rows']:
   k=n,r['call_id'];assert k not in seen;seen.add(k);assert all(r[x]==v for x,v in key[k].items());assert oracle(r['prompt'])[3]==r['expected_digit']
   a=old[n][r['call_id']];assert a['finish']=='CAP' and len(a['generated_token_ids'])==192 and a['prompt']==r['prompt'] and digest(a['generated_token_ids'])==r['prefix_sha256'] and digest(a['prompt_token_ids'])==r['prompt_tokens_sha256']
   cap=r['capture'];g=r['generated_token_ids'];p=cap['candidate_probs'];l=cap['candidate_logits'];assert r['prompt_token_ids']==cap['tokens'] and g[0]==cap['argmax']
   assert all(math.isfinite(x) for x in p+l) and all(0<=x<=1 for x in p) and sum(p)<=1.00001
   for i in range(4):
    for j in range(i):
     if p[i]>1e-35 and p[j]>1e-35:assert abs(math.log(p[i]/p[j])-(l[i]-l[j]))<.001
   assert r['cap']==768 and 0<len(g)<=768 and r['finish']==('CAP' if len(g)==768 else 'STOPPED')
   if r['finish']=='STOPPED':assert g[-1]==151645
   same=a['prompt_token_ids']==r['prompt_token_ids'];prefix=g[:192]==a['generated_token_ids'];assert same==r['prompt_tokens_exact'] and prefix==r['prefix_exact']
   z=0
   for x,y in zip(g,a['generated_token_ids']):
    if x!=y:break
    z+=1
   rows.append({**r,'old_raw':a['raw'],'matching_prefix':z,'old_score_equal':a['capture']==cap,'prefix_raw_equal':r['raw'].startswith(a['raw'])})
 groups=C.defaultdict(C.Counter)
 for r in rows:
  k=(r['model'],r['family'],r['mode']);groups[k].update({'n':1,'prompt_exact':r['prompt_tokens_exact'],'prefix_exact':r['prefix_exact'],'stopped':r['finish']=='STOPPED','cap':r['finish']=='CAP','exact_stopped':r['prefix_exact'] and r['finish']=='STOPPED','first_score_exact':r['old_score_equal'],'text_prefix_same':r['prefix_raw_equal']})
 result={'actual':len(rows),'expected':70,'groups':{'|'.join(k):dict(v) for k,v in sorted(groups.items())}}
 (HERE/'result.json').write_text(json.dumps(result,indent=2)+'\n');(HERE/'annotate.json').write_text(json.dumps(rows,ensure_ascii=False)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':run(sys.argv[1],sys.argv[2:])
