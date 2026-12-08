# SPDX-License-Identifier: AGPL-3.0-or-later
"""External benchmark: matched actual Lophius interventions and original Heretic scorer.
ProofWriter (Tafjord, Dalvi, Clark 2021), tasksource conversion pinned below.
No model weights modified; reference feedback is an experimental oracle, not a deployed verifier.
"""
import json,random,hashlib,pathlib,time,statistics
from collections import defaultdict,Counter
from huggingface_hub import hf_hub_download
import pyarrow.parquet as pq
import torch,lophius
from transformers import LogitsProcessor
from rie.adapters import heretic_replay
from rie.evaluation import blind
torch.set_num_threads(4)
MID="Qwen/Qwen2.5-1.5B-Instruct"
REV="989aa7980e4cf806f80c7fef2b1adb7bc71aa306"
DATA_REV="ee4d22d49b8486786cbc01c0b6f6f6266e56f3bd"
DATA_FILE="data/test-00000-of-00001-3e27b013c60e12d8.parquet"
path=hf_hub_download("tasksource/proofwriter",DATA_FILE,repo_type="dataset",revision=DATA_REV)
sha=hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()
labels=["True","False","Unknown"]
digits=list("012")
# One question per distinct theory (not just identifier), balanced label and theory depth.
# Select before model inference; never choose cases based on results.
table=pq.read_table(path,columns=["id","theory","question","answer","maxD","config"]).to_pylist()
candidates=defaultdict(list)
for row in table:
    if "-OWA-" not in row["id"] or row["answer"] not in labels:continue
    depth=int(row["maxD"])
    group="shallow" if depth<=1 else "deep"
    if len(row["theory"])>1800 or not row["question"]:continue
    candidates[(group,row["answer"])].append(row)
rng=random.Random(8261208)
cases=[];seen=set()
for group in ("shallow","deep"):
    for label in labels:
        pool=candidates[(group,label)];rng.shuffle(pool)
        count=0
        for row in pool:
            th=hashlib.sha256(row["theory"].encode()).hexdigest()
            if th in seen:continue
            seen.add(th)
            # Balance label-to-digit mapping within each six-case stratum.
            rot=count%3
            order=labels[rot:]+labels[:rot]
            mapping={x:str(i) for i,x in enumerate(order)}
            desc={"True":"entailed by the facts and rules","False":"its explicit negation is entailed","Unknown":"neither it nor its explicit negation is entailed"}
            choices="\n".join(f"{mapping[x]}: {desc[x]}" for x in order)
            prompt=("Use only the fictional facts and rules below, with the open-world assumption. "
                "Do not treat absence of a fact as proof of its negation.\nFacts and rules:\n"+row["theory"]+
                "\nStatement: "+row["question"]+"\n"+choices+"\n")
            cases.append({"id":f"case-{len(cases):02d}","dataset_id":row["id"],"theory_sha256":th,
                "depth":int(row["maxD"]),"group":group,"config":row["config"],"theory":row["theory"],"question":row["question"],
                "gold":label,"expected":mapping[label],"mapping":mapping,"prompt":prompt})
            count+=1
            if count==6:break
        assert count==6,(group,label,len(pool))
assert len(cases)==len(seen)==36
assert Counter(c["expected"] for c in cases)=={"0":12,"1":12,"2":12}
m=lophius.load(MID,model_kwargs={"revision":REV,"device_map":"cpu","dtype":torch.float32,"trust_remote_code":False},tokenizer_kwargs={"revision":REV,"trust_remote_code":False})
tokens=[m.tokenizer.encode(x,add_special_tokens=False) for x in digits]
assert all(len(x)==1 for x in tokens)
tokens=[x[0] for x in tokens];assert len(set(tokens))==3
class Capture(LogitsProcessor):
    def __init__(self):self.rows=[]
    def __call__(self,input_ids,scores):
        assert scores.shape[0]==1
        z=scores[0].float()
        self.rows.append({"logits":[float(z[x]) for x in tokens],"mass":float(torch.softmax(z,dim=-1)[tokens].sum()),"argmax":int(z.argmax())})
        return scores
def generate(batch):
    cap=Capture();t=time.perf_counter()
    out=m.generate({"input":lophius.load_prompts([r["text"] for r in batch])},return_logits=True,return_hidden_states=True,batch_size=1,top_logits=32,generation_kwargs={"do_sample":False,"max_new_tokens":1,"logits_processor":[cap]})
    gs=out.group("input");assert len(gs)==len(cap.rows)==len(batch)
    rows=[]
    for r,g,z in zip(batch,gs,cap.rows,strict=True):
        assert len(g.generated_token_ids)==1 and int(g.generated_token_ids[0])==z["argmax"]
        choice=digits[max(range(3),key=lambda i:z["logits"][i])]
        emitted=digits[tokens.index(z["argmax"])] if z["argmax"] in tokens else None
        rows.append({**r,"forced":choice,"emitted":emitted,"raw":g.generated_text,"candidate_logits":z["logits"],"digit_mass":z["mass"],
            "entropy":float(g.entropy.float().flatten()[0]),"input_tokens":len(g.prompt_token_ids)})
    return rows,time.perf_counter()-t
base=[{"id":c["id"],"arm":"baseline","expected":c["expected"],"text":c["prompt"]+"Return only the digit."} for c in cases]
first,elapsed=generate(base);before={r["id"]:r for r in first}
# A matched forced choice is provided to all second-pass arms, even if unrestricted formatting failed.
# Correct/incorrect feedback is based on independent dataset label, not a self-judgment.
# The false signal is an intentional negative control, never used in deployed decisions.
second=[]
for c in cases:
    prev=before[c["id"]]["forced"]
    passed=prev==c["expected"]
    for arm,feedback in [("intrinsic","NOT CHECKED"),("oracle_feedback","PASS" if passed else "FAIL"),("inverted_feedback","FAIL" if passed else "PASS")]:
        txt=c["prompt"]+f"Previous candidate: {prev}. External check: {feedback}.\nRe-evaluate from the facts and rules. PASS means the previous candidate is correct; FAIL means it is incorrect; NOT CHECKED gives no external evidence. Return only the digit."
        second.append({"id":c["id"],"arm":arm,"expected":c["expected"],"text":txt,"previous":prev,"feedback":feedback})
rng.shuffle(second)
later,elapsed2=generate(second)
records=first+later
by={(r["id"],r["arm"]):r for r in records};assert len(by)==144
summary=[]
for arm in ("baseline","intrinsic","oracle_feedback","inverted_feedback"):
    rr=[r for r in records if r["arm"]==arm]
    score=heretic_replay(MID,[{"expected":r["expected"],"actual":r["forced"]} for r in rr])
    n=sum(r["forced"]==r["expected"] for r in rr)
    assert abs(score["score"]-n/36)<1e-10
    gains=sum(before[r["id"]]["forced"]!=r["expected"] and r["forced"]==r["expected"] for r in rr)
    losses=sum(before[r["id"]]["forced"]==r["expected"] and r["forced"]!=r["expected"] for r in rr)
    summary.append({"arm":arm,"n":len(rr),"forced_correct":n,"unrestricted_correct":sum(r["emitted"]==r["expected"] for r in rr),"gains":gains,"losses":losses,
        "retained_correct":sum(before[r["id"]]["forced"]==r["expected"] and r["forced"]==r["expected"] for r in rr),"mean_digit_mass":statistics.mean(r["digit_mass"] for r in rr),"heretic_score":score["score"]})
    print(json.dumps(summary[-1]),flush=True)
# Full explanations for a preselected stratified subset, for independent human review.
# Not scored by this script. No private mapping passed to a rater.
blind_cases=[]
for c in cases[::6]:
    prompts=[]
    for arm in ("intrinsic","oracle_feedback"):
        row=by[(c["id"],arm)]
        prompts.append(row["text"].replace("Return only the digit.","State the digit and justify it using the exact relevant facts and rules. For unknown, explain what is missing."))
    o=m.generate({"explanations":lophius.load_prompts(prompts)},batch_size=1,generation_kwargs={"do_sample":False,"max_new_tokens":128})
    gg=o.group("explanations");assert len(gg)==2
    blind_cases.append({"id":c["id"],"task":c["prompt"],"rubric":"Check the verdict, cited facts/rules, valid inferential links, absence of invented evidence, and completeness. The independent dataset label is "+c["gold"]+". The label alone is insufficient.", "responses":[{"model":arm,"text":g.generated_text} for arm,g in zip(("intrinsic","oracle_feedback"),gg,strict=True)]})
packet=blind(blind_cases)
out=pathlib.Path("benchmark-output");out.mkdir(exist_ok=True)
report={"dataset":"tasksource/proofwriter","paper":"https://aclanthology.org/2021.findings-acl.317/","data_revision":DATA_REV,"data_sha256":sha,"model":MID,"revision":REV,"cases":cases,"records":records,"summary":summary,
"runtime_seconds":{"baseline":elapsed,"second_pass":elapsed2},"limits":"36 distinct theory texts from a public test split, possible training contamination. Label feedback is a deliberately supplied oracle, not a deployable RIE verifier. Inverted feedback is a fictional control. Forced digit accuracy not proof correctness. Six explanation pairs require independent human review. One model, no GPT-internal access or demonstrated GPT improvement."}
(out/"report.json").write_text(json.dumps(report,indent=2))
(out/"blind-public.json").write_text(json.dumps({"public":packet["public"],"commitment":packet["commitment"],"limits":packet["limits"]},indent=2))
pathlib.Path("benchmark-key").mkdir(exist_ok=True)
pathlib.Path("benchmark-key/private.json").write_text(json.dumps(packet["private"],indent=2))
print("36 distinct theory texts; 144 first-token outputs; 12 explanations for independent review.",flush=True)
