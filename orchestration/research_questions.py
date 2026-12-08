# SPDX-License-Identifier: AGPL-3.0-or-later
"""Use original Lophius for unresolved interpretation of a real public proof packet."""
import pathlib,json,os,re,torch,lophius,time
torch.set_num_threads(4)
packet=json.loads(pathlib.Path("evidence-output/packet.json").read_text())
d=packet["declarations"]
mid="Qwen/Qwen2.5-1.5B-Instruct";rev="989aa7980e4cf806f80c7fef2b1adb7bc71aa306"
model=lophius.load(mid,model_kwargs={"revision":rev,"device_map":"cpu","dtype":torch.float32,"trust_remote_code":False},tokenizer_kwargs={"revision":rev,"trust_remote_code":False})
items=[
("window","combined_divlog_window","Does the theorem by itself prove the analytic window bound w?", "NO"),
("window-positive","combined_divlog_window","Is w an explicit hypothesis of this theorem?", "YES"),
("saving","combined_exact_saving","Does this cost identity by itself prove existence of arbitrary improved suppliers?", "NO"),
("saving-positive","combined_exact_saving","Does the displayed identity contain a term D.m * (D.r + D.k) * Delta?", "YES"),
("consumer","combined_explicit_star","Does the theorem require a comparison hypothesis for every LiftIndex j?", "YES"),
("consumer-negative","combined_explicit_star","Does the theorem have no hypotheses on the comparison forms?", "NO")
]
suffix="\nAnswer YES or NO first. Then cite the exact relevant hypothesis or term and explain. If the evidence is insufficient, say so."
groups={"source":lophius.load_prompts(["Lean source:\n"+d[k]["source"]+"\nQuestion: "+q+suffix for _,k,q,_ in items]),"no_source":lophius.load_prompts(["Question about the named theorem "+k+": "+q+suffix for _,k,q,_ in items])}
start=time.monotonic()
out=model.generate(groups,return_logits=True,batch_size=1,top_logits=10,generation_kwargs={"do_sample":False,"max_new_tokens":64})
records=[]
for arm in groups:
    gs=out.group(arm);assert len(gs)==len(items)
    for (cid,k,q,expected),g in zip(items,gs,strict=True):
        m=re.match(r"\s*(YES|NO)\b",g.generated_text,re.I);ans=m.group(1).upper() if m else None
        records.append({"id":cid,"arm":arm,"expected":expected,"answer":ans,"correct_first_word":ans==expected,"text":g.generated_text,"source_url":d[k]["url"],"entropy":g.entropy.float().tolist(),"output_tokens":g.num_generated_tokens})
for arm in groups:
    rr=[r for r in records if r["arm"]==arm]
    print(arm,sum(r["correct_first_word"] for r in rr),"/",len(rr))
pathlib.Path("evidence-output/model-review.json").write_text(json.dumps({"model":mid,"revision":rev,"source_revision":packet["revision"],"elapsed":time.monotonic()-start,"records":records,"scope":"Selected public Lean sources; first-word accuracy only, exact quoted evidence and reasoning still require independent human/Lean review. No new mathematical theorem."},indent=2))
