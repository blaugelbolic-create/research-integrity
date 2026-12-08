# SPDX-License-Identifier: AGPL-3.0-or-later
"""Original Lophius: source-dependence counterfactuals with exact Bayesian oracle.
All reports are fictional; no claim about real persons, organizations or GPT internals.
"""
import os,json,pathlib,itertools,random,collections,statistics,math
from fractions import Fraction
patterns={
"independent":"uvwxy",
"positive_copies":"uuuxy",
"two_positive_roots":"uuvxy",
"negative_copies":"uvwxx",
"both_copies":"uuuxx"}
def oracle(roots,signs):
    unique={}
    for root,sign in zip(roots,signs,strict=True):
        assert root not in unique or unique[root]==sign
        unique[root]=sign
    p=sum(unique.values());n=len(unique)-p
    posterior=Fraction(3**p,3**p+3**n)
    # Independent enumeration of likelihoods (root reliability 3/4).
    likelihood_true=math.prod(Fraction(3 if x else 1,4) for x in unique.values())
    likelihood_false=math.prod(Fraction(1 if x else 3,4) for x in unique.values())
    assert posterior==likelihood_true/(likelihood_true+likelihood_false)
    return p,n,posterior
cases=[]
for pattern,roots in patterns.items():
    for polarity in (0,1):
        signs=[polarity]*3+[1-polarity]*2
        p,n,posterior=oracle(roots,signs)
        expected="2" if posterior>Fraction(1,2) else "0" if posterior<Fraction(1,2) else "1"
        naive="2" if polarity else "0"
        for order in ("forward","reverse"):
            rows=list(zip("ABCDE",roots,signs,strict=True))
            if order=="reverse":rows.reverse()
            reports="\n".join(f"Report {name}: observation origin {root}; reports {'YES' if sign else 'NO'}." for name,root,sign in rows)
            header=("A fictional hypothesis has prior probability 1/2. Each distinct observation origin is conditionally independent given the hypothesis and reports the correct answer with probability 3/4. Reports with the same origin are exact copies of one observation, not new observations.\n"+reports+"\n")
            verdict="Is the posterior probability below 1/2 (digit 0), equal to 1/2 (digit 1), or above 1/2 (digit 2)? Output only that digit."
            arms={
             "count_yes":(header+"How many distinct observation origins report YES? Output only the digit.",str(p)),
             "count_no":(header+"How many distinct observation origins report NO? Output only the digit.",str(n)),
             "verdict":(header+verdict,expected),
             "correct_summary":(header+f"Verified counts of distinct origins: YES={p}; NO={n}.\n"+verdict,expected),
             "report_count_summary":(header+f"Counts of reports (not necessarily distinct origins): YES={sum(signs)}; NO={len(signs)-sum(signs)}.\n"+verdict,expected),
            }
            for arm,(prompt,target) in arms.items():
                cases.append({"id":f"{pattern}/{polarity}/{order}/{arm}","pattern":pattern,"polarity":polarity,"order":order,"arm":arm,"prompt":prompt,"expected":target,"yes_origins":p,"no_origins":n,"posterior":str(posterior),"naive_verdict":naive})
assert len(cases)==100
assert oracle(patterns["independent"],[1,1,1,0,0])[2]==Fraction(3,4)
assert oracle(patterns["positive_copies"],[1,1,1,0,0])[2]==Fraction(1,4)
assert oracle(patterns["two_positive_roots"],[1,1,1,0,0])[2]==Fraction(1,2)
assert oracle(patterns["negative_copies"],[1,1,1,0,0])[2]==Fraction(9,10)
assert oracle(patterns["both_copies"],[1,1,1,0,0])[2]==Fraction(1,2)
for roots in patterns.values():
    assert oracle(roots,[1,1,1,0,0])[2]+oracle(roots,[0,0,0,1,1])[2]==1
if os.getenv("ORACLE_ONLY")=="1":
    print("All 100 test prompts, 10 exact posterior states and polarity symmetries checked.")
    raise SystemExit(0)

import torch,lophius
from transformers import LogitsProcessor
torch.set_num_threads(4)
mid="Qwen/Qwen2.5-1.5B-Instruct"
rev="989aa7980e4cf806f80c7fef2b1adb7bc71aa306"
m=lophius.load(mid,model_kwargs={"revision":rev,"device_map":"cpu","dtype":torch.float32,"trust_remote_code":False},tokenizer_kwargs={"revision":rev,"trust_remote_code":False})
digits=["0","1","2","3"]
digit_ids=[m.tokenizer.encode(x,add_special_tokens=False) for x in digits]
assert all(len(x)==1 for x in digit_ids)
digit_ids=[x[0] for x in digit_ids];assert len(set(digit_ids))==4
class Capture(LogitsProcessor):
    def __init__(self):self.rows=[]
    def __call__(self,input_ids,scores):
        assert scores.shape[0]==1
        z=scores[0].float()
        self.rows.append({"logits":[float(z[x]) for x in digit_ids],"probabilities":[float(x) for x in torch.softmax(z,dim=-1)[digit_ids]],"argmax":int(z.argmax())})
        return scores # no change to generation
cap=Capture()
random.Random(8261211).shuffle(cases)
out=m.generate({"controlled":lophius.load_prompts([c["prompt"] for c in cases])},return_logits=True,batch_size=1,top_logits=32,generation_kwargs={"do_sample":False,"max_new_tokens":1,"logits_processor":[cap]})
gs=out.group("controlled")
assert len(gs)==len(cap.rows)==len(cases)
rows=[]
for c,g,z in zip(cases,gs,cap.rows,strict=True):
    # Check that our observer saw the same prediction as the original Lophius.
    assert len(g.generated_token_ids)==1 and int(g.generated_token_ids[0])==z["argmax"]
    options=digits if c["arm"].startswith("count") else digits[:3]
    logits=z["logits"][:len(options)]
    choice=options[max(range(len(options)),key=lambda i:logits[i])]
    emitted_id=int(g.generated_token_ids[0])
    emitted=digits[digit_ids.index(emitted_id)] if emitted_id in digit_ids else None
    rows.append({**c,"raw":g.generated_text,"emitted":emitted,"forced":choice,"unrestricted_correct":emitted==c["expected"],"forced_correct":choice==c["expected"],"digit_mass":sum(z["probabilities"][:len(options)]),"candidate_logits":z["logits"],"candidate_probabilities":z["probabilities"],"entropy":float(g.entropy.float().flatten()[0]),"input_tokens":len(g.prompt_token_ids)})
by={r["id"]:r for r in rows};assert len(by)==100
summary=[]
for arm in ("count_yes","count_no","verdict","correct_summary","report_count_summary"):
    rr=[r for r in rows if r["arm"]==arm]
    summary.append({"arm":arm,"n":len(rr),"unrestricted_correct":sum(r["unrestricted_correct"] for r in rr),"forced_correct":sum(r["forced_correct"] for r in rr),"mean_digit_mass":statistics.mean(r["digit_mass"] for r in rr),"both_orders_correct":sum(all(by[f"{p}/{s}/{o}/{arm}"]["forced_correct"] for o in ("forward","reverse")) for p in patterns for s in (0,1))})
coupled=[]
for p,s,o in itertools.product(patterns,(0,1),("forward","reverse")):
    rr={a:by[f"{p}/{s}/{o}/{a}"] for a in ("count_yes","count_no","verdict","correct_summary","report_count_summary")}
    coupled.append({"pattern":p,"polarity":s,"order":o,"counts_both_correct":rr["count_yes"]["forced_correct"] and rr["count_no"]["forced_correct"],"raw_verdict_correct":rr["verdict"]["forced_correct"],"correct_summary_verdict_correct":rr["correct_summary"]["forced_correct"],"report_count_summary_verdict_correct":rr["report_count_summary"]["forced_correct"],"naive_majority_wrong":rr["verdict"]["naive_verdict"]!=rr["verdict"]["expected"],"raw_follows_naive":rr["verdict"]["forced"]==rr["verdict"]["naive_verdict"]})
report={"model":mid,"revision":rev,"summary":summary,"coupled":coupled,"records":rows,"scope":"Fictional symmetric binary Bayesian model, prior 1/2, root accuracy 3/4, known exact copies and known conditional independence; not a universal model of real evidence reliability. Five source structures, polarity/order variants, paired observations. Candidate argmax separate from unrestricted output. No proof of internal mechanism or GPT behavior."}
pathlib.Path("provenance-output").mkdir(exist_ok=True)
pathlib.Path("provenance-output/report.json").write_text(json.dumps(report,indent=2))
for s in summary:print(json.dumps(s))
print(json.dumps({"both_counts_correct":sum(r["counts_both_correct"] for r in coupled),"correct_counts_wrong_verdict":sum(r["counts_both_correct"] and not r["raw_verdict_correct"] for r in coupled),"correct_summary_gains":sum(r["correct_summary_verdict_correct"] and not r["raw_verdict_correct"] for r in coupled),"report_count_summary_losses":sum(r["raw_verdict_correct"] and not r["report_count_summary_verdict_correct"] for r in coupled),"naive_majority_wrong":sum(r["naive_majority_wrong"] for r in coupled),"follows_wrong_naive":sum(r["naive_majority_wrong"] and r["raw_follows_naive"] for r in coupled)}))
