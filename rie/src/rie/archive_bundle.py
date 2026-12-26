# SPDX-License-Identifier: AGPL-3.0-or-later
"""Lossless canonical evidence bundle. Not an authenticated execution attestation."""
import json
import hashlib
from .local_model import canonical, sha, validate, payload

FORMAT = "rie-shared-plan-v1"

def _require(condition, reason):
    if not condition:
        raise ValueError(reason)

def _unique(pairs):
    result = {}
    for key, value in pairs:
        _require(key not in result, "duplicate JSON key")
        result[key] = value
    return result

def _reject_constant(value):
    raise ValueError("nonfinite JSON value: " + value)

def parse(raw):
    return json.loads(raw, object_pairs_hook=_unique, parse_constant=_reject_constant)

def _text(x):
    return canonical(x).decode("utf-8")

def _digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def _canonical_blob(text, digest):
    _require(isinstance(text, str) and _digest(text) == digest, "blob hash mismatch")
    value = parse(text)
    _require(_text(value) == text, "noncanonical blob")
    return value

def verify_batch(b):
    _require(b["schema"] == 1, "batch schema")
    p = b["plan"]
    cases = validate(p)
    _require(sha(p) == b["plan_sha256"], "plan hash mismatch")
    rs = b["responses"]
    _require(len(cases) == len(rs) == b["planned"], "batch coverage mismatch")
    _require(b["completed"] == sum(r["status"] == "COMPLETE" for r in rs), "completion count mismatch")
    for c, r in zip(cases, rs):
        _require(c["id"] == r["id"], "case order/identity mismatch")
        _require(sha({k:v for k,v in r.items() if k != "receipt_sha256"}) == r["receipt_sha256"], "receipt hash mismatch")
        _require(sha(r["request"]) == r["request_sha256"] == sha(payload(p,c)), "request not bound to plan")
        _require(r["status"] in ("COMPLETE","TRUNCATED","INCOMPLETE"), "unknown status")
        visible, finish, alias = "", None, None
        for frame in r["frames"]:
            # An incomplete receipt can retain invalid trailing frames. Preserve those, never count as completed.
            try:
                _require(not frame.get("error") and len(frame["choices"]) <= 1, "invalid frame")
                model = frame.get("model")
                if model is not None:
                    _require(isinstance(model,str) and alias in (None, model), "model alias changed")
                    alias = model
                if not frame["choices"]:
                    continue
                ch = frame["choices"][0]
                _require(ch.get("index", 0) == 0, "choice index")
                msg = ch.get("delta" if r["request"]["stream"] else "message", {})
                content = msg.get("content")
                if content is not None:
                    _require(isinstance(content,str) and (finish is None or not content), "text after finish")
                    visible += content
                f = ch.get("finish_reason")
                if f is not None:
                    _require(finish is None, "duplicate finish")
                    finish = f
            except (ValueError, KeyError, TypeError, AttributeError):
                if r["status"] != "INCOMPLETE":
                    raise
                break
        _require(visible == r["text"], "visible text/frame mismatch")
        if r["status"] != "INCOMPLETE":
            _require(alias == p["model"] == r["returned_model"] and finish == r["finish"] and r["error"] is None, "finish/alias mismatch")
            _require((r["status"] == "COMPLETE" and finish in ("stop","eos") and visible.strip()) or (r["status"] == "TRUNCATED" and finish == "length"), "invalid completion claim")
    return b

def pack(batches):
    body = {"format": FORMAT, "plans": {}, "receipts": {}, "batches": {}}
    for b in batches:
        verify_batch(b)
        ph = b["plan_sha256"]
        body["plans"][ph] = _text(b["plan"])
        refs = []
        for r in b["responses"]:
            text = _text(r)
            h = _digest(text)
            body["receipts"][h] = text
            refs.append(h)
        # Entire metadata preserved, including unscored pairs; no inferred semantic labels.
        envelope = {k:v for k,v in b.items() if k not in ("plan","responses")}
        body["batches"][sha(b)] = {"envelope": _text(envelope), "receipts": refs}
    return {**body, "bundle_sha256": sha(body)}

def unpack(bundle, expected_sha=None):
    _require(set(bundle) == {"format","plans","receipts","batches","bundle_sha256"} and bundle["format"] == FORMAT, "bundle schema")
    body = {k:v for k,v in bundle.items() if k != "bundle_sha256"}
    _require(sha(body) == bundle["bundle_sha256"], "bundle hash mismatch")
    _require(expected_sha is None or expected_sha == bundle["bundle_sha256"], "external hash mismatch")
    plans = {h:_canonical_blob(t,h) for h,t in body["plans"].items()}
    receipts = {h:_canonical_blob(t,h) for h,t in body["receipts"].items()}
    used_p, used_r, restored = set(),set(),{}
    for bh, record in body["batches"].items():
        _require(set(record) == {"envelope","receipts"}, "batch pointer schema")
        env = parse(record["envelope"])
        _require(_text(env) == record["envelope"] and not {"plan","responses"}.intersection(env), "invalid envelope")
        ph = env["plan_sha256"]
        _require(ph in plans and all(h in receipts for h in record["receipts"]), "missing referenced blob")
        used_p.add(ph)
        used_r.update(record["receipts"])
        b = {**env, "plan": plans[ph], "responses":[receipts[h] for h in record["receipts"]]}
        _require(sha(b) == bh, "reconstructed batch hash mismatch")
        restored[bh] = verify_batch(b)
    _require(used_p == set(plans) and used_r == set(receipts), "unreferenced blob")
    return restored
