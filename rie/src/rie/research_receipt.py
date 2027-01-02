# SPDX-License-Identifier: AGPL-3.0-or-later
"""Local receipt join for recorded diagnostics and RIE evidence review.

A match establishes byte/record identity, not genuine capture or correct
annotation. No external calls, weight changes, automatic labels or uploads.
See RESEARCH_CYCLE.md for the explicit trust boundary.
"""
import argparse
import hashlib
import json
import pathlib
import re
import sys
from .core import digest, mapping, source
from .integrity import guarded_review

def text_hash(value):
    if not isinstance(value, str):
        raise ValueError("text required")
    return hashlib.sha256(value.encode("utf-8")).hexdigest()

def join(bundle):
    mapping(bundle)
    if bundle.get("mode") not in ("SYNTHETIC_FIXTURE","DECLARED_RECORDED_OUTPUT"):
        raise ValueError("explicit capture mode required")
    capture=mapping(bundle.get("capture"))
    request=mapping(bundle.get("review"))
    if "observations" in request:
        raise ValueError("observations must come from the matched annotations")
    if capture.get("tool")!="lophius":
        raise ValueError("expected the original Lophius adapter output shape")
    for field in ("version","model","revision"):
        if not isinstance(capture.get(field),str) or not capture[field]:
            raise ValueError("capture tool/model version required")
    if not re.fullmatch(r"[0-9a-f]{40}",capture["revision"]):
        raise ValueError("pinned model revision required")
    rows=capture.get("rows")
    notes=bundle.get("annotations")
    if not isinstance(rows,list) or not 1<=len(rows)<=128:
        raise ValueError("bounded nonempty capture required")
    if not isinstance(notes,list) or len(notes)!=len(rows):
        raise ValueError("every captured response requires exactly one annotation")
    attached=[]
    seen=set()
    for note in notes:
        mapping(note)
        i=note.get("capture_index")
        if type(i) is not int or not 0<=i<len(rows) or i in seen:
            raise ValueError("invalid or duplicate capture index")
        seen.add(i)
        raw=mapping(rows[i])
        prompt_sha=text_hash(raw.get("prompt"))
        response_sha=text_hash(raw.get("text"))
        if (note.get("prompt_sha256"),note.get("response_sha256"),note.get("row_digest"))!=(prompt_sha,response_sha,digest(raw)):
            raise ValueError("annotation bound to different captured row")
        reference=source(note.get("reference"))
        annotation_source=source(note.get("annotation_source"))
        observation=mapping(note.get("observation"))
        # The core checks unique IDs, paired labels, and invariance/change.
        attached.append((i,dict(observation),dict(capture_index=i,
            observation_id=observation.get("id"),prompt_sha256=prompt_sha,
            response_sha256=response_sha,row_digest=digest(raw),
            reference=reference,annotation_source=annotation_source,
            marks=dict(at_cap=raw.get("at_cap"),
                       entropy_present=isinstance(raw.get("entropy"),list),
                       logits_present=isinstance(raw.get("top_logits"),list),
                       hidden_norm_present=type(raw.get("first_hidden_norm")) in (int,float)))))
    attached.sort(key=lambda x:x[0])
    observations=[o for i,o,r in attached]
    result=guarded_review(dict(request,observations=observations))
    return dict(schema=1,mode=bundle["mode"],scope=result["scope"],
        capture=dict(tool=capture["tool"],version=capture["version"],model=capture["model"],
                     revision=capture["revision"],digest=digest(capture),
                     authenticity="NOT_VERIFIED"),
        bundle_digest=digest(bundle),
        observations_digest=digest(observations),
        row_receipts=[r for i,o,r in attached],review=result,
        scorer_observations=observations,
        scorer_status=dict(heretic="NOT_RUN",
                    llm_beliefs="NOT_RUN" if all(o["expected"].upper() in ("YES","NO") and o["actual"].upper() in ("YES","NO") for o in observations) else "OUTSIDE_BINARY_SCOPE"),
        annotation_status="CALLER_SUPPLIED_NOT_INDEPENDENTLY_VERIFIED",
        model_improvement="NOT_MEASURED",
        limits="The join verifies local content identity and structural pairing. It does not authenticate capture, establish independent reference correctness, infer hidden-state causality, or certify source truth. Keep raw captures and receipt private unless explicitly authorized to share.")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle",help="local JSON file, or - for stdin")
    args=parser.parse_args()
    try:
        if args.bundle=="-":
            raw=sys.stdin.buffer.read(8_000_001)
        else:
            p=pathlib.Path(args.bundle)
            if p.stat().st_size>8_000_000: raise ValueError("bundle too large")
            raw=p.read_bytes()
        if len(raw)>8_000_000: raise ValueError("bundle too large")
        result=join(json.loads(raw))
        print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
        return 0
    except (ValueError,TypeError,KeyError,OSError) as exc:
        print(f"RIE receipt: {exc}",file=sys.stderr)
        return 2

if __name__=="__main__":
    raise SystemExit(main())
