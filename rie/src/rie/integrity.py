# SPDX-License-Identifier: AGPL-3.0-or-later
"""Evidence receipts and conditional closure. No network, trust or truth oracle."""
from collections import defaultdict
import hashlib
from .core import analyze, digest, mapping, ident, array, plan

def source_audit(packet, receipts=None, removed=None):
    """Match independently supplied retrieval bytes (UTF-8 text) and exact spans.
    The caller must actually obtain the text; the tool cannot authenticate its origin.
    """
    base=analyze(packet,removed)
    receipts=[] if receipts is None else receipts
    if not isinstance(receipts,list) or len(receipts)>256:raise ValueError("bounded receipt list required")
    by={}
    for r in receipts:
        mapping(r)
        k=ident(r.get("item"))
        if k not in base["sources"] or k in by:raise ValueError("unknown or duplicate receipt item")
        if not isinstance(r.get("text"),str) or len(r["text"].encode())>2000000:raise ValueError("bounded source text required")
        if not isinstance(r.get("retrieval_id"),str) or not r["retrieval_id"].strip():raise ValueError("retrieval ID required")
        for field in ("uri","version","locator"):
            if not isinstance(r.get(field),str):raise ValueError("receipt source identity required")
        start,end=r.get("start"),r.get("end")
        if type(start) is not int or type(end) is not int or not 0<=start<end<=len(r["text"]):raise ValueError("invalid codepoint span")
        by[k]=r
    checks={}
    identities=defaultdict(list)
    for k,s in base["sources"].items():
        identities[("locator",s["uri"],s["version"],s["locator"])].append(k)
        if s.get("sha256"):identities[("document_digest",s["sha256"])].append(k)
        if s.get("excerpt"):identities[("excerpt_digest",hashlib.sha256(s["excerpt"].encode()).hexdigest())].append(k)
        r=by.get(k)
        status="NOT_CHECKED"
        if r is not None:
            sha=hashlib.sha256(r["text"].encode()).hexdigest()
            span=r["text"][r["start"]:r["end"]]
            if any(r[x]!=s[x] for x in ("uri","version","locator")):status="IDENTITY_MISMATCH"
            elif s.get("sha256") and s["sha256"]!=sha:status="DOCUMENT_MISMATCH"
            elif not s.get("excerpt"):status="NO_DECLARED_EXCERPT"
            elif s["excerpt"]!=span:status="EXCERPT_MISMATCH"
            else:status="TEXT_MATCH"
            checks[k]={"status":status,"retrieval_id":r["retrieval_id"],"supplied_text_sha256":sha}
        else:checks[k]={"status":status}
    aliases=[]
    for identity,ids in identities.items():
        roots={tuple(base["item_roots"][k]) for k in ids}
        if len(ids)>1 and len(roots)>1:
            aliases.append({"kind":identity[0],"items":sorted(ids),"declared_roots":[list(x) for x in sorted(roots)],
                "status":"REVIEW_SHARED_ORIGIN","note":"Possible common source; do not assume independence or automatically merge."})
    targets={}
    for t,c in base["conclusions"].items():
        used={k for group in (c["support"],c["counter_support"]) for s in group for k in s}
        targets[t]={"conditional_status":c["status"],"unmatched_items":sorted(k for k in used if checks[k]["status"]!="TEXT_MATCH"),
            "source_aliases":[a for a in aliases if len(used.intersection(a["items"]))>1],
            "matching_supports":[s for s in c["support"] if all(checks[k]["status"]=="TEXT_MATCH" for k in s)],
            "matching_counter_supports":[s for s in c["counter_support"] if all(checks[k]["status"]=="TEXT_MATCH" for k in s)],
            "truth_verified":False}
    return {"packet_sha256":base["packet_sha256"],"items":checks,"aliases":aliases,"targets":targets,
        "limits":"TEXT_MATCH is a byte/span match to caller-supplied UTF-8 text, not authenticated retrieval, valid inference, source independence or truth. A source may be fabricated by the caller."}

def guarded_review(request):
    from .core import review
    result=review(request)
    audit=source_audit(request["packet"],request.get("receipts"),request.get("removed"))
    result["source_audit"]=audit
    for t,row in audit["targets"].items():
        if row["unmatched_items"]:
            result["obligations"].append({"target":t,"reason":"SOURCE_TEXT_UNMATCHED","items":row["unmatched_items"]})
        if row["source_aliases"]:result["obligations"].append({"target":t,"reason":"POSSIBLE_SHARED_SOURCE","items":row["source_aliases"]})
    result["closure"]={"status":"NOT_CERTIFIED","scope":result["scope"],
        "conditional_decision":result.get("query_plan",{}).get("status"),
        "reason":"Conditional logic and matching source text do not certify real-world evidence completeness, authenticity or inference validity."}
    return result
