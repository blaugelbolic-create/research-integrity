# SPDX-License-Identifier: AGPL-3.0-or-later
"""Pure versioned research-state transitions; no shell, network or filesystem mutation."""
from copy import deepcopy
from .core import digest, mapping, ident, regression
from .integrity import guarded_review

MAX_EVENTS=64

def initialize(packet):
    report=guarded_review({"packet":packet})
    initial=deepcopy(packet)
    root=digest({"schema":1,"initial":initial})
    return {"schema":1,"initial":initial,"events":[],"head":root,"packet":deepcopy(initial)}

def _validate_operation(op):
    mapping(op)
    if set(op)!={"id","kind","packet","reason"} or op["kind"]!="replace_packet":raise ValueError("typed replace_packet operation required")
    ident(op["id"])
    if not isinstance(op["reason"],str) or not op["reason"].strip():raise ValueError("reason required")

def _transition(packet,op):
    _validate_operation(op)
    new=deepcopy(op["packet"])
    result=guarded_review({"packet":new,"before":packet})
    return new,result

def replay(state):
    mapping(state)
    if state.get("schema")!=1:raise ValueError("state schema")
    events=state.get("events")
    if not isinstance(events,list) or len(events)>MAX_EVENTS:raise ValueError("event limit")
    packet=deepcopy(state["initial"])
    guarded_review({"packet":packet})
    head=digest({"schema":1,"initial":packet})
    seen=set()
    for e in events:
        mapping(e)
        if set(e)!={"previous","operation","preview_digest","approval","event_digest"}:raise ValueError("event fields")
        if e["previous"]!=head:raise ValueError("broken chain")
        op=e["operation"]
        if op["id"] in seen:raise ValueError("duplicate event ID")
        seen.add(op["id"])
        new,report=_transition(packet,op)
        expected=digest({"head":head,"operation":op,"report":report})
        if e["preview_digest"]!=expected:raise ValueError("preview mismatch")
        if e["approval"]!={"decision":"approve","preview_digest":expected}:raise ValueError("approval mismatch")
        head=digest({k:v for k,v in e.items() if k!="event_digest"})
        if head!=e["event_digest"]:raise ValueError("event digest mismatch")
        packet=new
    if state.get("head")!=head or state.get("packet")!=packet:raise ValueError("state snapshot mismatch")
    return {"head":head,"packet":packet,"event_count":len(events),"limits":"Hash chain detects modification relative to a trusted head. It is not a signature, external timestamp or authorization service."}

def preview(state,operation):
    current=replay(state)
    if current["event_count"]>=MAX_EVENTS:raise ValueError("event limit")
    if any(e["operation"]["id"]==operation.get("id") for e in state["events"]):raise ValueError("duplicate event ID")
    new,report=_transition(current["packet"],operation)
    changed=regression(current["packet"],new)
    same=digest(current["packet"])==digest(new)
    return {"head":current["head"],"operation":deepcopy(operation),"report":report,
        "regression":changed,"same_packet":same,"preview_digest":digest({"head":current["head"],"operation":operation,"report":report}),
        "requires_explicit_approval":True,"executed":False}

def commit(state,operation,approval,expected_head):
    p=preview(state,operation)
    if p["head"]!=expected_head:raise ValueError("stale head")
    if approval!={"decision":"approve","preview_digest":p["preview_digest"]}:raise ValueError("explicit matching approval required")
    if p["same_packet"]:raise ValueError("redundant identical state")
    e={"previous":expected_head,"operation":deepcopy(operation),"preview_digest":p["preview_digest"],"approval":deepcopy(approval)}
    e["event_digest"]=digest(e)
    new=deepcopy(state);new["events"].append(e);new["head"]=e["event_digest"];new["packet"]=deepcopy(operation["packet"])
    replay(new)
    return new
