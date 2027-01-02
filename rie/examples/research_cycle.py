# SPDX-License-Identifier: AGPL-3.0-or-later
"""One auditable research-cycle control; synthetic, no model calls.

Run from repository root after installing ./rie:
    python rie/examples/research_cycle.py
All world labels are derived by the existing RIE kernel. An independent
Boolean oracle verifies the construction; no world labels are injected into
the planner independently of the facts. This is not a language-model score.
"""
import itertools
import json
from rie.core import analyze, review, compare_observations, digest

SCOPE = "synthetic:conditional-evidence-acquisition:v1"
KEYS = ("route", "left", "right", "date")
BITS = tuple(itertools.product(("0", "1"), repeat=len(KEYS)))

def packet(known):
    def item(name, literal, origin, status="admitted"):
        return dict(id=name, literal=literal, origin=origin, status=status,
                    scope=SCOPE, source=dict(uri="urn:rie:synthetic:"+name,
                    version="1", locator="explicit control fixture"))
    facts = []
    for key in KEYS:
        for value in ("0", "1"):
            facts.append(item(key+"_"+value,
                              key if value=="1" else "!"+key,
                              key, "admitted" if known.get(key)==value else "candidate"))
    rules = []
    for route,selected in (("route","left"),("!route","right")):
        for outcome in ("0","1"):
            name = selected+"_rule_"+outcome
            rules.append(dict(id=name, **{"if":[route,selected if outcome=="1" else "!"+selected]},
                        then="T" if outcome=="1" else "!T", origin="rules",
                        status="admitted", scope=SCOPE,
                        source=dict(uri="urn:rie:synthetic:"+name,version="1",
                                    locator="explicit control fixture")))
    return dict(schema=1, scope=SCOPE, origins=[dict(id=k) for k in (*KEYS,"rules")],
                facts=facts,rules=rules,targets=["T"])

def status(known):
    return analyze(packet(known))["conclusions"]["T"]["status"]

def oracle(facts):
    return "SUPPORTED" if facts["left" if facts["route"]=="1" else "right"]=="1" else "REFUTED"

def worlds():
    out=[]
    for i,bits in enumerate(BITS):
        full=dict(zip(KEYS,bits))
        decision=status(full)
        if decision!=oracle(full):
            raise AssertionError("independent oracle disagrees")
        out.append(dict(id="w"+str(i),decision=decision,answers=full))
    return out

def adaptive(all_worlds, hidden):
    known={}
    history=[]
    # Only the synthetic observation provider can read the hidden assignment.
    for _ in range(len(KEYS)+1):
        spec=dict(scope=SCOPE,queries=[dict(id=k,cost=1) for k in KEYS],
                  worlds=all_worlds,known=dict(known),exhaustive=False)
        audit=review(dict(packet=packet(known),countermodels=spec))
        plan=audit["query_plan"]
        # The coverage flag is deliberately false even in this control.
        # Conditional agreement and actual proof support must both hold.
        history.append(dict(known=dict(known),packet_sha256=audit["evidence"]["packet_sha256"],
                            proof_status=audit["evidence"]["conclusions"]["T"]["status"],
                            feasible=plan["feasible"],decisions=plan["decisions"],
                            next_queries=plan.get("optimal_queries",[]),
                            certified_closure=plan["research_closure_certified"]))
        if plan["conditional_stop"]:
            decision=plan["decisions"][0]
            if status(known)!=decision or decision!=oracle(hidden):
                raise AssertionError("conditional agreement without matching proof")
            return dict(decision=decision,queries=len(known),history=history)
        if plan["status"]!="NEEDS_EVIDENCE" or not plan["optimal_queries"]:
            raise AssertionError("unexpected unresolved control")
        q=plan["optimal_queries"][0]
        if q in known:
            raise AssertionError("repeated query")
        known[q]=hidden[q]
    raise AssertionError("query budget exceeded")

def fixed(all_worlds, query_set, hidden):
    known={q:hidden[q] for q in query_set}
    feasible=[w for w in all_worlds if all(w["answers"][q]==a for q,a in known.items())]
    decisions={w["decision"] for w in feasible}
    return len(decisions)==1 and status(known)==next(iter(decisions))

def main():
    all_worlds=worlds()
    trace=[adaptive(all_worlds,w["answers"]) for w in all_worlds]
    fixed_scores=[]
    for chosen in itertools.combinations(KEYS,2):
        fixed_scores.append(dict(queries=chosen,decided=sum(fixed(all_worlds,chosen,w["answers"]) for w in all_worlds)))
    best=max(x["decided"] for x in fixed_scores)
    if max(t["queries"] for t in trace)!=2 or best!=8:
        raise AssertionError("unexpected control result")
    # Explicitly fabricated diagnostic labels for a negative control,
    # never represented as responses measured from an actual language model.
    baseline=[]; checked=[]
    for i in range(0,len(all_worlds),2):
        a,b=all_worlds[i:i+2]
        if a["decision"]!=b["decision"]:
            raise AssertionError("date should not change target")
        for w in (a,b):
            row=dict(id=w["id"],pair="date_"+str(i),condition=w["answers"]["date"],
                     relation="invariance",expected=oracle(w["answers"]))
            baseline.append(dict(row,actual="SUPPORTED"))
            checked.append(dict(row,actual=trace[int(w["id"][1:])]["decision"]))
    # The deliberately constant stub is invariant yet wrong on half the worlds.
    result=dict(scope=SCOPE,mode="SYNTHETIC_CONTROL_ONLY",worlds=len(all_worlds),
                input_digest=digest(all_worlds),adaptive_max_queries=max(t["queries"] for t in trace),
                adaptive_correct=sum(t["decision"]==w["decision"] for t,w in zip(trace,all_worlds)),
                fixed_two_query_best=best,fixed_scores=fixed_scores,
                constant_stub=compare_observations(baseline),
                checked_stub=compare_observations(checked),trace=trace,
                diagnostics=dict(lophius="NOT_RUN",heretic_scorer="NOT_RUN",
                                 llm_beliefs="NOT_RUN",real_model_improvement="NOT_MEASURED"))
    if result["adaptive_correct"]!=16 or result["constant_stub"]["individual_correct"]!=8:
        raise AssertionError("unexpected recorded control result")
    print(json.dumps(result,indent=2,sort_keys=True))

if __name__=="__main__":
    main()
