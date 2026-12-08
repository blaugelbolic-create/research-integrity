# SPDX-License-Identifier: AGPL-3.0-or-later
"""Synthetic graph reconstruction with known answers; original Lophius inference."""
import os, json, random, re, time, pathlib, statistics, importlib.metadata
import torch, lophius
torch.set_num_threads(min(4,os.cpu_count() or 1))
mid=os.environ["RESEARCH_MODEL"]; rev=os.environ["RESEARCH_REVISION"]
model=lophius.load(mid,model_kwargs={"revision":rev,"device_map":"cpu","dtype":torch.float32,"trust_remote_code":False},tokenizer_kwargs={"revision":rev,"trust_remote_code":False})
rng=random.Random(82612)
cases=[]
# A proof graph: an edge (p,q) means the recorded proof of q uses p.
# Descendants need review when the premise fails, not necessarily refutation.
templates=[
 ([(0,1),(0,2),(1,3),(2,3),(4,5)],0),
 ([(0,2),(1,2),(2,3),(2,4),(4,5)],1),
 ([(0,1),(1,2),(1,3),(4,3),(4,5)],1),
 ([(0,1),(2,1),(2,3),(3,4),(0,5)],2),
 ([(0,1),(1,2),(2,3),(3,4),(4,5)],3),
 ([(0,1),(0,2),(0,3),(1,4),(2,5)],0),
 ([(0,2),(0,3),(1,3),(2,4),(3,4),(4,5)],1),
 ([(0,3),(1,3),(2,4),(3,5),(4,5)],2),
]
for k,(edges,root) in enumerate(templates*2):
    names=list("ABCDEF");rng.shuffle(names)
    ee=[(names[a],names[b]) for a,b in edges];rng.shuffle(ee)
    target=names[root]
    affected={target}
    while True:
        new=affected|{b for a,b in ee if a in affected}
        if new==affected:break
        affected=new
    natural=" ".join(f"The recorded proof of {b} uses {a}." for a,b in ee)
    structural="\n".join(f"{a} -> {b}" for a,b in ee)
    question=f"Premise {target} is now challenged. Which recorded proofs must be reexamined, including {target} itself, by following all direct and indirect dependencies? Do not infer that a theorem is false just because its proof needs review."
    suffix="\nReturn only the affected node letters, comma separated, in alphabetical order."
    arms={
      "plain":natural+"\n"+question+suffix,
      "instruction": "Consider the full relationship network, reverse consequences, shared premises and all indirect dependencies. "+natural+"\n"+question+suffix,
      "structured":"An arrow X -> Y means the recorded proof of Y uses X.\n"+structural+"\n"+question+suffix,
      "structured_instruction":"Consider all direct and indirect consequences. An arrow X -> Y means the recorded proof of Y uses X.\n"+structural+"\n"+question+suffix,
    }
    cases.append({"id":f"graph-{k:02d}","edges":ee,"target":target,"expected":sorted(affected),"prompts":arms})
groups={arm:lophius.load_prompts([c["prompts"][arm] for c in cases]) for arm in cases[0]["prompts"]}
start=time.monotonic()
out=model.generate(groups,return_logits=True,return_hidden_states=True,batch_size=1,top_logits=10,generation_kwargs={"do_sample":False,"max_new_tokens":32})
rows=[]
for arm in groups:
    gs=out.group(arm);assert len(gs)==len(cases)
    for c,g in zip(cases,gs,strict=True):
        raw=g.generated_text.strip()
        # strict parse: don't count letters in explanations as recovered nodes.
        ok_format=bool(re.fullmatch(r"[A-F](?:\s*[,]\s*[A-F])*[.]?",raw))
        pred=set(re.findall(r"[A-F]",raw)) if ok_format else set()
        expected=set(c["expected"]);tp=len(pred&expected)
        rows.append({"case":c["id"],"arm":arm,"expected":sorted(expected),"predicted":sorted(pred),"raw":raw,"format_ok":ok_format,"exact":ok_format and pred==expected,"recall":tp/len(expected),"precision":tp/len(pred) if pred else 0,"missed":sorted(expected-pred),"extra":sorted(pred-expected),"input_tokens":len(g.prompt_token_ids),"output_tokens":g.num_generated_tokens,"mean_entropy":float(g.entropy.float().mean()),"first_entropy":float(g.entropy.float().flatten()[0]),"hidden_norm":float(g.first_token_hidden_states.float().norm())})
summary=[]
for arm in groups:
    rr=[r for r in rows if r["arm"]==arm]
    s={"arm":arm,"exact":sum(r["exact"] for r in rr),"format_ok":sum(r["format_ok"] for r in rr),"n":len(rr),"mean_recall":statistics.mean(r["recall"] for r in rr),"mean_precision":statistics.mean(r["precision"] for r in rr),"input_tokens":sum(r["input_tokens"] for r in rr),"output_tokens":sum(r["output_tokens"] for r in rr),"mean_entropy":statistics.mean(r["mean_entropy"] for r in rr)}
    print(json.dumps(s));summary.append(s)
pathlib.Path("context-results").mkdir(exist_ok=True)
pathlib.Path("context-results/report.json").write_text(json.dumps({"model":mid,"revision":rev,"lophius":importlib.metadata.version("lophius"),"elapsed":time.monotonic()-start,"cases":cases,"rows":rows,"summary":summary,"limitations":"Synthetic proof dependency graph, not real mathematical proof search. Same facts across arms; formatting and length may differ. Strict output errors are tracked separately. No generalization to ChatGPT."},indent=2))
