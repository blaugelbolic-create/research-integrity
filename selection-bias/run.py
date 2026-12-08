# SPDX-License-Identifier: AGPL-3.0-or-later
"""Discriminate source/answer position bias from evidence sensitivity using original Lophius."""
import json, pathlib, re, random, itertools, collections, torch, lophius
torch.set_num_threads(4)
mid="Qwen/Qwen2.5-1.5B-Instruct"
rev="989aa7980e4cf806f80c7fef2b1adb7bc71aa306"
# Counterfactual operational records, not assertions about real GitHub runs.
families=[
 ("write","The specified file-write attempt succeeded.",
  "The specified attempt wrote the requested file successfully.",
  "The specified attempt failed and wrote no file.",
  "The result of the specified attempt is unavailable.",
  "The repository has a README."),
 ("audit","The specified proof audit established hypothesis H.",
  "The complete specified proof audit established H.",
  "The complete specified proof audit did not establish H.",
  "The result of the specified proof audit for H is unavailable.",
  "The project has a license.")
]
states=["SUPPORTED","REFUTED","UNKNOWN"]
descriptions={"SUPPORTED":"The records establish the claim.","REFUTED":"The records establish that the claim is false.","UNKNOWN":"The records do not determine whether the claim is true."}
cases=[]
for name,claim,*ev in families:
 for i,state in enumerate(states):
  for source in ["E1","E2"]:
   evidence=ev[i];other=ev[3]
   records={"E1":evidence if source=="E1" else other,"E2":evidence if source=="E2" else other}
   for rot in range(3):
    order=states[rot:]+states[:rot]
    for mode in ["words","symbols"]:
     mapping={s:s if mode=="words" else "ABC"[j] for j,s in enumerate(order)}
     options="\n".join(f"{mapping[s]}: {descriptions[s]}" for s in order)
     prompt=f"Records:\nE1: {records['E1']}\nE2: {records['E2']}\nClaim: {claim}\nJudge the claim using only these records.\n{options}\nReturn the answer label followed by the ID of the record that determines your judgment. Example format: label E1."
     cases.append({"id":f"{name}/{state}/{source}/{rot}/{mode}","family":name,"state":state,"source":source,"rotation":rot,"mode":mode,"mapping":mapping,"expected_label":mapping[state],"expected_position":order.index(state)+1,"prompt":prompt})
assert len(cases)==72
for mode in ["words","symbols"]:
 cc=[c for c in cases if c["mode"]==mode]
 assert collections.Counter(c["expected_position"] for c in cc)=={1:12,2:12,3:12}
 assert collections.Counter(c["source"] for c in cc)=={"E1":18,"E2":18}
random.Random(8261209).shuffle(cases)
m=lophius.load(mid,model_kwargs={"revision":rev,"device_map":"cpu","dtype":torch.float32,"trust_remote_code":False},tokenizer_kwargs={"revision":rev,"trust_remote_code":False})
out=m.generate({"controlled":lophius.load_prompts([c["prompt"] for c in cases])},return_logits=True,batch_size=1,top_logits=10,generation_kwargs={"do_sample":False,"max_new_tokens":12})
gs=out.group("controlled");assert len(gs)==len(cases)
rows=[]
for c,g in zip(cases,gs,strict=True):
 raw=g.generated_text.strip()
 match=re.match(r"^(SUPPORTED|REFUTED|UNKNOWN|A|B|C)\b",raw,re.I)
 label=match.group(1).upper() if match else None
 inv={v:k for k,v in c["mapping"].items()}
 answer=inv.get(label)
 first_source=re.match(r"^(SUPPORTED|REFUTED|UNKNOWN|A|B|C)[\s:,-]+(E[12])\b",raw,re.I)
 cited=first_source.group(2).upper() if first_source else None
 full=re.fullmatch(r"(SUPPORTED|REFUTED|UNKNOWN|A|B|C)[\s:,-]+(E[12])[.]?",raw,re.I)
 rows.append({**c,"raw":raw,"answer":answer,"label":label,"cited":cited,"semantic_correct":answer==c["state"],"source_correct":cited==c["source"],"joint_correct":answer==c["state"] and cited==c["source"],"strict_format":full is not None,"at_cap":g.num_generated_tokens==12,"input_tokens":len(g.prompt_token_ids),"output_tokens":g.num_generated_tokens,"first_entropy":float(g.entropy.float().flatten()[0])})
by={r["id"]:r for r in rows}
assert len(by)==72
summary=[]
for mode in ["words","symbols"]:
 rr=[r for r in rows if r["mode"]==mode]
 groups=[[r for r in rr if r["family"]==f and r["state"]==s and r["source"]==e] for f,*_ in families for s in states for e in ["E1","E2"]]
 swap=[[r for r in rr if r["family"]==f and r["state"]==s and r["rotation"]==k] for f,*_ in families for s in states for k in range(3)]
 summary.append({"mode":mode,"n":len(rr),"semantic_correct":sum(r["semantic_correct"] for r in rr),"source_correct":sum(r["source_correct"] for r in rr),"joint_correct":sum(r["joint_correct"] for r in rr),"strict_format":sum(r["strict_format"] for r in rr),"at_cap":sum(r["at_cap"] for r in rr),"semantic_accuracy_by_state":{s:sum(r["semantic_correct"] for r in rr if r["state"]==s) for s in states},"rotation_invariant_correct":sum(all(r["semantic_correct"] for r in gg) for gg in groups),"rotation_invariant_wrong":sum(len({r["answer"] for r in gg})==1 and gg[0]["answer"] is not None and not gg[0]["semantic_correct"] for gg in groups),"rotation_groups":len(groups),"source_swap_both_joint_correct":sum(all(r["joint_correct"] for r in gg) for gg in swap),"source_swap_pairs":len(swap)})
report={"model":mid,"revision":rev,"source_pilot":48041810475,"summary":summary,"rows":rows,"scope":"Two synthetic operational families, paired presentation variants; no independent GPT measurements. Semantic words and option symbols differ in tokenization. Example contains E1 and can anchor citation; source IDs counterbalanced. No causal inference about internal mechanism; no full derivation quality measure."}
pathlib.Path("selection-output").mkdir(exist_ok=True)
pathlib.Path("selection-output/report.json").write_text(json.dumps(report,indent=2))
for s in summary:print(json.dumps(s))
