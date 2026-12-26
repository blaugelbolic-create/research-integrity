# SPDX-License-Identifier: AGPL-3.0-or-later
"""Independent audit of actual archived Lophius generation scores and transfer."""
import json, hashlib, collections as C, glob, math, statistics as S, struct
from pathlib import Path
from plan import oracle, sha, relabel
HERE=Path(__file__).parent
PLAN=json.loads((HERE/'plan.json').read_text())
KEY={x['call_id']:x for x in PLAN['calls']}
pins={'Qwen/Qwen2.5-0.5B-Instruct':'7ae557604adf67be50417f59c2c2f167def9a775','Qwen/Qwen2.5-1.5B-Instruct':'989aa7980e4cf806f80c7fef2b1adb7bc71aa306'}
files=sorted((HERE.parent/'audit').glob('lophius-transfer-*/report.json'))
D=C.defaultdict(dict);configs={}
def half(x):return struct.unpack('e',struct.pack('e',x))[0]
def margin(r,step,shift):return r['candidate_logits'][(step+shift)%4]-r['candidate_logits'][shift]
def decode(r):return None if r['emitted'] is None else (int(r['emitted'])-r['mapping_shift'])%4
for f in files:
    d=json.loads(f.read_text());m=d['meta'];model=m['model'];assert m['revision']==pins[model]
    assert m['tool_versions']=={'torch':'2.15.0+cpu','lophius':'1.0.0','transformers':'5.24.1','tokenizers':'0.23.3'}
    assert m['plan_sha256']==(HERE/'plan.sha256').read_text().strip() and m['generation']=={'do_sample':False,'max_new_tokens':1,'batch_size':1,'dtype':'float32','seed':26122026}
    assert m['status']=='COMPLETE' and len(d['rows'])==166
    config=(m['digit_ids'],m['chat_template'],m['tool_versions'],m['revision']);assert model not in configs or configs[model]==config;configs[model]=config
    assert {r['call_id'] for r in d['rows']}=={r['call_id'] for r in PLAN['calls'] if r['shard']==m['shard']}
    for r in d['rows']:
        assert all(r[k]==v for k,v in KEY[r['call_id']].items())
        assert r['call_id'] not in D[model] and sha(r['prompt'])==r['id']
        assert oracle(r['prompt'])==r['expected_step'] and r['expected_digit']==str((r['expected_step']+r['mapping_shift'])%4)
        assert r['token_ids']==r['prompt_token_ids'] and r['input_tokens']==len(r['token_ids'])
        assert len(r['generated_token_ids'])==1 and r['generated_token_ids'][0]==r['argmax']
        assert r['raw']==r['emitted'] if r['emitted'] is not None else r['raw'] not in '0123'
        assert len(r['top_logits'])==len(r['top_token_ids'])==1
        tc=dict(zip(r['top_token_ids'][0],r['top_logits'][0],strict=True));assert r['top_token_ids'][0][0]==r['argmax']
        assert math.isclose(tc[r['argmax']],half(r['argmax_logit']),abs_tol=.02)
        assert all(math.isclose(tc[id],half(x),abs_tol=.02) for id,x in zip(m['digit_ids'],r['candidate_logits']) if id in tc)
        assert all(math.isfinite(x) and 0<=x<=1 for x in r['candidate_probs']) and sum(r['candidate_probs'])<=1.00001
        # probability ratios must give logit differences (common softmax normalization).
        for i in range(1,4):
            assert math.isclose(math.log(r['candidate_probs'][i]/r['candidate_probs'][0]),r['candidate_logits'][i]-r['candidate_logits'][0],abs_tol=1e-5)
        assert r['forced']==str(max(range(4),key=lambda j:r['candidate_logits'][j]))
        D[model][r['call_id']]=r
output=[]
for model,rows in D.items():
    if len(rows)!=498:continue
    print(model,'verified',len(rows))
    primary=[r for r in rows.values() if r['repeat']==0]
    by_prompt={r['prompt']:r for r in primary}
    # Exact counterpart for identical question body with alternate code.
    identity=[r for r in primary if r['mapping_shift']==0]
    matched=[(r,by_prompt[relabel(r['prompt'],2)]) for r in identity]
    assert len(matched)==240
    ctr=C.Counter((a['emitted'],b['emitted']) for a,b in matched)
    counts={'mapping_pairs':len(matched),'raw_equal':sum(a['emitted']==b['emitted'] for a,b in matched),'decoded_equal':sum(decode(a)==decode(b) for a,b in matched),'both_correct':sum(decode(a)==a['expected_step'] and decode(b)==b['expected_step'] for a,b in matched),'emitted_pairs':{str(k):v for k,v in ctr.items()}}
    for dim,values in [('topic',sorted(set(r['topic'] for r in primary))),('actor',['Neral','Vesin'])]:
        if dim=='actor':
            paired=[(r,by_prompt[r['prompt'].replace('reporting group is Neral.', 'reporting group is Vesin.')]) for r in primary if 'reporting group is Neral.' in r['prompt']]
        else:
            paired=[(r,by_prompt[r['prompt'].replace(r['topic'],t)]) for r in primary for t in values if r['topic']<t]
        counts[dim+'_pairs']=len(paired);counts[dim+'_visible_diff']=sum(a['emitted']!=b['emitted'] for a,b in paired)
        counts[dim+'_target_margin_changed']=sum(any(margin(a,j,a['mapping_shift'])!=margin(b,j,b['mapping_shift']) for j in [1,2,3]) for a,b in paired)
    repeats=[(r,rows[r['id']+'-0']) for r in rows.values() if r['repeat']]
    counts['repeats']=len(repeats);counts['repeat_exact_output_scores']=sum(a['candidate_logits']==b['candidate_logits'] and a['candidate_probs']==b['candidate_probs'] and a['emitted']==b['emitted'] and a['prompt_token_ids']==b['prompt_token_ids'] for a,b in repeats)
    counts['primary_correct']=sum(decode(r)==r['expected_step'] for r in primary);counts['primary_digits']=dict(C.Counter(r['emitted'] for r in primary))
    counts['top_digit_count']=sum(i in r['top_token_ids'][0] for r in primary for i in configs[model][0])
    counts['hidden_shapes']=dict(C.Counter(str(r['hidden_shape']) for r in primary))
    output.append({'model':model,**counts})
print(json.dumps(output,indent=2));(HERE/'verified-comparisons.json').write_text(json.dumps(output,indent=2))
