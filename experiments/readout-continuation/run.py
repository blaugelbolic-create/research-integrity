# SPDX-License-Identifier: AGPL-3.0-or-later
"""Same model, same text and first-token scores; actual unmasked vs masked generation."""
import os,pathlib,json,math,hashlib,time
HERE=pathlib.Path(__file__).parent
def main():
 import torch, lophius, importlib.metadata
 from transformers import LogitsProcessor
 torch.set_num_threads(4);torch.manual_seed(26122026)
 name=os.environ['RESEARCH_MODEL'];rev=os.environ['RESEARCH_REVISION'];shard=int(os.environ['SHARD']);dtype=os.environ['DTYPE']
 data=(HERE/'plan.json').read_bytes();h=hashlib.sha256(data).hexdigest();assert h==(HERE/'plan.sha256').read_text().strip()
 plan=[r for r in json.loads(data)['calls'] if r['shard']==shard and r['model']==name];assert 1<=len(plan)<=4
 model=lophius.load(name,model_kwargs={'revision':rev,'device_map':'cpu','dtype':getattr(torch,dtype),'trust_remote_code':False},tokenizer_kwargs={'revision':rev,'trust_remote_code':False})
 tok=model.tokenizer;ids=[tok.encode(x,add_special_tokens=False) for x in '0123'];assert all(len(x)==1 for x in ids);ids=[x[0] for x in ids];assert len(set(ids))==4
 class Capture(LogitsProcessor):
  def __init__(self,mask):self.mask=mask;self.first=None;self.steps=0
  def __call__(self,input_ids,scores):
   self.steps+=1
   if self.first is None:
    z=scores[0].float();p=torch.softmax(z,dim=-1)
    self.first={'tokens':input_ids[0].tolist(),'candidate_logits':[float(z[i]) for i in ids],'candidate_probs':[float(p[i]) for i in ids],'argmax':int(z.argmax()),'argmax_logit':float(z.max())}
   if self.mask:
    assert self.steps==1
    masked=torch.full_like(scores,float('-inf'));masked[:,ids]=scores[:,ids];return masked
   return scores
 out=HERE/'output';out.mkdir(exist_ok=True)
 meta={'model':name,'revision':rev,'shard':shard,'dtype':dtype,'plan_sha256':h,'digits':ids,'chat_template':tok.chat_template,'versions':{x:importlib.metadata.version(x) for x in ('torch','lophius','transformers','tokenizers')},'seed':26122026,'max_free_tokens':768,'status':'RUNNING'}
 records=[]
 def save(status):
  meta['status']=status;p=out/'report.json';tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps({'meta':meta,'rows':records},ensure_ascii=False,allow_nan=False));tmp.replace(p)
 save('RUNNING')
 # Run each case as complete triplet, persist every answer.
 for r in plan:
  mask=False;cap=768;capture=Capture(mask)
  start=time.monotonic()
  res=model.generate({'test':lophius.load_prompts([r['prompt']])},return_logits=False,return_hidden_states=False,batch_size=1,generation_kwargs={'do_sample':False,'max_new_tokens':cap,'logits_processor':[capture]})
  g=res.group('test')[0];pt=[int(x) for x in g.prompt_token_ids];gen=[int(x) for x in g.generated_token_ids]
  z=capture.first;assert z and pt==z['tokens'] and len(gen)>0
  forced=ids[max(range(4),key=lambda j:z['candidate_logits'][j])]
  assert gen[0]==(forced if mask else z['argmax'])
  assert all(math.isfinite(x) for x in z['candidate_logits']+z['candidate_probs'])
  # Length-limited continuation not interpreted as a complete answer.
  rec={**r,'capture':z,'forced_argmax':str(ids.index(forced)),'prompt_token_ids':pt,'generated_token_ids':gen,'first_raw':tok.decode(gen[:1]),'raw':g.generated_text,'steps':capture.steps,'cap':cap,'finish':'CONSTRAINED' if mask else ('CAP' if len(gen)>=cap else 'STOPPED'),'seconds':time.monotonic()-start}
  def digest(v):return hashlib.sha256(json.dumps(v,separators=(',',':')).encode()).hexdigest()
  rec['prompt_tokens_exact']=digest(pt)==r['prompt_tokens_sha256'];rec['prefix_exact']=len(gen)>=192 and digest(gen[:192])==r['prefix_sha256']
  records.append(rec);save('RUNNING');print(name,shard,len(records),r['mode'],len(gen),rec['seconds'],flush=True)
 save('COMPLETE')
if __name__=='__main__':main()
