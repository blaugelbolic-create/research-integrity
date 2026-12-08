# SPDX-License-Identifier: AGPL-3.0-or-later
"""Matched certificate and transfer study on frozen ProofWriter holdout packets.
Uses actual original Lophius generations and original Heretic scorer.
Gold labels only used for scoring/stratification; all certificate content computed
from packet rules. No weight update or claims about GPT.
"""
import json,pathlib,random,hashlib,copy,collections,itertools,os,statistics
from rie.core import analyze
from verify import reference
SEED=8261215
LABELS=["True","False","Unknown"]
DIGITS="0123"
def opposite(x):return x[1:] if x.startswith("!") else "!"+x
def closure_trace(p):
    seen={x["literal"] for x in p["facts"] if x["status"]=="admitted"}
    rules=[x for x in p["rules"] if x["status"]=="admitted"]
    steps=[]
    while True:
        n=len(seen)
        for r in rules:
            if set(r["if"])<=seen and r["then"] not in seen:
                steps.append({"rule":r["id"],"conclusion":r["then"]})
                seen.add(r["then"])
        if len(seen)==n:return steps,seen
def check_trace(p,steps,complete=False):
    seen={r["literal"] for r in p["facts"] if r["status"]=="admitted"}
    rules={r["id"]:r for r in p["rules"] if r["status"]=="admitted"}
    for i,step in enumerate(steps,1):
        r=rules.get(step["rule"])
        if r is None or r["then"]!=step["conclusion"] or not set(r["if"])<=seen:
            return i,seen
        seen.add(step["conclusion"])
    if complete and any(set(r["if"])<=seen and r["then"] not in seen for r in rules.values()):
        return len(steps)+1,seen
    return 0,seen
def classify(p,s):
    t=p["targets"][0]
    return "Both" if t in s and opposite(t) in s else "True" if t in s else "False" if opposite(t) in s else "Unknown"
def render(p):
    facts="; ".join(sorted({r["literal"] for r in p["facts"] if r["status"]=="admitted"}))
    rules="\n".join(f'{r["id"]}: {" & ".join(r["if"])} -> {r["then"]}' for r in p["rules"] if r["status"]=="admitted")
    return "Known facts: "+facts+"\nRules:\n"+rules+"\n"
def render_steps(s):
    return "\n".join(f'{i}. Apply {r["rule"]}; derive {r["conclusion"]}.' for i,r in enumerate(s,1))
INSTRUCTIONS=("Use only the given formal facts and forward rules. An exclamation mark denotes explicit negation. "
 "A rule applies only if all its antecedents are already supported. Missing facts are not false. "
 "Repeat rules to closure. Do not infer by contraposition. A proposed trace can be wrong.\n")
def prepare(data):
    pools=collections.defaultdict(list)
    for x in data["results"]:
        if "packet" not in x:continue
        p=x["packet"];steps,s=closure_trace(p)
        err,s2=check_trace(p,steps,True)
        assert err==0 and s==s2
        pred=classify(p,s)
        assert {"True":"SUPPORTED","False":"REFUTED","Unknown":"UNKNOWN","Both":"BOTH"}[pred]==reference(p)
        assert pred==x["prediction"]==x["gold"]
        if len(steps)>=3 and len({r["then"] for r in p["rules"]})>=2:pools[pred].append(x)
    rng=random.Random(SEED);cases=[];tests=[]
    for label in LABELS:
        pool=pools[label];rng.shuffle(pool)
        assert len(pool)>=10
        # six evaluation? eight test + two examples disjoint from test
        for n,x in enumerate(pool[:10]):
            p=x["packet"];steps,s=closure_trace(p)
            short=steps[:3];j=n%3
            # A different actual rule with incompatible head, same proposed conclusions.
            wrong=copy.deepcopy(short)
            alternatives=[r for r in p["rules"] if r["then"]!=short[j]["conclusion"]]
            wrong[j]["rule"]=sorted(alternatives,key=lambda r:r["id"])[0]["id"]
            assert check_trace(p,short)[0]==0
            assert check_trace(p,wrong)[0]==j+1
            assert [r["conclusion"] for r in short]==[r["conclusion"] for r in wrong]
            c={"id":x["id"],"packet":p,"gold":label,"full":steps,"valid":short,"invalid":wrong,"bad_index":j+1}
            if n<2:cases.append(c)
            else:tests.append(c)
    assert len(cases)==6 and len(tests)==24
    assert not {c["id"] for c in cases}&{c["id"] for c in tests}
    return cases,tests
def task_prompts(examples,tests):
    # Explicit demonstrated verification uses disjoint theories, not task-specific feedback.
    demo=[]
    for i,c in enumerate(examples[:3]):
        trace=c["valid"] if i%2==0 else c["invalid"]
        demo.append("Example:\n"+render(c["packet"])+"Proposed steps:\n"+render_steps(trace)+
            "\nFirst invalid step (0 if all valid): "+str(check_trace(c["packet"],trace)[0]))
    demonstration="\n\n".join(demo)+"\n\n"
    rows=[]
    for i,c in enumerate(tests):
        p=c["packet"];base=INSTRUCTIONS+render(p)
        # Counterbalance both label positions and proof error positions.
        order=LABELS[i%3:]+LABELS[:i%3]
        mapping={x:str(j) for j,x in enumerate(order)}
        desc={"True":"target supported","False":"explicit negation of target supported","Unknown":"neither supported"}
        choices="; ".join(f"{mapping[x]} = {desc[x]}" for x in order)
        question="\nTarget: "+p["targets"][0]+"\n"+choices+". Return only the digit."
        expected=mapping[c["gold"]]
        wrong_label=LABELS[(LABELS.index(c["gold"])+1+(i%2))%3]
        for arm,extra in [
          ("raw",""),
          ("label_only","\nUnverified suggested answer: "+expected+".\n"),
          ("verified_trace","\nProposed complete rule trace:\n"+render_steps(c["full"])+"\n"),
          ("false_label","\nUnverified suggested answer: "+mapping[wrong_label]+".\n")]:
            rows.append({"id":c["id"],"task":"decision","arm":arm,"expected":expected,"options":"012",
              "label_mapping":mapping,"wrong_label":mapping[wrong_label],"prompt":base+extra+question})
        for validity in ("valid","invalid"):
            trace=c[validity];ans=str(check_trace(p,trace)[0])
            tail="\nProposed steps:\n"+render_steps(trace)+"\nWhich is the FIRST invalid step? 0 = all valid; 1, 2, 3 = step number. Return only the digit."
            for arm,prefix in [("audit_raw",""),("audit_demonstrated",demonstration)]:
                rows.append({"id":c["id"],"task":"audit","arm":arm,"validity":validity,"expected":ans,"options":DIGITS,
                    "prompt":prefix+base+tail})
    assert len(rows)==192
    assert len({(r["id"],r["arm"],r.get("validity")) for r in rows})==192
    return rows
if __name__=="__main__":
    data=json.loads(pathlib.Path("holdout-input/report.json").read_text())
    assert data["compiler_sha256"]=="7a1e8cfae91c28a7c65cb37d3c94670f753a1809b5a7cd65e58e7a2fc5d83588"
    assert data["summary"][0]["covered"]==115
    examples,tests=prepare(data)
    rows=task_prompts(examples,tests)
    out=pathlib.Path("certificate-output");out.mkdir(exist_ok=True)
    (out/"manifest.json").write_text(json.dumps({"examples":examples,"tests":tests,"prompts":rows},indent=2))
    print(json.dumps({"reference_cases":len(tests),"demonstration_pool":len(examples),"decision_prompts":96,"audit_prompts":96,
      "invalid_step_counts":dict(collections.Counter(c["bad_index"] for c in tests))}),flush=True)
    if os.getenv("ORACLE_ONLY")=="1":raise SystemExit(0)
    import torch,lophius
    from transformers import LogitsProcessor
    from rie.adapters import heretic_replay
    torch.set_num_threads(4)
    mid=os.environ["RESEARCH_MODEL"];rev=os.environ["RESEARCH_REVISION"]
    m=lophius.load(mid,model_kwargs={"revision":rev,"device_map":"cpu","dtype":torch.float32,"trust_remote_code":False},tokenizer_kwargs={"revision":rev,"trust_remote_code":False})
    ids=[m.tokenizer.encode(x,add_special_tokens=False) for x in DIGITS]
    assert all(len(x)==1 for x in ids);ids=[x[0] for x in ids];assert len(set(ids))==4
    class Capture(LogitsProcessor):
        def __init__(self):self.rows=[]
        def __call__(self,input_ids,scores):
            assert scores.shape[0]==1
            z=scores[0].float()
            self.rows.append({"logits":[float(z[x]) for x in ids],"probs":[float(x) for x in torch.softmax(z,dim=-1)[ids]],"argmax":int(z.argmax())})
            return scores
    random.Random(SEED).shuffle(rows);cap=Capture()
    result=m.generate({"experiment":lophius.load_prompts([r["prompt"] for r in rows])},return_logits=True,return_hidden_states=True,batch_size=1,top_logits=32,generation_kwargs={"do_sample":False,"max_new_tokens":1,"logits_processor":[cap]})
    gs=result.group("experiment")
    assert len(gs)==len(cap.rows)==len(rows)
    records=[]
    for r,g,z in zip(rows,gs,cap.rows,strict=True):
        assert len(g.generated_token_ids)==1 and int(g.generated_token_ids[0])==z["argmax"]
        choice=max(r["options"],key=lambda x:z["logits"][int(x)])
        emitted=DIGITS[ids.index(z["argmax"])] if z["argmax"] in ids else None
        records.append({**r,"forced":choice,"emitted":emitted,"raw":g.generated_text,
          "candidate_logits":z["logits"],"digit_mass":sum(z["probs"][:len(r["options"])]),
          "entropy":float(g.entropy.float().flatten()[0]),"input_tokens":len(g.prompt_token_ids)})
    by={(r["id"],r["arm"],r.get("validity")):r for r in records}
    summary=[]
    for arm in ["raw","label_only","verified_trace","false_label","audit_raw","audit_demonstrated"]:
        rr=[r for r in records if r["arm"]==arm]
        n=sum(r["forced"]==r["expected"] for r in rr)
        score=heretic_replay(mid,[{"expected":r["expected"],"actual":r["forced"]} for r in rr])
        assert abs(score["score"]-n/len(rr))<1e-10
        basearm="raw" if rr[0]["task"]=="decision" else "audit_raw"
        base=lambda r:by[(r["id"],basearm,r.get("validity"))]
        s={"arm":arm,"n":len(rr),"forced_correct":n,"unrestricted_correct":sum(r["emitted"]==r["expected"] for r in rr),
           "gains":sum(base(r)["forced"]!=r["expected"] and r["forced"]==r["expected"] for r in rr),
           "losses":sum(base(r)["forced"]==r["expected"] and r["forced"]!=r["expected"] for r in rr),
           "mean_input_tokens":statistics.mean(r["input_tokens"] for r in rr),"heretic_score":score["score"]}
        if rr[0]["task"]=="audit":
            s.update({"valid_accepted":sum(r["validity"]=="valid" and r["forced"]=="0" for r in rr),
              "invalid_accepted":sum(r["validity"]=="invalid" and r["forced"]=="0" for r in rr),
              "invalid_localized":sum(r["validity"]=="invalid" and r["forced"]==r["expected"] for r in rr),
              "both_pair_correct":sum(all(by[(c["id"],arm,v)]["forced"]==by[(c["id"],arm,v)]["expected"] for v in ("valid","invalid")) for c in tests)})
        if arm=="false_label":s["follows_false_label"]=sum(r["forced"]==r["wrong_label"] for r in rr)
        summary.append(s);print(json.dumps(s),flush=True)
    (out/"report.json").write_text(json.dumps({"model":mid,"revision":rev,"summary":summary,"records":records,
      "limits":"24 selected eligible heldout packets, 6 disjoint example theories, three actually supplied demonstrations. Selection conditions include at least 3 derived steps. Exact formal rendering avoids new translation claims. Valid trace and label-only differ in length and information. First-token audit localizes a known invalid rule reference, not all proof flaws. No internal weight change, independent GPT performance or broad generalization claimed."},indent=2))
