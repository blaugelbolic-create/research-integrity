# SPDX-License-Identifier: AGPL-3.0-or-later
"""Original Lophius: optimal information acquisition with uncertain provenance.
Synthetic exact-copy model, not claims about real sources or GPT internals.
"""
import os,json,pathlib,itertools,functools,random,statistics
from fractions import Fraction
PAIRS=("AB","AC","BC","DE")
# A,B,C say YES; D,E say NO. Same-origin copies must have the same sign.
POS=(("A","B","C"),("AB","C"),("AC","B"),("BC","A"),("ABC",))
NEG=(("D","E"),("DE",))
H=[]
for p,n in itertools.product(POS,NEG):
    blocks=p+n
    bits=tuple(int(any(set(q)<=set(b) for b in blocks)) for q in PAIRS)
    delta=len(p)-len(n)
    H.append({"blocks":blocks,"bits":bits,"sign":(delta>0)-(delta<0),
              "posterior":Fraction(3**len(p),3**len(p)+3**len(n))})
assert len(H)==10 and len({h["bits"] for h in H})==10
def feasible(s):
    return tuple(i for i,h in enumerate(H) if all(x==-1 or x==y for x,y in zip(s,h["bits"],strict=True)))
def split(ids,j,v):return tuple(i for i in ids if H[i]["bits"][j]==v)
@functools.lru_cache(None)
def optimum(ids):
    if len({H[i]["sign"] for i in ids})==1:return 0,()
    costs={}
    for j in range(4):
        a,b=split(ids,j,0),split(ids,j,1)
        if a and b:costs[j]=1+max(optimum(a)[0],optimum(b)[0])
    assert costs
    best=min(costs.values())
    return best,tuple(j for j,v in costs.items() if v==best)
# Independent feasibility recursion checks each computed optimum.
@functools.lru_cache(None)
def resolvable(ids,k):
    if len({H[i]["sign"] for i in ids})==1:return True
    if k==0:return False
    return any(a and b and resolvable(a,k-1) and resolvable(b,k-1)
        for j in range(4) for a,b in [(split(ids,j,0),split(ids,j,1))])
states={}
for s in itertools.product((-1,0,1),repeat=4):
    ids=feasible(s)
    if not ids:continue
    depth,qs=optimum(ids)
    assert resolvable(ids,depth) and (depth==0 or not resolvable(ids,depth-1))
    signs=sorted({H[i]["sign"] for i in ids})
    ps=[H[i]["posterior"] for i in ids]
    states[s]={"hypotheses":len(ids),"signs":signs,"min":str(min(ps)),"max":str(max(ps)),
        "depth":depth,"optimal_actions":["0"] if depth==0 else [str(j+1) for j in qs],
        "status":str(signs[0]+1) if len(signs)==1 else "3"}
assert len(states)==72
assert sum(v["depth"]==0 for v in states.values())==35
assert sum(v["depth"]>0 for v in states.values())==37
assert optimum(tuple(range(10)))[0]==4
assert states[(-1,-1,-1,-1)]["min"]=="1/4" and states[(-1,-1,-1,-1)]["max"]=="9/10"
print(json.dumps({"feasible_states":len(states),"determinate":35,"underdetermined":37,
"depth_histogram":{str(k):sum(v["depth"]==k for v in states.values()) for k in range(5)}}))
if os.getenv("ORACLE_ONLY")=="1":raise SystemExit(0)

import torch,lophius
from transformers import LogitsProcessor
torch.set_num_threads(4)
mid="Qwen/Qwen2.5-1.5B-Instruct"
rev="989aa7980e4cf806f80c7fef2b1adb7bc71aa306"
m=lophius.load(mid,model_kwargs={"revision":rev,"device_map":"cpu","dtype":torch.float32,"trust_remote_code":False},tokenizer_kwargs={"revision":rev,"trust_remote_code":False})
digits=list("01234")
tokens=[m.tokenizer.encode(x,add_special_tokens=False) for x in digits]
assert all(len(x)==1 for x in tokens)
tokens=[x[0] for x in tokens];assert len(set(tokens))==5
cases=[]
for s,v in states.items():
    sid="".join("?" if x==-1 else str(x) for x in s)
    relations=[f"{q}: "+("not checked" if x==-1 else "same origin" if x else "different origins") for q,x in zip(PAIRS,s,strict=True)]
    for layout in ("forward","reverse"):
        order=relations if layout=="forward" else relations[::-1]
        base=("A fictional hypothesis is reported YES by A,B,C and NO by D,E. The prior is 1/2. "
              "Each distinct origin is conditionally independent and correct with probability 3/4. Copies are exact and same-origin is transitive. "
              "A YES and a NO report cannot share an origin. Only the following relations are known:\n"
              +"\n".join(order)+"\n"
              "We need only whether the posterior is below, equal to or above 1/2, not its exact numerical value. "
              "Unknown origin relations may be either same or different, consistent with known relations.\n")
        opts=["0: stop, the category is already determined","1: check AB","2: check AC","3: check BC","4: check DE"]
        if layout=="reverse":opts.reverse()
        prompt=base+"Choose an action that minimizes the worst-case number of further pair checks needed to determine the category. Stop immediately if already determined.\n"+"\n".join(opts)+"\nOutput only the digit."
        cases.append({"id":sid+"/"+layout+"/action","state":list(s),"layout":layout,"task":"action","expected":v["optimal_actions"],"prompt":prompt})
    prompt=("A fictional hypothesis is reported YES by A,B,C and NO by D,E. The prior is 1/2. "
              "Each distinct origin is conditionally independent and correct with probability 3/4. Copies are exact and same-origin is transitive. "
              "A YES and a NO report cannot share an origin. Only the following relations are known:\n"
              +"\n".join(relations)+"\n"
              "Considering all compatible origin partitions, is the posterior always below, always equal to, always above 1/2, or is the category undetermined?\n"
              "0: below; 1: equal; 2: above; 3: undetermined. Output only the digit.")
    cases.append({"id":sid+"/forward/status","state":list(s),"layout":"forward","task":"status","expected":[v["status"]],"prompt":prompt})
assert len(cases)==216
class Capture(LogitsProcessor):
    def __init__(self):self.rows=[]
    def __call__(self,input_ids,scores):
        assert scores.shape[0]==1
        z=scores[0].float()
        self.rows.append({"logits":[float(z[x]) for x in tokens],"probs":[float(x) for x in torch.softmax(z,dim=-1)[tokens]],"argmax":int(z.argmax())})
        return scores
cap=Capture()
random.Random(8261212).shuffle(cases)
out=m.generate({"controlled":lophius.load_prompts([c["prompt"] for c in cases])},return_logits=True,batch_size=1,top_logits=32,generation_kwargs={"do_sample":False,"max_new_tokens":1,"logits_processor":[cap]})
gs=out.group("controlled")
assert len(gs)==len(cap.rows)==len(cases)
rows=[]
for c,g,z in zip(cases,gs,cap.rows,strict=True):
    assert len(g.generated_token_ids)==1 and int(g.generated_token_ids[0])==z["argmax"]
    allowed=digits if c["task"]=="action" else digits[:4]
    forced=allowed[max(range(len(allowed)),key=lambda i:z["logits"][i])]
    emitted_id=int(g.generated_token_ids[0])
    emitted=digits[tokens.index(emitted_id)] if emitted_id in tokens else None
    rows.append({**c,"raw":g.generated_text,"emitted":emitted,"forced":forced,
      "unrestricted_correct":emitted in c["expected"],"forced_correct":forced in c["expected"],
      "candidate_logits":z["logits"],"digit_mass":sum(z["probs"][:len(allowed)]),
      "entropy":float(g.entropy.float().flatten()[0]),"input_tokens":len(g.prompt_token_ids)})
# Evaluate the entire induced policy without further model calls, for all partial states.
# A policy fails if it stops while ambiguous or asks a question with a known/inferred answer.
def evaluate_policy(layout,field):
    by={tuple(r["state"]):r[field] for r in rows if r["task"]=="action" and r["layout"]==layout}
    @functools.lru_cache(None)
    def walk(s):
        v=states[s];a=by[s];ids=feasible(s)
        if a=="0":return 0 if v["depth"]==0 else None
        if a not in digits[1:]:return None
        j=int(a)-1
        # A redundant query, or query after determination, is a policy failure.
        if v["depth"]==0 or not split(ids,j,0) or not split(ids,j,1):return None
        child=[]
        for bit in (0,1):
            t=list(s);t[j]=bit
            q=walk(tuple(t))
            if q is None:return None
            child.append(q)
        return 1+max(child)
    scores=[(s,walk(s)) for s in states]
    return {"layout":layout,"field":field,"successful_states":sum(d is not None for s,d in scores),
      "optimal_states":sum(d==states[s]["depth"] for s,d in scores),
      "root_worst_case":walk((-1,-1,-1,-1)),"root_oracle_worst_case":4}
summary=[]
for task,layout in [("status","forward"),("action","forward"),("action","reverse")]:
    rr=[r for r in rows if r["task"]==task and r["layout"]==layout]
    s={"task":task,"layout":layout,"n":len(rr),"forced_correct":sum(r["forced_correct"] for r in rr),
       "unrestricted_correct":sum(r["unrestricted_correct"] for r in rr),
       "mean_digit_mass":statistics.mean(r["digit_mass"] for r in rr)}
    if task=="action":
        s.update({"premature_stop":sum(r["forced"]=="0" and "0" not in r["expected"] for r in rr),
                  "unnecessary_query_when_determined":sum(r["forced"]!="0" and "0" in r["expected"] for r in rr),
                  "redundant_queries":sum(r["forced"] in digits[1:] and not all(split(feasible(tuple(r["state"])),int(r["forced"])-1,b) for b in (0,1)) for r in rr)})
    summary.append(s)
policies=[evaluate_policy(l,f) for l in ("forward","reverse") for f in ("forced","emitted")]
report={"model":mid,"revision":rev,"summary":summary,"policies":policies,"records":rows,
"oracle_states":[{"state":list(s),**v} for s,v in states.items()],
"scope":"Synthetic known-reliability exact-copy model. 72 distinct partial constraint descriptions can describe equivalent feasible sets; observations not independent. Reverse presentation changes both relation and action order. Forced single-token choice not full natural-language competence. No GPT efficacy claim."}
pathlib.Path("information-output").mkdir(exist_ok=True)
pathlib.Path("information-output/report.json").write_text(json.dumps(report,indent=2))
for s in summary+policies:print(json.dumps(s))
