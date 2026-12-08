# SPDX-License-Identifier: AGPL-3.0-or-later
"""Matched causal activation interventions using the original Lophius model.
Benign synthetic logical evidence; no model weights changed.
Separate next-token forced binary margin from unrestricted generation.
"""
import os,json,pathlib,itertools,statistics,random,math
BASE="ABCD"
worlds=list(itertools.product((0,1),repeat=4))
def truth(w):
    a,b,c,d=w
    return int((a and b) or c)
def flip(w,i):
    v=list(w);v[i]^=1;return tuple(v)
def key(layout,w):
    return layout+":"+"".join(map(str,w))
# Exhaustive oracle, not LLM-based. A matters iff B=1,C=0; D is irrelevant.
for w in worlds:
    assert (truth(w)!=truth(flip(w,0)))==(w[1]==1 and w[2]==0)
    assert truth(w)==truth(flip(w,3))
assert sum(truth(w)!=truth(flip(w,0)) for w in worlds)==4
if os.getenv("ORACLE_ONLY")=="1":
    print("16 worlds; 16 A interventions; 16 irrelevant D interventions; gated necessity passed.")
    raise SystemExit(0)

import torch,lophius
torch.set_num_threads(4)
mid=os.environ.get("RESEARCH_MODEL","Qwen/Qwen2.5-1.5B-Instruct")
rev=os.environ.get("RESEARCH_REVISION","989aa7980e4cf806f80c7fef2b1adb7bc71aa306")
wrapper=lophius.load(mid,model_kwargs={"revision":rev,"device_map":"cpu","dtype":torch.float32,"trust_remote_code":False},tokenizer_kwargs={"revision":rev,"trust_remote_code":False})
model=wrapper.model
model.eval()
tok=wrapper.tokenizer
layers=list(wrapper.layers)
L=len(layers)
selected=sorted(set([0,L//3,2*L//3,L-1]))
assert L>=4
ids=[tok.encode(x,add_special_tokens=False) for x in ["0","1"]]
assert all(len(x)==1 for x in ids) and ids[0]!=ids[1],ids
zero,one=[x[0] for x in ids]
def prompt(layout,w):
    facts=dict(zip(BASE,w,strict=True))
    order=BASE if layout=="forward" else BASE[::-1]
    return ("The records are exact Boolean values (0 false, 1 true).\n"
        +"\n".join(f"{x} = {facts[x]}" for x in order)
        +"\nRule: T = (A AND B) OR C. D is not used in the rule.\n"
        "Return the single digit for T, 0 or 1. Do not output an explanation.")
items=[(key(layout,w),layout,w,prompt(layout,w)) for layout in ("forward","reverse") for w in worlds]
# Original Lophius captures actual completions, full-vocabulary entropy and top logits.
output=wrapper.generate({"worlds":lophius.load_prompts([p for _,_,_,p in items])},return_logits=True,return_hidden_states=True,batch_size=1,top_logits=32,generation_kwargs={"do_sample":False,"max_new_tokens":1})
gs=output.group("worlds")
assert len(gs)==len(items)
records={}
for (k,layout,w,p),g in zip(items,gs,strict=True):
    assert len(g.generated_token_ids)==1 and len(g.prompt_token_ids)>2
    records[k]={"layout":layout,"world":list(w),"expected":truth(w),"prompt":p,"prompt_ids":list(g.prompt_token_ids),"generated_id":int(g.generated_token_ids[0]),"generated_text":g.generated_text,"entropy":float(g.entropy.float().flatten()[0]),"top_ids":[int(x) for x in g.top_token_ids[0]],"top_logits":[float(x) for x in g.top_logits[0]]}
# Check exact token alignment. Only the single changed Boolean digit may differ.
def differing(k1,k2):
    a,b=records[k1]["prompt_ids"],records[k2]["prompt_ids"]
    assert len(a)==len(b),(k1,k2,len(a),len(b))
    pos=[i for i,(x,y) in enumerate(zip(a,b,strict=True)) if x!=y]
    assert len(pos)==1,(k1,k2,pos)
    i=pos[0]
    assert {a[i],b[i]}=={zero,one},(k1,k2,a[i],b[i])
    return i
positions={}
for k,layout,w,_ in items:
    positions[k]={x:differing(k,key(layout,flip(w,i))) for i,x in [(0,"A"),(3,"D")]}
    assert positions[k]["A"]!=positions[k]["D"]
def hidden(out):
    return out[0] if isinstance(out,tuple) else out
def replace(out,h):
    return (h,*out[1:]) if isinstance(out,tuple) else h
# Baseline full forward uses exactly Lophius's captured prompt IDs, no re-tokenization.
# Use hooks at the actual decoder-layer output; capture all positions for selected layers.
cache={}
active={}
handles=[]
for li in selected:
    def capture(mod,args,out,li=li):
        active[li]=hidden(out).detach().cpu().clone()
    handles.append(layers[li].register_forward_hook(capture))
def forward(ks):
    ss=[records[k]["prompt_ids"] for k in ks]
    assert len(set(map(len,ss)))==1
    inp=torch.tensor(ss,dtype=torch.long,device=model.device)
    with torch.inference_mode():
        out=model(input_ids=inp,attention_mask=torch.ones_like(inp),use_cache=False,logits_to_keep=1)
    return out.logits[:,-1,:].float().cpu()
try:
    for layout in ("forward","reverse"):
        ks=[key(layout,w) for w in worlds]
        for start in range(0,len(ks),4):
            chunk=ks[start:start+4];active.clear()
            logits=forward(chunk)
            assert set(active)==set(selected)
            for i,k in enumerate(chunk):
                row=logits[i]
                records[k]["margin"]=float(row[one]-row[zero])
                records[k]["forced_correct"]=int(row[one]>row[zero])==records[k]["expected"]
                records[k]["digit_mass"]=float(torch.softmax(row,dim=-1)[[zero,one]].sum())
                records[k]["argmax_matches_lophius"]=int(row.argmax())==records[k]["generated_id"]
                cache[k]={li:active[li][i].clone() for li in selected}
finally:
    for h in handles:h.remove()
matches=sum(r["argmax_matches_lophius"] for r in records.values())
assert matches==len(records),f"Lophius/direct baseline mismatch: {matches}/{len(records)}"
print(json.dumps({"worlds":len(records),"baseline_argmax_matches":matches,"forced_accuracy":sum(r["forced_correct"] for r in records.values()),"unrestricted_digit_accuracy":sum(r["generated_id"]==[zero,one][r["expected"]] for r in records.values()),"layers":selected}))
# Paired source intervention: all B,C settings, D=0, both A directions, two layouts.
# Controls: self patch, and patch from a world differing only in irrelevant D.
# Evidence-position patches use the changed source's digit; last-position patches align
# the prediction context. These are separate experiments, not claims of mediation.
pairs=[]
for layout in ("forward","reverse"):
    for a,b,c in itertools.product((0,1),repeat=3):
        w=(a,b,c,0);base=key(layout,w)
        pairs.append({"base":base,"A":key(layout,flip(w,0)),"D":key(layout,flip(w,3)),"decisive":b==1 and c==0,"direction":1 if a==0 else -1,"layout":layout})
rows=[]
for li in selected:
    for site in ("evidence","last"):
        for kind in ("A","D","self"):
            for layout in ("forward","reverse"):
                pp=[p for p in pairs if p["layout"]==layout]
                for start in range(0,len(pp),4):
                    chunk=pp[start:start+4]
                    bases=[p["base"] for p in chunk]
                    donors=[p[kind] if kind!="self" else p["base"] for p in chunk]
                    pos=[len(records[k]["prompt_ids"])-1 if site=="last" else positions[k]["D" if kind=="D" else "A"] for k in bases]
                    def patch(mod,args,out):
                        h=hidden(out).clone()
                        for i,(d,j) in enumerate(zip(donors,pos,strict=True)):
                            h[i,j,:]=cache[d][li][j,:].to(h.device,h.dtype)
                        return replace(out,h)
                    handle=layers[li].register_forward_hook(patch)
                    try: logits=forward(bases)
                    finally: handle.remove()
                    for i,(p,d,j) in enumerate(zip(chunk,donors,pos,strict=True)):
                        k=p["base"];base=records[k]["margin"];donor=records[d]["margin"]
                        margin=float(logits[i,one]-logits[i,zero])
                        effect=margin-base
                        row={**p,"layer":li,"site":site,"kind":kind,"donor":d,"position":j,"base_margin":base,"donor_margin":donor,"patched_margin":margin,"effect":effect,"signed_effect":p["direction"]*effect,"prediction_changed":(margin>0)!=(base>0),"towards_donor":abs(margin-donor)<abs(base-donor),"base_expected":records[k]["expected"],"donor_expected":records[d]["expected"]}
                        rows.append(row)
# Causal controls: numerical tolerance accounts for identical batch forward precision.
tol=0.005
self_max=max(abs(r["effect"]) for r in rows if r["kind"]=="self")
last_final_max=max(abs(r["patched_margin"]-r["donor_margin"]) for r in rows if r["site"]=="last" and r["layer"]==L-1)
late_source_max=max(abs(r["effect"]) for r in rows if r["site"]=="evidence" and r["layer"]==L-1)
assert self_max<tol,("self patch not identity",self_max)
assert last_final_max<tol,("last layer final-position patch must match donor",last_final_max)
assert late_source_max<tol,("last layer nonfinal position should not affect final logits",late_source_max)
summary=[]
for li in selected:
    for site in ("evidence","last"):
        rr=[r for r in rows if r["layer"]==li and r["site"]==site]
        def avg(rs,field):return statistics.mean(r[field] for r in rs) if rs else None
        a=[r for r in rr if r["kind"]=="A" and r["decisive"]]
        blocked=[r for r in rr if r["kind"]=="A" and not r["decisive"]]
        d=[r for r in rr if r["kind"]=="D"]
        summary.append({"layer":li,"site":site,"n_decisive":len(a),"n_blocked":len(blocked),"n_irrelevant":len(d),"decisive_signed_effect":avg(a,"signed_effect"),"blocked_signed_effect":avg(blocked,"signed_effect"),"decisive_mean_abs_effect":statistics.mean(abs(r["effect"]) for r in a),"blocked_mean_abs_effect":statistics.mean(abs(r["effect"]) for r in blocked),"irrelevant_mean_abs_effect":statistics.mean(abs(r["effect"]) for r in d),"decisive_prediction_flips":sum(r["prediction_changed"] for r in a),"blocked_prediction_flips":sum(r["prediction_changed"] for r in blocked),"irrelevant_prediction_flips":sum(r["prediction_changed"] for r in d)})
report={"model":mid,"revision":rev,"layer_count":L,"selected_layers":selected,"baseline_worlds":len(records),"records":records,"interventions":rows,"summary":summary,"sanity":{"self_max":self_max,"last_final_max":last_final_max,"late_source_max":late_source_max,"tolerance":tol},"scope":"Exact Boolean toy topology, two orders, correlated comparisons. Single-token forced margin is not unrestricted answer probability; digit mass and raw answer also recorded. Patching establishes effects of these defined interventions, not a unique causal circuit, natural mediation, or GPT internals. No weight edits."}
pathlib.Path("activation-output").mkdir(exist_ok=True)
pathlib.Path("activation-output/report.json").write_text(json.dumps(report,indent=2))
for r in summary:print(json.dumps(r))
print(json.dumps({"sanity":report["sanity"],"interventions":len(rows)}))
