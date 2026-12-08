# SPDX-License-Identifier: AGPL-3.0-or-later
"""Blinded paired evaluation inspired by Chatbot Clinic; no generated answers."""
import secrets
from collections import defaultdict
from .core import digest, mapping, ident

def blind(cases):
    if not isinstance(cases,list) or not 1<=len(cases)<=256:raise ValueError("bounded evaluation cases")
    public=[];key=[];seen=set()
    for c in cases:
        mapping(c);cid=ident(c["id"])
        if cid in seen:raise ValueError("duplicate case")
        seen.add(cid)
        if not isinstance(c.get("task"),str) or not isinstance(c.get("rubric"),str):raise ValueError("task and rubric required")
        rows=c.get("responses")
        if not isinstance(rows,list) or len(rows)!=2:raise ValueError("two actual recorded responses required")
        for r in rows:
            if not isinstance(r.get("model"),str) or not isinstance(r.get("text"),str):raise ValueError("model and text required")
        if rows[0]["model"]==rows[1]["model"]:raise ValueError("distinct model/config labels required")
        # No model metadata in public packet. Text itself may reveal identity.
        order=[0,1];secrets.SystemRandom().shuffle(order)
        pub={"id":cid,"task":c["task"],"rubric":c["rubric"],"A":rows[order[0]]["text"],"B":rows[order[1]]["text"]}
        public.append(pub);key.append({"id":cid,"A":rows[order[0]]["model"],"B":rows[order[1]]["model"]})
    private={"nonce":secrets.token_hex(32),"mapping":key,"public_sha256":digest(public)}
    return {"public":public,"commitment":digest(private),"private":private,
        "limits":"Separate private mapping from rater. Response text may leak identity. No claim of independent raters or factual correctness."}

def score(public,commitment,private,votes):
    if digest(private)!=commitment or digest(public)!=private["public_sha256"]:raise ValueError("blind packet mismatch")
    ids={c["id"] for c in public};by={c["id"]:c for c in private["mapping"]}
    if len(ids)!=len(public) or set(by)!=ids or len(by)!=len(private["mapping"]):raise ValueError("case mismatch")
    if not isinstance(votes,list) or len(votes)>4096:raise ValueError("bounded votes")
    seen=set();counts=defaultdict(int);rubric=defaultdict(lambda:defaultdict(int));ties=abstain=0
    for v in votes:
        r=ident(v["rater"]);cid=ident(v["case"])
        if cid not in ids or (r,cid) in seen:raise ValueError("unknown case or duplicate rater vote")
        seen.add((r,cid))
        if v["preference"] not in ("A","B","TIE","ABSTAIN"):raise ValueError("invalid preference")
        if v["preference"]=="TIE":ties+=1
        elif v["preference"]=="ABSTAIN":abstain+=1
        else:counts[by[cid][v["preference"]]]+=1
        for side in ("A","B"):
            val=v.get("correctness",{}).get(side,"UNASSESSED")
            if val not in ("PASS","FAIL","UNASSESSED"):raise ValueError("invalid rubric status")
            rubric[by[cid][side]][val]+=1
    return {"preferences":dict(counts),"ties":ties,"abstentions":abstain,"rubric":{k:dict(v) for k,v in rubric.items()},
        "votes":len(votes),"cases":len(ids),"limits":"Rater-provided judgments, not proof of truth or independent validation. Preference and rubric correctness are separate."}
