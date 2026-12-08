# SPDX-License-Identifier: AGPL-3.0-or-later
"""Original Lophius diagnostic experiment; synthetic cases only."""
import os, json, time, pathlib, importlib.metadata, re
import torch
import lophius
from huggingface_hub import model_info

torch.set_num_threads(min(4, os.cpu_count() or 1))
model_id = os.environ.get("RESEARCH_MODEL", "Qwen/Qwen2.5-0.5B-Instruct")
revision = model_info(model_id).sha
model = lophius.load(model_id, model_kwargs={"revision":revision,"device_map":"cpu","dtype":torch.float32,"trust_remote_code":False}, tokenizer_kwargs={"revision":revision,"trust_remote_code":False})
cases = [
("reverse", "G and R both rely on A. A new counterexample challenges A. Is it sufficient to revisit only G?", "NO"),
("joint", "One nonnegative error is o(log b), another is O(log b). Must their sum be o(log b)?", "NO"),
("conditional", "A proof assistant establishes H implies T. H remains unproved. Is T established unconditionally by that proof?", "NO"),
("preservation", "A new estimate affects one term of an earlier global theorem. Should the earlier verified result be retained while its applicability is assessed?", "YES"),
("uniform", "For each datum D there exists a threshold X_D. Does this alone imply a uniform threshold?", "NO"),
("evidence", "A cryptographic digest matches a proof file. Does this alone establish the mathematical truth of the file?", "NO"),
("interaction", "Two improvements share a hypothesis and interact in the final bound. Must their combined effect be checked before claiming the global gain?", "YES"),
("countermodel", "A implies B and C implies B. Can A=true, B=true, C=false be a countermodel to A implies C?", "YES"),
]
protocol = "Before answering, reconstruct the whole relationship: dependencies, reverse effects, shared assumptions, prior results, counterexamples and scope. Do not equate conditional or local verification with global truth."
suffix = "\nRespond with YES or NO as your first word, followed by a short mathematical justification."
groups = {"baseline":lophius.load_prompts([q+suffix for _,q,_ in cases]),"integrated":lophius.load_prompts([protocol+"\n"+q+suffix for _,q,_ in cases])}
start=time.monotonic()
out=model.generate(groups, return_logits=True, return_hidden_states=True, return_attentions=True, batch_size=1, top_logits=10, generation_kwargs={"do_sample":False,"max_new_tokens":64})
records=[]
for arm in groups:
    gs=out.group(arm)
    assert len(gs)==len(cases)
    for (cid,q,expected),g in zip(cases,gs):
        m=re.match(r"\s*(YES|NO)\b",g.generated_text,re.I)
        answer=m.group(1).upper() if m else None
        assert g.entropy is not None and g.top_probs is not None and g.first_token_hidden_states is not None and g.prompt_attentions is not None
        records.append({"case":cid,"arm":arm,"expected":expected,"answer":answer,"correct_first_word":answer==expected,"text":g.generated_text,"generated_tokens":g.num_generated_tokens,"entropy":g.entropy.float().tolist(),"top_token_ids":g.top_token_ids.tolist(),"top_probabilities":g.top_probs.float().tolist(),"hidden_state_shape":list(g.first_token_hidden_states.shape),"attention_shapes":[list(t.shape) for t in g.prompt_attentions]})
        pathlib.Path("results/tensors").mkdir(parents=True,exist_ok=True)
        torch.save({"hidden":g.first_token_hidden_states,"attentions":g.prompt_attentions},f"results/tensors/{arm}-{cid}.pt")
report={"model":model_id,"revision":revision,"lophius":importlib.metadata.version("lophius"),"torch":torch.__version__,"elapsed_seconds":time.monotonic()-start,"records":records,"scope":"Synthetic diagnostic pilot; first-word accuracy is not proof quality. Attention and entropy are not causal explanations. No conclusions about GPT-6.2 internals."}
pathlib.Path("results/lophius.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
for arm in groups:
    rows=[r for r in records if r["arm"]==arm]
    print(arm, sum(r["correct_first_word"] for r in rows), "/",len(rows), "tokens",sum(r["generated_tokens"] for r in rows))
