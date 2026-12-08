# SPDX-License-Identifier: AGPL-3.0-or-later
"""Counterexample reduction and independently computed closure oracle."""
from .core import prepare,analyze,neg,verdict
from copy import deepcopy

def oracle(packet,removed=()):
    f,r,_,targets=prepare(packet)
    removed=set(removed)
    if not removed<=set(f)|set(r):raise ValueError("unknown removed IDs")
    s={x["literal"] for k,x in f.items() if x["status"]=="admitted" and k not in removed}
    while True:
        t=s|{x["then"] for k,x in r.items() if x["status"]=="admitted" and k not in removed and set(x["if"])<=s}
        if t==s:break
        s=t
    return {t:verdict(t in s,neg(t) in s) for t in targets}

def differential(packet):
    actual={k:x["status"] for k,x in analyze(packet)["conclusions"].items()}
    expected=oracle(packet)
    return {"actual":actual,"expected":expected,"match":actual==expected}

def minimize_regression(packet,target,removed):
    # Recompute actual predicate after every removal; never pretend a stored LLM answer was regenerated.
    original=analyze(packet)["conclusions"][target]["status"]
    removed=list(dict.fromkeys(removed))
    after=analyze(packet,removed)["conclusions"][target]["status"]
    if after==original:raise ValueError("no status regression to minimize")
    count=0
    while True:
        changed=False
        for x in list(removed):
            q=[k for k in removed if k!=x];count+=1
            if analyze(packet,q)["conclusions"][target]["status"]==after:
                removed=q;changed=True
        if not changed:break
    return {"target":target,"before":original,"after":after,"removed":removed,"checks":count,
        "minimality":"single-deletion minimal under the tested status predicate, not globally minimum cardinality"}
