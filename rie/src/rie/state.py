# SPDX-License-Identifier: AGPL-3.0-or-later
"""Pure versioned state transitions with explicit previews and receipt retention."""
from copy import deepcopy
from .core import digest, mapping, ident, regression
from .integrity import guarded_review

MAX_EVENTS=64

def _fingerprint(packet):
    # Reordering declarative lists is not a new research state.
    p=deepcopy(packet)
    for k in ("facts","rules","origins"):
        p[k]=sorted(p.get(k,[]),key=lambda x:x["id"])
    p["targets"]=sorted(p["targets"])
    for row in p["rules"]:row["if"]=sorted(set(row["if"]))
    for row in p["origins"]:row["parents"]=sorted(row.get("parents",[]))
    return digest(p)

def initialize(packet,receipts=None):
    receipts=[] if receipts is None else receipts
    guarded_review({"packet":packet,"receipts":receipts})
    initial=deepcopy(packet)
    root=digest({"schema":1,"initial":initial,"initial_receipts":receipts})
    return {"schema":1,"initial":initial,"initial_receipts":deepcopy(receipts),"events":[],"head":root,"packet":deepcopy(initial),"receipts":deepcopy(receipts)}

def _validate_operation(op):
    mapping(op)
    if not {"id","kind","packet","reason"}<=set(op)<= {"id","kind","packet","reason","receipts"} or op["kind"]!="replace_packet":raise ValueError("typed replace_packet operation required")
    ident(op["id"])
    if not isinstance(op["reason"],str) or not op["reason"].strip():raise ValueError("reason required")

def _transition(packet,receipts,op):
    _validate_operation(op)
    new=deepcopy(op["packet"])
    old_items={x["id"]:x for x in packet["facts"]+packet["rules"]}
    new_items={x["id"]:x for x in new["facts"]+new["rules"]}
    if "receipts" in op:
        rr=deepcopy(op["receipts"])
    else:
        rr=deepcopy([r for r in receipts if r["item"] in new_items and old_items[r["item"]]["source"]==new_items[r["item"]]["source"]])
    result=guarded_review({"packet":new,"before":packet,"receipts":rr})
    return new,rr,result

def replay(state,expected_head=None):
    mapping(state)
    if state.get("schema")!=1:raise ValueError("state schema")
    events=state.get("events")
    if not isinstance(events,list) or len(events)>MAX_EVENTS:raise ValueError("event limit")
    packet=deepcopy(state["initial"]);receipts=deepcopy(state["initial_receipts"])
    guarded_review({"packet":packet,"receipts":receipts})
    head=digest({"schema":1,"initial":packet,"initial_receipts":receipts})
    seen=set();history=[_fingerprint(packet)]
    for e in events:
        mapping(e)
        if set(e)!={"previous","operation","preview_digest","approval","event_digest"}:raise ValueError("event fields")
        if e["previous"]!=head:raise ValueError("broken chain")
        op=e["operation"]
        if op["id"] in seen:raise ValueError("duplicate event ID")
        seen.add(op["id"])
        new,rr,report=_transition(packet,receipts,op)
        expected=digest({"head":head,"operation":op,"report":report})
        if e["preview_digest"]!=expected:raise ValueError("preview mismatch")
        if e["approval"]!={"decision":"approve","preview_digest":expected}:raise ValueError("approval mismatch")
        head=digest({k:v for k,v in e.items() if k!="event_digest"})
        if head!=e["event_digest"]:raise ValueError("event digest mismatch")
        packet,receipts=new,rr;history.append(_fingerprint(packet))
    if state.get("head")!=head or state.get("packet")!=packet or state.get("receipts")!=receipts:raise ValueError("state snapshot mismatch")
    if expected_head is not None and head!=expected_head:raise ValueError("trusted head mismatch")
    return {"head":head,"packet":packet,"receipts":receipts,"event_count":len(events),"state_fingerprints":history,
        "external_head_checked":expected_head is not None,"limits":"Hash chain detects modification relative to a trusted head. It is not a signature, external timestamp or authorization service."}

def preview(state,operation):
    current=replay(state)
    _validate_operation(operation)
    if current["event_count"]>=MAX_EVENTS:raise ValueError("event limit")
    if any(e["operation"]["id"]==operation["id"] for e in state["events"]):raise ValueError("duplicate event ID")
    new,rr,report=_transition(current["packet"],current["receipts"],operation)
    changed=report["regression"]
    same=_fingerprint(current["packet"])==_fingerprint(new) and digest(current["receipts"])==digest(rr)
    return {"head":current["head"],"operation":deepcopy(operation),"report":report,
        "regression":changed,"same_packet":same,"previous_state_revisited":_fingerprint(new) in current["state_fingerprints"],
        "preview_digest":digest({"head":current["head"],"operation":operation,"report":report}),
        "requires_explicit_approval":True,"executed":False}

def commit(state,operation,approval,expected_head):
    p=preview(state,operation)
    if p["head"]!=expected_head:raise ValueError("stale head")
    if approval!={"decision":"approve","preview_digest":p["preview_digest"]}:raise ValueError("explicit matching approval required")
    if p["same_packet"]:raise ValueError("redundant identical state")
    e={"previous":expected_head,"operation":deepcopy(operation),"preview_digest":p["preview_digest"],"approval":deepcopy(approval)}
    e["event_digest"]=digest(e)
    new=deepcopy(state);new["events"].append(e);new["head"]=e["event_digest"]
    new["packet"],new["receipts"],_=_transition(state["packet"],state["receipts"],operation)
    replay(new)
    return new
