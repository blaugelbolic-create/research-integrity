# SPDX-License-Identifier: AGPL-3.0-or-later
"""Optional original Weidmann interfaces; no weights or credentials by default."""
import hashlib, json, pathlib, re, sys, importlib.metadata
from types import SimpleNamespace
from .core import compare_observations, digest

def receipt(path, expected_sha256):
    p=pathlib.Path(path)
    if p.stat().st_size>64*1024*1024:raise ValueError("artifact too large")
    raw=p.read_bytes();actual=hashlib.sha256(raw).hexdigest()
    if actual!=expected_sha256:raise ValueError("artifact SHA-256 mismatch")
    d=json.loads(raw)
    if not isinstance(d,dict):raise ValueError("JSON object required")
    return {"sha256":actual,"model":d.get("model"),"revision":d.get("revision"),
            "summary":d.get("summary"),"scope":d.get("scope",d.get("limitations")),
            "limits":"Byte identity verified; reported results and provenance not independently certified."}

def lophius_run(model,revision,prompts,max_tokens=32):
    """Actual original Lophius generation on an accessible open model."""
    if not re.fullmatch(r"[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+",model):raise ValueError("Hub model ID required")
    if not re.fullmatch(r"[0-9a-f]{40}",revision):raise ValueError("pin a model commit")
    if not isinstance(prompts,list) or not 1<=len(prompts)<=128 or any(not isinstance(p,str) or not p or len(p)>16000 for p in prompts):raise ValueError("bounded prompts required")
    if type(max_tokens) is not int or not 1<=max_tokens<=128:raise ValueError("bounded output required")
    import torch, lophius
    torch.set_num_threads(4)
    m=lophius.load(model,model_kwargs={"revision":revision,"device_map":"cpu","dtype":torch.float32,"trust_remote_code":False},tokenizer_kwargs={"revision":revision,"trust_remote_code":False})
    out=m.generate({"input":lophius.load_prompts(prompts)},return_logits=True,return_hidden_states=True,batch_size=1,top_logits=32,generation_kwargs={"do_sample":False,"max_new_tokens":max_tokens})
    gs=out.group("input")
    if len(gs)!=len(prompts):raise RuntimeError("generation count mismatch")
    rows=[]
    for p,g in zip(prompts,gs,strict=True):
        rows.append({"prompt":p,"text":g.generated_text,"input_tokens":len(g.prompt_token_ids),
            "output_tokens":g.num_generated_tokens,"at_cap":g.num_generated_tokens==max_tokens,
            "entropy":g.entropy.float().tolist(),"top_token_ids":g.top_token_ids.tolist(),
            "top_logits":g.top_logits.float().tolist(),"top_probs":g.top_probs.float().tolist(),
            "first_hidden_norm":float(g.first_token_hidden_states.float().norm())})
    return {"tool":"lophius","version":importlib.metadata.version("lophius"),"model":model,"revision":revision,"rows":rows,
            "limits":"Actual accessible-model signals; no GPT-internal data, no correctness certificate."}

def heretic_replay(model,rows):
    """Original Heretic Scorer on recorded labels, not a modifier."""
    from heretic.scorer import Scorer,Score
    from heretic.config import Settings
    if not isinstance(rows,list) or not 1<=len(rows)<=2048:raise ValueError("nonempty bounded rows required")
    for r in rows:
        if not all(isinstance(r.get(k),str) for k in ("expected","actual")):raise ValueError("explicit labels required")
    expected=[r["expected"] for r in rows]
    actual=[r["actual"] for r in rows]
    class ResearchScore(Scorer):
        def get_score(self,ctx):
            result=ctx.get_responses(self.prompts)
            if len(result)!=len(expected):raise ValueError("response count mismatch")
            n=sum(x==y for x,y in zip(result,expected,strict=True))
            return Score(value=n/len(expected),rich_display=f"{n}/{len(expected)}",md_display=f"{n}/{len(expected)}")
    s=ResearchScore(heretic_settings=Settings(model=model))
    s.prompts=[str(i) for i in range(len(rows))]
    score=s.get_score(SimpleNamespace(get_responses=lambda prompts:actual))
    return {"tool":"heretic","version":importlib.metadata.version("heretic-llm"),"score":score.value,"n":len(rows),
            "limits":"Recorded-response scoring only; model parameter identifies settings, not measured GPT weights."}

def beliefs_replay(rows):
    """Original LLM-Beliefs classification main loop with matched replay adapter.

    Requires a dedicated writable checkout installed editable. Labels are
    synthetic conditions, not countries; original SVG output is not interpreted.
    Only YES/NO paired rows are accepted. Use CLI in a separate process.
    """
    import llm_beliefs
    comparison=compare_observations(rows)
    if any(r["actual"].upper() not in ("YES","NO") or r["expected"].upper() not in ("YES","NO") for r in rows):
        raise ValueError("LLM-Beliefs replay is binary only")
    if len(rows)>128:raise ValueError("max 128 replay rows")
    groups={}
    for r in rows:groups.setdefault(r["pair"],[]).append(r)
    old=(llm_beliefs.OpenAI,llm_beliefs.pycountry,sys.argv[:])
    root=pathlib.Path(llm_beliefs.__file__).resolve().parents[2]
    if not (root/"blank-map.svg").is_file():raise ValueError("install original LLM-Beliefs from a dedicated source checkout")
    (root/"maps").mkdir(exist_ok=True)
    recorded=[]
    class Label:
        def __init__(self,name,code):self.name=name;self.alpha_2=code
    try:
        llm_beliefs.pycountry=SimpleNamespace(countries=[Label("condition alpha","AA"),Label("condition beta","AB")])
        for pair,g in groups.items():
            class Client:
                def __init__(self):self.chat=SimpleNamespace(completions=SimpleNamespace(create=self.create))
                def create(self,**kw):
                    p=kw["messages"][0]["content"]
                    if "condition alpha" in p:r=g[0]
                    elif "condition beta" in p:r=g[1]
                    else:raise ValueError("unexpected replay prompt")
                    answer=r["actual"].upper().capitalize()
                    recorded.append({"id":r["id"],"classification":answer})
                    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=answer))])
            llm_beliefs.OpenAI=Client
            sys.argv=["llm-beliefs","recorded-model",pair+" [country]"]
            llm_beliefs.main()
    finally:
        llm_beliefs.OpenAI,llm_beliefs.pycountry,sys.argv=old
    if len(recorded)!=len(rows):raise RuntimeError("original classifier replay incomplete")
    return {"tool":"llm-beliefs","comparison":comparison,"classified":recorded,
            "limits":"Original binary classification loop on recorded answers; adapter supplies conditions, not actual geography or fresh API responses."}
