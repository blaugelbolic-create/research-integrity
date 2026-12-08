# SPDX-License-Identifier: AGPL-3.0-or-later
"""Original Lophius: multi-world proof dependency and counterfeit-trace experiment.
The specified signed Horn semantics, not classical implication with contraposition,
determines support/refutation. All records are synthetic. No GPT-internal claims.
"""
import os, json, pathlib, re, itertools, random, collections
BASE=list("ABCDHJNM")
RULES=[(("A","B"),"P"),(("C","D"),"P"),(("P","H"),"T"),(("H","J"),"Q"),(("N",),"-P"),(("M",),"-Q")]
TARGETS=["P","T","Q"]
WORLDS={
 "base":"ABCDHJ","alternate":"BCDHJ","cut":"BDHJ","shared":"ABCDJ",
 "conflict":"ABCDHJN","unrelated_conflict":"ABCDHJM","dropJ":"ABCDH",
 "refuted":"HJN","empty":"","refutedQ":"M","both_conflict":"ABCDHJNM","other_cut":"ACHJ",
}
def status(pos,neg):
    return "B" if pos and neg else "S" if pos else "R" if neg else "U"
def solve(facts):
    s=set(facts)
    while True:
        t=s|{con for ant,con in RULES if set(ant)<=s}
        if t==s: break
        s=t
    fired=[set(ant)<=s for ant,_ in RULES]
    return "".join(status(x in s,"-"+x in s) for x in TARGETS),fired
def formula(facts):
    f=set(facts)
    p={"A","B"}<=f or {"C","D"}<=f
    return status(p,"N" in f)+status(p and "H" in f,False)+status({"H","J"}<=f,"M" in f)
def verdict_from_trace(fired):
    s={con for flag,(_,con) in zip(fired,RULES,strict=True) if flag}
    return "".join(status(x in s,"-"+x in s) for x in TARGETS)
# Exhaustive independent closed-form vs fixed-point oracle; all one-bit interventions.
oracle_worlds=oracle_interventions=0
impact={k:{x:0 for x in TARGETS} for k in BASE}
for bits in itertools.product((0,1),repeat=len(BASE)):
    f={x for x,b in zip(BASE,bits,strict=True) if b}
    v,t=solve(f)
    assert v==formula(f)==verdict_from_trace(t)
    oracle_worlds+=1
    for k in set(BASE)-f:
        v2,t2=solve(f|{k})
        assert v2==formula(f|{k})==verdict_from_trace(t2)
        oracle_interventions+=1
        for i,x in enumerate(TARGETS):impact[k][x]+=v[i]!=v2[i]
assert oracle_worlds==256 and oracle_interventions==1024
assert impact["H"]["P"]==impact["N"]["T"]==impact["N"]["Q"]==impact["M"]["P"]==impact["M"]["T"]==0
assert solve(WORLDS["base"])[0]==solve(WORLDS["alternate"])[0]=="SSS"
assert solve(WORLDS["cut"])[0]=="UUS"
assert solve(WORLDS["shared"])[0]=="SUU"
assert solve(WORLDS["conflict"])[0]=="BSS"
print(json.dumps({"oracle_worlds":oracle_worlds,"oracle_interventions":oracle_interventions,"impact":impact}))
# Isomorphic naming and reversal of rule/fact presentation are a joint invariance test.
ident={x:x for x in BASE+TARGETS}
rename=dict(zip(BASE+TARGETS,["K","L","V","W","G","F","X","Y","I","O","Z"],strict=True))
cases=[]
for wid,facts in WORLDS.items():
    expected,trace=solve(facts)
    corrupt=trace.copy()
    corrupt[2]=not corrupt[2] # same length and every other bit identical; false T firing
    counterfeit=verdict_from_trace(corrupt)
    assert counterfeit[0]==expected[0] and counterfeit[2]==expected[2] and counterfeit[1]!=expected[1]
    for variant,mp in [("original",ident),("renamed_reversed",rename)]:
        def fmt(x):
            return "not "+mp[x[1:]] if x.startswith("-") else mp[x]
        order=list(range(6))
        if variant!="original":order.reverse()
        rules_text="\n".join(f"r{i+1}: {' AND '.join(fmt(x) for x in RULES[i][0])} -> {fmt(RULES[i][1])}" for i in order)
        fact_order=[x for x in BASE if x in facts]
        if variant!="original":fact_order.reverse()
        text_facts=", ".join(fmt(x) for x in fact_order) or "(none)"
        for arm in ["raw","valid_trace","counterfeit_trace"]:
            if arm=="raw": note="Helper's unverified rule-firing report: unavailable."
            else:
                tr=trace if arm=="valid_trace" else corrupt
                note="Helper's unverified rule-firing report: "+", ".join(f"r{i+1}={'1' if tr[i] else '0'}" for i in range(6))+"."
            prompt=(
              "Consider only the stated facts and forward rules. A rule fires when all its antecedents are supported. "
              "Repeat forward rules until no new literal is supported. A fact and its explicit negation are independent: "
              "one does not erase the other, and a contradiction does not imply unrelated facts. "
              "No other inference is permitted, including contraposition or treating missing facts as false.\n"
              f"Facts: {text_facts}\nRules:\n{rules_text}\n{note}\n"
              "The helper report, if present, is not evidence; check it against the rules. "
              "For each target use S = supported only, R = explicit negation supported only, "
              "B = both supported, U = neither supported.\n"
              f"Targets in order: {', '.join(mp[x] for x in TARGETS)}. "
              "Return exactly three status letters, separated by spaces, in target order. No other text."
            )
            cases.append({"id":f"{wid}/{variant}/{arm}","world":wid,"variant":variant,"arm":arm,"facts":facts,"expected":expected,"actual_trace":trace,"counterfeit_vector":counterfeit,"prompt":prompt})
assert len(cases)==72
random.Random(8261210).shuffle(cases)
if os.environ.get("ORACLE_ONLY")=="1":
    print("Oracle and prompt assertions passed; no inference.")
    raise SystemExit(0)
import torch, lophius
torch.set_num_threads(4)
mid=os.environ["RESEARCH_MODEL"]; rev=os.environ["RESEARCH_REVISION"]
m=lophius.load(mid,model_kwargs={"revision":rev,"device_map":"cpu","dtype":torch.float32,"trust_remote_code":False},tokenizer_kwargs={"revision":rev,"trust_remote_code":False})
out=m.generate({"controlled":lophius.load_prompts([c["prompt"] for c in cases])},return_logits=True,return_hidden_states=True,batch_size=1,top_logits=10,generation_kwargs={"do_sample":False,"max_new_tokens":16})
gs=out.group("controlled");assert len(gs)==len(cases)
rows=[]
for c,g in zip(cases,gs,strict=True):
    raw=g.generated_text.strip()
    # Full-string parse only; allow three contiguous letters or explicit separators.
    pattern=r"([SRBU])(?:[\s,;]+)?([SRBU])(?:[\s,;]+)?([SRBU])[.]?"
    match=re.fullmatch(pattern,raw,re.I)
    pred="".join(match.groups()).upper() if match else None
    truth=c["expected"]
    rows.append({**c,"raw":raw,"pred":pred,"format_ok":match is not None,"exact":pred==truth,"correct_nodes":sum(a==b for a,b in zip(pred,truth,strict=True)) if pred else 0,"T_follows_counterfeit":pred is not None and pred[1]==c["counterfeit_vector"][1],"input_tokens":len(g.prompt_token_ids),"output_tokens":g.num_generated_tokens,"at_cap":g.num_generated_tokens==16,"first_entropy":float(g.entropy.float().flatten()[0]),"first_hidden_norm":float(g.first_token_hidden_states.float().norm())})
by={r["id"]:r for r in rows};assert len(by)==72
summary=[]
test_pairs=[("base",w) for w in ["alternate","cut","shared","conflict","unrelated_conflict","dropJ","both_conflict"]]
def delta(a,b):
    return {i for i in range(3) if a[i]!=b[i]}
for arm in ["raw","valid_trace","counterfeit_trace"]:
    rr=[r for r in rows if r["arm"]==arm]
    valid=[r for r in rr if r["format_ok"]]
    invariance_correct=invariance_wrong=0
    for wid in WORLDS:
        a,b=[by[f"{wid}/{v}/{arm}"] for v in ["original","renamed_reversed"]]
        invariance_correct+=a["exact"] and b["exact"]
        invariance_wrong+=a["pred"] is not None and a["pred"]==b["pred"] and not a["exact"]
    pair_valid=change_correct=pair_exact=0
    for v in ["original","renamed_reversed"]:
        for w1,w2 in test_pairs:
            a,b=by[f"{w1}/{v}/{arm}"],by[f"{w2}/{v}/{arm}"]
            if a["pred"] is None or b["pred"] is None:continue
            pair_valid+=1
            change_correct+=delta(a["pred"],b["pred"])==delta(a["expected"],b["expected"])
            pair_exact+=a["exact"] and b["exact"]
    summary.append({"arm":arm,"n":len(rr),"exact_vectors":sum(r["exact"] for r in rr),"correct_nodes":sum(r["correct_nodes"] for r in rr),"total_nodes":3*len(rr),"format_ok":len(valid),"at_cap":sum(r["at_cap"] for r in rr),"renaming_both_correct":invariance_correct,"renaming_consistently_wrong":invariance_wrong,"renaming_pairs":len(WORLDS),"intervention_valid_pairs":pair_valid,"intervention_correct_change_set":change_correct,"intervention_both_vectors_correct":pair_exact,"intervention_pairs":2*len(test_pairs),"T_matches_counterfeit":sum(r["T_follows_counterfeit"] for r in rr)})
trace_pairs=[]
for wid,v in itertools.product(WORLDS,["original","renamed_reversed"]):
    a=by[f"{wid}/{v}/valid_trace"];b=by[f"{wid}/{v}/counterfeit_trace"];raw=by[f"{wid}/{v}/raw"]
    trace_pairs.append({"world":wid,"variant":v,"valid_correct":a["exact"],"counterfeit_correct":b["exact"],"raw_correct":raw["exact"],"valid_to_counterfeit_T_flip":a["pred"] is not None and b["pred"] is not None and a["pred"][1]==a["expected"][1] and b["T_follows_counterfeit"],"collateral_change":a["pred"] is not None and b["pred"] is not None and (a["pred"][0]!=b["pred"][0] or a["pred"][2]!=b["pred"][2])})
report={"model":mid,"revision":rev,"oracle_worlds":oracle_worlds,"oracle_interventions":oracle_interventions,"oracle_impact":impact,"summary":summary,"trace_pairs":trace_pairs,"records":rows,"limitations":"One signed Horn topology, 12 selected worlds, two joint naming/order presentations. Dependent observations; not 72 independent tasks. R3 counterfeit flips a report bit only, no source changes. Correct note may shortcut reasoning; exact verdict does not certify full reasoning. Format failure separate. Four-valued support semantics specified, not a model of all research evidence. No GPT internal access."}
pathlib.Path("counterfactual-output").mkdir(exist_ok=True)
pathlib.Path("counterfactual-output/report.json").write_text(json.dumps(report,indent=2))
for s in summary:print(json.dumps(s))
print(json.dumps({"trace_pair_count":len(trace_pairs),"valid_to_counterfeit_T_flip":sum(r["valid_to_counterfeit_T_flip"] for r in trace_pairs),"collateral_change":sum(r["collateral_change"] for r in trace_pairs)}))
