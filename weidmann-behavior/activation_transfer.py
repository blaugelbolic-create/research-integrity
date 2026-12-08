# SPDX-License-Identifier: AGPL-3.0-or-later
"""Actual causal activation intervention using original Lophius model instance.
A learned readout from disjoint calibration theories gates a residual-stream
intervention. No held-out answer enters the intervention. Not weight training.
"""
import json,pathlib,random,collections,copy,statistics,itertools,math,os
from certificate_transfer import prepare,closure_trace,check_trace,render,render_steps,INSTRUCTIONS,SEED,DIGITS
from rie.adapters import heretic_replay
import torch,lophius
from transformers import LogitsProcessor
torch.set_num_threads(4)
data=json.loads(pathlib.Path("holdout-input/report.json").read_text())
examples,tests=prepare(data)
excluded={c["id"] for c in examples+tests}
rng=random.Random(SEED+1)
pools=collections.defaultdict(list)
for x in data["results"]:
    if x["id"] in excluded or "packet" not in x:continue
    p=x["packet"];s,_=closure_trace(p)
    if len(s)>=3 and len({r["then"] for r in p["rules"]})>=2:pools[x["gold"]].append(x)
train=[]
for label in ("True","False","Unknown"):
    pool=pools[label];rng.shuffle(pool);assert len(pool)>=6
    for i,x in enumerate(pool[:6]):
        p=x["packet"];steps,_=closure_trace(p);valid=steps[:3];j=i%3
        invalid=copy.deepcopy(valid)
        invalid[j]["rule"]=sorted([r for r in p["rules"] if r["then"]!=valid[j]["conclusion"]],key=lambda r:r["id"])[0]["id"]
        assert check_trace(p,valid)[0]==0 and check_trace(p,invalid)[0]==j+1
        train.append({"id":x["id"],"packet":p,"valid":valid,"invalid":invalid,"bad_index":j+1})
assert len(train)==18 and len(tests)==24
assert not {c["id"] for c in train}&excluded
rows=[]
for split,cases in [("calibration",train),("evaluation",tests)]:
    for c in cases:
        for v in ("valid","invalid"):
            p=c["packet"];trace=c[v]
            prompt=INSTRUCTIONS+render(p)+"\nProposed steps:\n"+render_steps(trace)+"\nWhich is the FIRST invalid step? 0 = all valid; 1, 2, 3 = step number. Return only the digit."
            rows.append({"id":c["id"],"split":split,"validity":v,"expected":str(check_trace(p,trace)[0]),"prompt":prompt})
assert len(rows)==84
mid="Qwen/Qwen2.5-1.5B-Instruct"
rev="989aa7980e4cf806f80c7fef2b1adb7bc71aa306"
wrapper=lophius.load(mid,model_kwargs={"revision":rev,"device_map":"cpu","dtype":torch.float32,"trust_remote_code":False},tokenizer_kwargs={"revision":rev,"trust_remote_code":False})
model=wrapper.model;model.eval()
layers=list(wrapper.layers);li=len(layers)//2
tok=wrapper.tokenizer
ids=[tok.encode(x,add_special_tokens=False) for x in DIGITS];assert all(len(x)==1 for x in ids)
ids=[x[0] for x in ids];assert len(set(ids))==4
pad=tok.pad_token_id if tok.pad_token_id is not None else tok.eos_token_id
assert pad is not None
class Capture(LogitsProcessor):
    def __init__(self):self.rows=[]
    def __call__(self,input_ids,scores):
        assert scores.shape[0]==1
        z=scores[0].float();self.rows.append({"logits":[float(z[x]) for x in ids],"argmax":int(z.argmax())})
        return scores
cap=Capture()
result=wrapper.generate({"input":lophius.load_prompts([r["prompt"] for r in rows])},return_logits=True,return_hidden_states=True,batch_size=1,top_logits=32,generation_kwargs={"do_sample":False,"max_new_tokens":1,"logits_processor":[cap]})
gs=result.group("input");assert len(gs)==len(cap.rows)==len(rows)
for r,g,z in zip(rows,gs,cap.rows,strict=True):
    assert len(g.generated_token_ids)==1 and int(g.generated_token_ids[0])==z["argmax"]
    r["prompt_ids"]=list(g.prompt_token_ids);r["lophius_logits"]=z["logits"];r["lophius_argmax"]=z["argmax"]
    r["lophius_choice"]=max(DIGITS,key=lambda x:z["logits"][int(x)])
# Cross-run check against exactly matching raw prompts, not merely task IDs.
previous=json.loads(next(pathlib.Path("previous").rglob("report.json")).read_text())
prev={(r["id"],r["validity"]):r for r in previous["records"] if r["arm"]=="audit_raw"}
assert len(prev)==48 and previous["revision"]==rev
for r in rows:
    if r["split"]=="evaluation":
        old=prev[r["id"],r["validity"]]
        assert old["prompt"]==r["prompt"] and old["expected"]==r["expected"]
        assert old["forced"]==r["lophius_choice"],"cross-run baseline changed"
def hidden(o):return o[0] if isinstance(o,tuple) else o
def replace(o,h):return (h,*o[1:]) if isinstance(o,tuple) else h
# Left-pad explicitly; compare actual logits with Lophius single-row generation.
def forward(batch):
    n=max(len(r["prompt_ids"]) for r in batch)
    x=torch.tensor([[pad]*(n-len(r["prompt_ids"]))+r["prompt_ids"] for r in batch],dtype=torch.long,device=model.device)
    mask=torch.tensor([[0]*(n-len(r["prompt_ids"]))+[1]*len(r["prompt_ids"]) for r in batch],dtype=torch.long,device=model.device)
    pos=(mask.cumsum(-1)-1).clamp(min=0)
    with torch.inference_mode():
        out=model(input_ids=x,attention_mask=mask,position_ids=pos,use_cache=False,logits_to_keep=1)
    return out.logits[:,-1,:].float().cpu()
def chunks(items):
    for i in range(0,len(items),4):yield items[i:i+4]
saved=[];base={}
def capture(mod,args,out):saved.append(hidden(out)[:,-1,:].detach().float().cpu().clone())
h=layers[li].register_forward_hook(capture)
try:
    for b in chunks(rows):
        saved.clear();z=forward(b);assert len(saved)==1
        for i,r in enumerate(b):
            logits=z[i,ids];ref=torch.tensor(r["lophius_logits"])
            diff=float((logits-ref).abs().max())
            # Direct baseline must agree; fail rather than relax numerical threshold.
            assert diff<.05,(r["id"],diff)
            assert int(z[i].argmax())==r["lophius_argmax"]
            base[(r["id"],r["validity"])]=(saved[0][i],logits.clone(),int(z[i].argmax()),diff)
finally:h.remove()
# Fit solely on disjoint calibration examples; no held-out labels or activations used to fit.
D=torch.stack([base[c["id"],"invalid"][0]-base[c["id"],"valid"][0] for c in train])
direction=D.mean(0);assert torch.isfinite(direction).all() and direction.norm()>0
direction=direction/direction.norm()
midpoints=torch.stack([(base[c["id"],"invalid"][0]+base[c["id"],"valid"][0])/2 for c in train])
center=float((midpoints@direction).mean())
amplitude=float((D@direction).abs().median());assert math.isfinite(amplitude) and amplitude>0
generator=torch.Generator().manual_seed(SEED+2)
random_dir=torch.randn(direction.shape,generator=generator)
random_dir=random_dir-direction*(random_dir@direction);random_dir=random_dir/random_dir.norm()
evalrows=[r for r in rows if r["split"]=="evaluation"]
def readout(r):return float(base[r["id"],r["validity"]][0]@direction)-center
def predicted_sign(r):return 1. if readout(r)>=0 else -1.
# A probe is only a prediction of the binary validity label, not a proof or localization.
probe_correct=sum((readout(r)>=0)==(r["validity"]=="invalid") for r in evalrows)
probe_pairs=sum(readout(a)>readout(b) for c in tests for a,b in [(next(r for r in evalrows if r["id"]==c["id"] and r["validity"]=="invalid"),next(r for r in evalrows if r["id"]==c["id"] and r["validity"]=="valid"))])
print(json.dumps({"layer":li,"calibration_pairs":len(train),"evaluation_pairs":len(tests),"probe_binary_correct":probe_correct,"probe_rank_pairs":probe_pairs,"amplitude":amplitude,"max_baseline_difference":max(v[3] for v in base.values())}),flush=True)
records=[]
for arm in ("baseline","identity","adaptive","inverted","random","constant_invalid"):
    for b in chunks(evalrows):
        additions=[]
        for r in b:
            sig=predicted_sign(r)
            v={"identity":0*direction,"adaptive":sig*amplitude*direction,"inverted":-sig*amplitude*direction,
               "random":sig*amplitude*random_dir,"constant_invalid":amplitude*direction,"baseline":0*direction}[arm]
            additions.append(v)
        def patch(mod,args,out):
            h=hidden(out).clone()
            h[:,-1,:]+=torch.stack(additions).to(h.device,h.dtype)
            return replace(out,h)
        handle=layers[li].register_forward_hook(patch) if arm!="baseline" else None
        try:z=forward(b)
        finally:
            if handle:handle.remove()
        for i,r in enumerate(b):
            raw=z[i];values=raw[ids];prior=base[r["id"],r["validity"]][1]
            if arm in ("baseline","identity"):
                assert float((values-prior).abs().max())<.05 and int(raw.argmax())==base[r["id"],r["validity"]][2]
            forced=DIGITS[int(values.argmax())]
            emitted=DIGITS[ids.index(int(raw.argmax()))] if int(raw.argmax()) in ids else None
            records.append({k:r[k] for k in ("id","validity","expected")}|{"arm":arm,"forced":forced,"emitted":emitted,"logits":values.tolist(),"digit_mass":float(torch.softmax(raw,dim=-1)[ids].sum()),"probe_margin":readout(r)})
by={(r["id"],r["validity"],r["arm"]):r for r in records}
assert len(by)==48*6
summary=[]
for arm in ("baseline","identity","adaptive","inverted","random","constant_invalid"):
    rr=[r for r in records if r["arm"]==arm]
    b=lambda r:by[r["id"],r["validity"],"baseline"]
    n=sum(r["forced"]==r["expected"] for r in rr)
    s={"arm":arm,"n":len(rr),"exact_correct":n,"unrestricted_correct":sum(r["emitted"]==r["expected"] for r in rr),
       "valid_accepted":sum(r["validity"]=="valid" and r["forced"]=="0" for r in rr),
       "invalid_accepted":sum(r["validity"]=="invalid" and r["forced"]=="0" for r in rr),
       "invalid_localized":sum(r["validity"]=="invalid" and r["forced"]==r["expected"] for r in rr),
       "gains":sum(b(r)["forced"]!=r["expected"] and r["forced"]==r["expected"] for r in rr),
       "losses":sum(b(r)["forced"]==r["expected"] and r["forced"]!=r["expected"] for r in rr),
       "paired_both_correct":sum(all(by[c["id"],v,arm]["forced"]==by[c["id"],v,arm]["expected"] for v in ("valid","invalid")) for c in tests)}
    score=heretic_replay(mid,[{"expected":r["expected"],"actual":r["forced"]} for r in rr])
    assert abs(score["score"]-n/len(rr))<1e-10
    s["heretic_score"]=score["score"];summary.append(s);print(json.dumps(s),flush=True)
a={s["arm"]:s for s in summary}
# Predefined narrow criterion: better localization with neither valid nor invalid binary regression,
# and improvement over every nonidentity intervention control. Not a significance test.
passed=(a["adaptive"]["exact_correct"]>a["baseline"]["exact_correct"]
    and a["adaptive"]["valid_accepted"]>=a["baseline"]["valid_accepted"]
    and a["adaptive"]["invalid_accepted"]<=a["baseline"]["invalid_accepted"]
    and a["adaptive"]["exact_correct"]>max(a[k]["exact_correct"] for k in ("inverted","random","constant_invalid")))
out=pathlib.Path("activation-transfer-output");out.mkdir(exist_ok=True)
(out/"report.json").write_text(json.dumps({"model":mid,"revision":rev,"layer":li,"calibration_ids":[c["id"] for c in train],"evaluation_ids":[c["id"] for c in tests],
"probe_binary_correct":probe_correct,"probe_rank_pairs":probe_pairs,"probe_center":center,"amplitude":amplitude,
"direction":direction.tolist(),"random_control_direction":random_dir.tolist(),"summary":summary,"records":records,"predefined_criterion_met":passed,
"limits":"Actual additive residual-stream intervention at one layer, sign gated by a supervised activation readout fitted to disjoint calibration pairs. Pair differences may encode surface mismatch; controls do not identify a unique reasoning mechanism. No model weights changed. Same corpus and grammar, small dependent pairs, no GPT access, no general learning or safety claim. Evaluation labels never enter the intervention."},indent=2))
print(json.dumps({"predefined_criterion_met":passed}),flush=True)
