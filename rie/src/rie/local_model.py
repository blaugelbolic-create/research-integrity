# SPDX-License-Identifier: AGPL-3.0-or-later
"""Explicit local inference receipts; no automatic source/intent judgment."""
import datetime, hashlib, json, math, re, time, urllib.error, urllib.request
from .core import compare_observations

def canonical(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
def sha(x):
    return hashlib.sha256(canonical(x)).hexdigest()

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def validate(spec):
    if not isinstance(spec,dict) or spec.get("schema")!=1 or spec.get("consent")!="explicit-local-capture":
        raise ValueError("explicit local capture consent required")
    if set(spec)-{"schema","consent","backend","port","model","provenance","settings","cases"}:
        raise ValueError("unexpected configuration")
    if spec.get("backend") not in ("oxinfer","llama.cpp"): raise ValueError("unsupported backend")
    port=spec.get("port")
    if type(port) is not int or not 1<=port<=65535: raise ValueError("invalid loopback port")
    model=spec.get("model")
    if not isinstance(model,str) or not re.fullmatch(r"[a-zA-Z0-9._-]{1,80}",model): raise ValueError("use a preloaded local alias, not a remote model ID")
    p=spec.get("provenance")
    if not isinstance(p,dict) or set(p)!={"engine_version","engine_sha256","model_sha256","cache_condition","template_id"}:
        raise ValueError("explicit engine/model/cache/template provenance required")
    if not all(isinstance(v,str) and 0<len(v)<=200 for v in p.values()): raise ValueError("invalid provenance")
    for k in ("engine_sha256","model_sha256"):
        if not re.fullmatch(r"[0-9a-f]{64}",p[k]): raise ValueError("invalid SHA256")
    s=spec.get("settings")
    if not isinstance(s,dict) or set(s)-{"thinking"}!={"max_tokens","temperature","seed","stream","top_logprobs"}: raise ValueError("explicit settings required")
    if type(s["max_tokens"]) is not int or not 1<=s["max_tokens"]<=512: raise ValueError("token budget")
    if type(s["seed"]) is not int or not 0<=s["seed"]<2**31: raise ValueError("seed")
    if type(s["temperature"]) not in (int,float) or not math.isfinite(s["temperature"]) or not 0<=s["temperature"]<=2: raise ValueError("temperature")
    if type(s["stream"]) is not bool or type(s["top_logprobs"]) is not int or not 0<=s["top_logprobs"]<=20: raise ValueError("stream/logprobs")
    if "thinking" in s and type(s["thinking"]) is not bool: raise ValueError("thinking must be explicit boolean")
    cases=spec.get("cases")
    if not isinstance(cases,list) or not 1<=len(cases)<=32: raise ValueError("one to 32 cases required")
    ids=set(); observations=[]; pair_rows={}
    for c in cases:
        if not isinstance(c,dict) or set(c)!={"id","pair","relation","condition","expected","messages"}: raise ValueError("invalid case")
        if not all(isinstance(c[k],str) and 0<len(c[k])<=128 for k in ("id","pair","relation","condition","expected")): raise ValueError("invalid case labels")
        if c["id"] in ids: raise ValueError("duplicate ID")
        ids.add(c["id"])
        ms=c["messages"]
        if not isinstance(ms,list) or not 1<=len(ms)<=16: raise ValueError("messages")
        if any(not isinstance(m,dict) or set(m)!={"role","content"} or m["role"] not in ("system","user","assistant") or not isinstance(m["content"],str) or not 0<len(m["content"])<=16000 for m in ms): raise ValueError("invalid text message")
        if ms[-1]["role"]!="user": raise ValueError("last message must be user")
        observations.append({**{k:c[k] for k in ("id","pair","relation","condition","expected")},"actual":c["expected"]})
        pair_rows.setdefault(c["pair"],[]).append(c)
    compare_observations(observations)
    if any(len({c["condition"] for c in g})!=2 for g in pair_rows.values()): raise ValueError("pair conditions must be distinct")
    return cases

def payload(spec,c):
    s=spec["settings"]
    x={"model":spec["model"],"messages":c["messages"],"max_tokens":s["max_tokens"],"temperature":s["temperature"],"seed":s["seed"],"stream":s["stream"],"top_p":1,"n":1}
    if s["top_logprobs"]:
        x.update(logprobs=True,top_logprobs=s["top_logprobs"])
    if s["stream"]: x["stream_options"]={"include_usage":True}
    if "thinking" in s:
        x["chat_template_kwargs"]={"enable_thinking":s["thinking"]}
        if spec["backend"]=="oxinfer":
            x["enable_thinking"]=s["thinking"]
            if not s["thinking"]: x["reasoning_effort"]="none"
    return x

def capture_one(spec,c,on_delta=None):
    req=payload(spec,c); start=time.monotonic()
    out={"id":c["id"],"request":req,"request_sha256":sha(req),"status":"INCOMPLETE","text":"","finish":None,"returned_model":None,"usage":None,"logprobs":[],"frames":[],"error":None}
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    u=urllib.request.Request("http://127.0.0.1:"+str(spec["port"])+"/v1/chat/completions",data=canonical(req),headers={"Content-Type":"application/json"},method="POST")
    def ingest(frame,stream):
        if not isinstance(frame,dict) or frame.get("error"): raise ValueError("server error frame")
        out["frames"].append(frame)
        m=frame.get("model")
        if m is not None:
            if not isinstance(m,str) or (out["returned_model"] is not None and m!=out["returned_model"]): raise ValueError("returned model changed")
            out["returned_model"]=m
        if frame.get("usage") is not None: out["usage"]=frame["usage"]
        choices=frame.get("choices")
        if not isinstance(choices,list) or len(choices)>1: raise ValueError("unexpected choices")
        if not choices: return
        a=choices[0]
        if a.get("index",0)!=0: raise ValueError("unexpected choice index")
        msg=a.get("delta" if stream else "message",{})
        if not isinstance(msg,dict): raise ValueError("bad message")
        t=msg.get("content")
        if t is not None:
            if not isinstance(t,str): raise ValueError("non-text content")
            if out["finish"] is not None and t: raise ValueError("text after finish")
            out["text"]+=t
            if stream and on_delta and t: on_delta({"id":c["id"],"kind":"provisional_text","delta":t})
        lp=a.get("logprobs")
        if lp is not None:
            vals=lp.get("content")
            if not isinstance(vals,list): raise ValueError("malformed logprobs")
            out["logprobs"].extend(vals)
        f=a.get("finish_reason")
        if f is not None:
            if out["finish"] is not None: raise ValueError("duplicate finish")
            out["finish"]=f
    try:
        with opener.open(u,timeout=45) as r:
            if req["stream"]:
                if r.headers.get_content_type()!="text/event-stream": raise ValueError("expected SSE")
                total=0; data=[]; done=False
                while True:
                    line=r.readline(262145);total+=len(line)
                    if total>2_000_000 or len(line)>262144 or time.monotonic()-start>180: raise ValueError("stream budget exceeded")
                    if not line: break
                    line=line.decode("utf-8").rstrip("\r\n")
                    if line.startswith("data:"):
                        data.append(line[5:].lstrip(" "))
                    elif not line and data:
                        v="\n".join(data);data=[]
                        if v=="[DONE]": done=True;break
                        ingest(json.loads(v),True)
                if not done: raise ValueError("missing stream terminator")
            else:
                body=r.read(2000001)
                if len(body)>2000000: raise ValueError("response budget exceeded")
                ingest(json.loads(body),False)
        if out["finish"] not in ("stop","length","eos"): raise ValueError("missing or unsupported finish")
        # A local alias is not a cryptographic model identity. A mismatch cannot be scored.
        if out["returned_model"]!=spec["model"]: raise ValueError("returned model alias mismatch")
        if out["finish"]=="length": out["status"]="TRUNCATED"
        elif not out["text"].strip(): raise ValueError("empty visible answer")
        else: out["status"]="COMPLETE"
    except (OSError,ValueError,TypeError,KeyError,AttributeError,urllib.error.URLError) as exc:
        # Keep partial text/frames, no raw error strings that might contain private headers.
        out["error"]=type(exc).__name__+": "+(str(exc) if isinstance(exc,ValueError) and len(str(exc))<120 else "transport or format failure")
    out["elapsed_seconds"]=round(time.monotonic()-start,6)
    out["token_evidence"]="REPORTED" if out["logprobs"] else "MISSING"
    out["receipt_sha256"]=sha(out)
    return out

def capture(spec,on_delta=None):
    cases=validate(spec)
    result=[]
    for c in cases:
        result.append(capture_one(spec,c,on_delta))
    groups={}
    for c,r in zip(cases,result): groups.setdefault(c["pair"],[]).append((c,r))
    observations=[]; incomplete=[]
    for p,g in groups.items():
        # Exact response labels only. Free text remains raw and requires a separate reviewer.
        if any(r["status"]!="COMPLETE" or r["text"].strip() not in ("SUPPORTED","REFUTED","UNKNOWN","YES","NO") for c,r in g):
            incomplete.append(p);continue
        for c,r in g: observations.append({**{k:c[k] for k in ("id","pair","relation","condition","expected")},"actual":r["text"].strip()})
    return {"schema":1,"captured_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"plan_sha256":sha(spec),"plan":spec,"provenance_status":"CALLER_DECLARED; runtime alias is not a verified weight hash","responses":result,"planned":len(cases),"completed":sum(x["status"]=="COMPLETE" for x in result),"unscored_pairs":incomplete,"observations":observations,"paired_review":compare_observations(observations) if observations else None,"limits":"Exact labels only; token probabilities are conditional on preceding tokens, sampler and backend. No intent or truth verdict. Missing evidence is not zero probability."}
