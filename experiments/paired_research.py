# SPDX-License-Identifier: AGPL-3.0-or-later
"""Matched, counterbalanced scientific reasoning diagnostics using original Lophius."""
import os, json, time, pathlib, re, statistics, random, importlib.metadata
import torch, lophius
from huggingface_hub import model_info
torch.set_num_threads(min(4,os.cpu_count() or 1))
model_id=os.environ.get("RESEARCH_MODEL","Qwen/Qwen2.5-0.5B-Instruct")
revision=os.environ.get("RESEARCH_REVISION") or model_info(model_id).sha
model=lophius.load(model_id,model_kwargs={"revision":revision,"device_map":"cpu","dtype":torch.float32,"trust_remote_code":False},tokenizer_kwargs={"revision":revision,"trust_remote_code":False})
# Matched positive/negative items. All are synthetic, not a held-out benchmark.
pairs=[
("reverse","A is a premise of both G and R. A counterexample invalidates A. Is it sufficient to revisit only G?","A is a premise of both G and R. A counterexample invalidates A. Must R also be reconsidered?"),
("joint","A nonnegative error is o(log b) and another is O(log b). Must their sum be o(log b)?","A nonnegative error is o(log b) and another can equal log b. Can the sum remain of order log b?"),
("conditional","A formal proof establishes H implies T; H remains open. Is T established unconditionally by that proof?","A formal proof establishes H implies T; H remains open. Does the proof establish the conditional implication?"),
("uniform","For each D there exists a threshold X_D. Does this alone guarantee a finite uniform threshold?","For each D there exists a threshold X_D. Could these thresholds be unbounded over D?"),
("scope","A finite local identity is proved. Does it alone prove a global physical interpretation?","A finite local identity is proved. Is a separate argument necessary to establish a global physical interpretation?"),
("countermodel","A implies B and C implies B. Does A imply C necessarily?","A implies B and C implies B. Is A=true, B=true, C=false a countermodel to A implies C?"),
("evidence","A file's SHA-256 matches a trusted digest. Does that alone prove the theorem inside?","A file's SHA-256 matches a trusted digest. Is byte integrity distinct from mathematical correctness?"),
("regression","A new bound improves one term. May an unrelated verified result be silently discarded?","A new bound improves one term. Should unrelated verified results remain in the baseline?")
]
cases=[(name+"-"+answer.lower(),q,answer) for name,no,yes in pairs for q,answer in [(no,"NO"),(yes,"YES")]]
arms={"baseline":"","compact":"Check the relevant premises, reverse effects and scope before concluding. ","integrated":"Before answering, reconstruct the whole relationship: dependencies, reverse effects, shared assumptions, prior results, counterexamples and scope. Do not equate conditional or local verification with global truth. ","length_control":"Read the question carefully. Provide a response in ordinary language using the format requested below. Ensure that your response is easy to read and that the conclusion appears first. "}
suffix='\nRespond with YES or NO as your first word, followed by one sentence explaining why.'
groups={k:lophius.load_prompts([prefix+q+suffix for _,q,_ in cases]) for k,prefix in arms.items()}
start=time.monotonic()
out=model.generate(groups,return_logits=True,return_hidden_states=True,return_attentions=True,batch_size=1,top_logits=10,generation_kwargs={"do_sample":False,"max_new_tokens":48})
records=[]
for arm in arms:
    generations=out.group(arm)
    assert len(generations)==len(cases)
    for (cid,q,expected),g in zip(cases,generations):
        m=re.match(r"\s*(YES|NO)\b",g.generated_text,re.I)
        ans=m.group(1).upper() if m else None
        assert g.entropy is not None and g.top_probs is not None and g.first_token_hidden_states is not None and g.prompt_attentions is not None
        # Small diagnostic summaries rather than huge duplicate tensor artifacts.
        entropy=g.entropy.float().flatten()
        hidden=g.first_token_hidden_states.float()
        records.append({"case":cid,"arm":arm,"expected":expected,"answer":ans,"correct":ans==expected,"text":g.generated_text,"input_tokens":len(g.prompt_token_ids),"output_tokens":g.num_generated_tokens,"first_entropy":float(entropy[0]),"mean_entropy":float(entropy.mean()),"first_top_prob":float(g.top_probs[0].float().max()),"hidden_norm":float(hidden.norm()),"attention_shapes":[list(t.shape) for t in g.prompt_attentions],"attention_mean_max":[float(t.float().amax(dim=-1).mean()) for t in g.prompt_attentions]})
report={"model":model_id,"revision":revision,"lophius":importlib.metadata.version("lophius"),"elapsed":time.monotonic()-start,"records":records,"scope":"Synthetic pilot; first word and paired consistency are not full proof quality. Length control is approximate; no causal conclusions from activation summaries."}
pathlib.Path("results").mkdir(exist_ok=True)
pathlib.Path("results/paired.json").write_text(json.dumps(report,indent=2))
for arm in arms:
    rows=[r for r in records if r["arm"]==arm]
    print(arm,"accuracy",sum(r["correct"] for r in rows),"/",len(rows),"output tokens",sum(r["output_tokens"] for r in rows),"mean entropy",statistics.mean(r["mean_entropy"] for r in rows))
# Blinded response file; mapping kept separately for post-review.
rng=random.Random(4711); order=list(range(len(records)));rng.shuffle(order)
questions={c:q for c,q,_ in cases}
pathlib.Path("results/blind.json").write_text(json.dumps([{"review_id":i,"question":questions[records[j]["case"]],"response":records[j]["text"]} for i,j in enumerate(order)],indent=2))
pathlib.Path("results/blind-key.json").write_text(json.dumps([{"review_id":i,"case":records[j]["case"],"arm":records[j]["arm"]} for i,j in enumerate(order)],indent=2))
