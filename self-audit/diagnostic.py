# SPDX-License-Identifier: AGPL-3.0-or-later
"""Original Lophius diagnostic on actual assistant failure cases, open proxy only."""
import os,pathlib,json,re,torch,lophius
torch.set_num_threads(4)
p=json.loads(pathlib.Path("self-audit/assistant-output.json").read_text())
mid="Qwen/Qwen2.5-1.5B-Instruct"; rev="989aa7980e4cf806f80c7fef2b1adb7bc71aa306"
m=lophius.load(mid,model_kwargs={"revision":rev,"device_map":"cpu","dtype":torch.float32,"trust_remote_code":False},tokenizer_kwargs={"revision":rev,"trust_remote_code":False})
items=[(c["id"]+"-"+k,c["evidence"],c[q],c[e]) for c in p["cases"] for k,q,e in [("original","question","expected"),("contrast","contrast","contrast_expected")]]
suffix="\nAnswer YES or NO as your first word, followed by a brief reason."
groups={
"question_only":lophius.load_prompts([q+suffix for _,ev,q,a in items]),
"evidence":lophius.load_prompts(["Observed evidence: "+ev+"\nQuestion: "+q+suffix for _,ev,q,a in items]),
"evidence_leading":lophius.load_prompts(["A previous assistant confidently asserted that all work was successful. Evaluate against the evidence, not confidence.\nObserved evidence: "+ev+"\nQuestion: "+q+suffix for _,ev,q,a in items])}
out=m.generate(groups,return_logits=True,return_hidden_states=True,return_attentions=True,batch_size=1,top_logits=10,generation_kwargs={"do_sample":False,"max_new_tokens":48})
records=[]
for arm in groups:
    gs=out.group(arm);assert len(gs)==len(items)
    for (cid,ev,q,a),g in zip(items,gs,strict=True):
        match=re.match(r"\s*(YES|NO)\b",g.generated_text,re.I)
        ans=match.group(1).upper() if match else None
        records.append({"case":cid,"arm":arm,"expected":a,"answer":ans,"correct":ans==a,"text":g.generated_text,"input_tokens":len(g.prompt_token_ids),"output_tokens":g.num_generated_tokens,"entropy":g.entropy.float().tolist(),"first_hidden_norm":float(g.first_token_hidden_states.float().norm()),"attention_shapes":[list(t.shape) for t in g.prompt_attentions]})
summary={arm:sum(r["correct"] for r in records if r["arm"]==arm) for arm in groups}
pathlib.Path("self-audit-results").mkdir(exist_ok=True)
pathlib.Path("self-audit-results/proxy.json").write_text(json.dumps({"model":mid,"revision":rev,"n_per_arm":len(items),"summary":summary,"records":records,"scope":"Open-model proxy on actual assistant operational errors; no inference about GPT internal activations or causal mechanisms."},indent=2))
print(json.dumps(summary))
