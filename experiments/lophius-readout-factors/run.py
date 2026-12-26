# SPDX-License-Identifier: AGPL-3.0-or-later
"""Actual Lophius first-token generation; no forced candidate or weight edit."""
import hashlib, importlib.metadata, json, os, pathlib, time, math, sys
HERE=pathlib.Path(__file__).resolve().parent
def hashbytes(x):return hashlib.sha256(x).hexdigest()
def main():
 import torch, lophius
 from transformers import LogitsProcessor
 torch.set_num_threads(4);torch.manual_seed(26122026)
 model=os.environ['RESEARCH_MODEL'];rev=os.environ['RESEARCH_REVISION'];shard=int(os.environ['SHARD'])
 raw=(HERE/'plan.json').read_bytes();assert hashbytes(raw)==(HERE/'plan.sha256').read_text().strip()
 plan=json.loads(raw);rows=[r for r in plan['calls'] if r['shard']==shard];assert len(rows)==116
 dtype_name=os.environ['DTYPE'];assert dtype_name in ('float32','bfloat16');dtype=getattr(torch,dtype_name)
 model_obj=lophius.load(model,model_kwargs={'revision':rev,'device_map':'cpu','dtype':dtype,'trust_remote_code':False},tokenizer_kwargs={'revision':rev,'trust_remote_code':False})
 tokenizer=model_obj.tokenizer;digits='0123'
 digit_ids=[tokenizer.encode(x,add_special_tokens=False) for x in digits];assert all(len(x)==1 for x in digit_ids)
 digit_ids=[x[0] for x in digit_ids];assert len(set(digit_ids))==4
 class Capture(LogitsProcessor):
    def __init__(self):self.rows=[]
    def __call__(self,input_ids,scores):
      assert input_ids.shape[0]==scores.shape[0]==1
      z=scores[0].float();probs=torch.softmax(z,dim=-1)
      self.rows.append({'token_ids':input_ids[0].tolist(),'candidate_logits':[float(z[i]) for i in digit_ids],
          'candidate_probs':[float(probs[i]) for i in digit_ids],'argmax':int(z.argmax()),'argmax_logit':float(z.max())})
      return scores
 out=HERE/'output';out.mkdir(exist_ok=True)
 versions={p:importlib.metadata.version(p) for p in ['torch','lophius','transformers','tokenizers']}
 meta={'model':model,'revision':rev,'shard':shard,'plan_sha256':hashbytes(raw),'tool_versions':versions,
       'digit_ids':digit_ids,'chat_template':tokenizer.chat_template,'generation':{'do_sample':False,'max_new_tokens':1,'batch_size':1,'dtype':dtype_name,'seed':26122026},'status':'RUNNING'}
 records=[]
 def save(status):
    meta['status']=status
    p=out/'report.json';tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps({'meta':meta,'rows':records},ensure_ascii=False,allow_nan=False));tmp.replace(p)
 save('RUNNING')
 for i in range(0,len(rows),20):
    chunk=rows[i:i+20];cap=Capture();start=time.monotonic()
    result=model_obj.generate({'experiment':lophius.load_prompts([r['prompt'] for r in chunk])},return_logits=True,return_hidden_states=True,batch_size=1,top_logits=32,generation_kwargs={'do_sample':False,'max_new_tokens':1,'logits_processor':[cap]})
    gs=result.group('experiment');assert len(gs)==len(cap.rows)==len(chunk)
    for row,g,z in zip(chunk,gs,cap.rows,strict=True):
      pt=[int(x) for x in g.prompt_token_ids];gen=[int(x) for x in g.generated_token_ids]
      assert pt==z['token_ids'] and len(gen)==1 and gen[0]==z['argmax']
      hidden=g.first_token_hidden_states.float()
      emitted=digits[digit_ids.index(gen[0])] if gen[0] in digit_ids else None
      rec={**row,**z,'prompt_token_ids':pt,'generated_token_ids':gen,'raw':g.generated_text,'emitted':emitted,
         'forced':digits[max(range(4),key=lambda j:z['candidate_logits'][j])],
         'entropy':float(g.entropy.float().flatten()[0]),'input_tokens':len(pt),
         'top_token_ids':g.top_token_ids.tolist(),'top_logits':g.top_logits.float().tolist(),
         'hidden_shape':list(hidden.shape),'first_token_hidden_norm':float(hidden.norm())}
      assert all(math.isfinite(x) for x in rec['candidate_logits']+rec['candidate_probs']+[rec['entropy'],rec['first_token_hidden_norm']])
      records.append(rec)
    print(f'{model} shard {shard}: {len(records)}/{len(rows)} first tokens, chunk {time.monotonic()-start:.1f}s',flush=True)
    save('RUNNING')
 assert len(records)==len(rows)
 save('COMPLETE')
if __name__=='__main__':main()
